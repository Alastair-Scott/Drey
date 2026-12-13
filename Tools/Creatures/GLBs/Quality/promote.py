"""Verify a fresh isolated reload. Install only the agreed files during a coordinated copy window."""
from argparse import ArgumentParser
from pathlib import Path
import json,os,re,shutil,subprocess,tempfile
from stage import root,scratch,sha,forms

def latest_report(stage,mode):
    report=stage/(mode+'All.json')
    log=max(stage.glob(mode+'All-*.log'),key=lambda f:f.stat().st_mtime_ns)
    text=log.read_text(errors='replace')
    assert 'QUALITY DONE '+mode+' All' in text and 'Success - 0 error(s)' in text,log
    assert 'Failed to compile Material /Game/Brood' not in text
    assert report.stat().st_mtime_ns<=log.stat().st_mtime_ns
    return json.loads(report.read_text()),report.stat().st_mtime_ns

def prepare(stage,colour):
    original=json.loads((stage/'stage.json').read_text())
    base=original['baseline']
    jobs=original['jobs']
    report,stamp=latest_report(stage,'Final' if colour else 'Check')
    assert set(report)==set(jobs)==set(forms)
    changes={}
    assert {p.relative_to(stage/'Content').as_posix() for p in (stage/'Content/Brood').rglob('*.uasset')}==set(base)
    for form,job in jobs.items():
        assert job['mesh']==f'Brood/{form}/SK_{form}/SkeletalMeshes/SK_{form}.uasset'
        rows=report[form]['levels']
        assert [v['triangles'] for v in rows]==[v['triangles'] for v in job['lods']]
        assert set(report[form]['clips'])==set(job['clips'])
        assert all(a['screen']>b['screen']>0 for a,b in zip(rows,rows[1:]))
        assert all(abs(v['hysteresis']-.08*v['screen'])<.00001 for v in rows[1:])
        header=(stage/'Content'/job['mesh']).open('rb')
        with header:
            data=header.read(32000)
        references=set(re.findall(rb'/Game/[A-Za-z0-9/_]+',data))
        assert references and all(path.startswith(f'/Game/Brood/{form}/'.encode()) or path==f'/Game/Brood/{form}'.encode() for path in references)
        assert b'MaxBoneInfluences\0\x02\0\0\x004\0' in data
        selected=[job['mesh']]
        if colour and form in ('Base','Mutant','Matriarch'):
            assert report[form]['textures']['Color']==4096
            selected.append(f'Brood/{form}/T_{form}_Color.uasset')
        for rel in selected:
            src=stage/'Content'/rel
            assert src.stat().st_mtime_ns<=stamp
            assert src.resolve().is_relative_to(stage/'Content/Brood')
            assert (root/'Content'/rel).resolve().is_relative_to(root/'Content/Brood')
            changes[rel]=sha(src)
            assert changes[rel]!=base[rel]
    # Even unselected dependencies must still match the known baseline for this copy.
    for rel,checksum in base.items():
        assert sha(root/'Content'/rel)==checksum,rel
        if rel not in changes and (colour or rel not in {'Brood/'+k+'/T_'+k+'_Color.uasset' for k in ('Base','Mutant','Matriarch')}):
            assert sha(stage/'Content'/rel)==checksum,rel
    return base,changes

def replace(src,dst,expected):
    assert sha(dst)==expected,dst
    with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False,suffix='.quality-tmp') as tmp:
        with src.open('rb') as f:
            shutil.copyfileobj(f,tmp)
    p=Path(tmp.name)
    try:
        assert sha(p)==sha(src)
        os.replace(p,dst)
    finally:
        p.unlink(missing_ok=True)

def install(stage,base,changes):
    active=subprocess.check_output(['tasklist','/FO','CSV','/NH']).lower()
    assert b'unrealeditor' not in active and b'"drey.exe"' not in active,'Close editor/game before transfer'
    backup=stage/'Before'
    backup.mkdir()
    for rel in changes:
        target=backup/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(root/'Content'/rel,target)
        assert sha(target)==base[rel]
    done=[]
    try:
        for rel,checksum in changes.items():
            dst=root/'Content'/rel
            replace(stage/'Content'/rel,dst,base[rel])
            done.append(rel)
            assert sha(dst)==checksum
        for rel,checksum in (base|changes).items():
            assert sha(root/'Content'/rel)==checksum
        (stage/'installed.json').write_text(json.dumps(base|changes,indent=2))
    except BaseException:
        for rel in reversed(done):
            replace(backup/rel,root/'Content'/rel,changes[rel])
        raise
    print('Installed',len(done),'verified',len(base),'backup',backup)

if __name__=='__main__':
    args=ArgumentParser()
    args.add_argument('name')
    args.add_argument('--colour',action='store_true')
    args.add_argument('--install',action='store_true')
    options=args.parse_args()
    assert re.fullmatch('BroodQuality[0-9]+',options.name)
    stage=scratch/options.name
    base,changes=prepare(stage,options.colour)
    print('Checked',len(changes),'candidate packages')
    (stage/('colour-plan.json' if options.colour else 'mesh-plan.json')).write_text(json.dumps(changes,indent=2))
    if options.install:
        install(stage,base,changes)
