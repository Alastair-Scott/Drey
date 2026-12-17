"""Archive and switch only the four Brood coat materials during an agreed copy window."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, tempfile
from palette import forms

root=Path(__file__).resolve().parents[4]
content=root/'Content'
archive=root/'Assets/Creatures/Rigged/Coats'
scratch=root/'Saved/Brood'
stage=scratch/'BroodCoats01'
paths=[f'Brood/{k}/M_{k}.uasset' for k in forms]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    return json.loads(path.read_text())

def hashes(folder,files):
    return {rel:sha(folder/rel) for rel in files}

def check(folder,manifest):
    for rel,want in manifest.items():
        if sha(folder/rel)!=want:
            raise ValueError(f'Unexpected bytes in {folder/rel}')

def save(style,source,manifest):
    # Archives live outside Saved so cleaning engine caches cannot erase rollback data.
    folder=archive/style
    folder.mkdir(parents=True)
    for rel in paths:
        dest=folder/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source/rel,dest)
    check(folder,manifest)
    (folder/'sha256.json').write_text(json.dumps(manifest,indent=2))
    print('Verified',style,folder)

def packages(folder, manifest):
    # A fresh staging pass supplies files locally. Normal checkouts use the two verified release tags.
    data={}
    for rel,want in manifest.items():
        path=folder/rel
        if path.is_file():
            blob=path.read_bytes()
        else:
            ref=('playtest-2026-12-15-3:Content/'+rel if folder.name=='GreyWounds'
                 else 'project-baseline:'+path.relative_to(root).as_posix())
            blob=subprocess.check_output(['git','cat-file','--filters',ref],cwd=root)
        if hashlib.sha256(blob).hexdigest()!=want:
            raise ValueError(f'Unexpected bytes for {path}. Check Git LFS and the coat source tags.')
        data[rel]=blob
    return data

def prepare():
    base=scratch/'BroodQuality01'
    before=read(base/'installed.json')
    assert len(before)==51
    check(content,before)
    wanted={rel:before[rel] for rel in paths}
    if (archive/'Original').exists():
        assert read(archive/'Original/sha256.json')==wanted
        packages(archive/'Original',wanted)
    else:
        save('Original',content,wanted)
    stage.mkdir()
    shutil.copyfile(base/'BroodQuality01.uproject',stage/'BroodCoats01.uproject')
    for rel in before:
        target=stage/'Content'/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(content/rel,target)
    check(stage/'Content',before)
    (stage/'baseline.json').write_text(json.dumps(before,indent=2))
    print('Verified staged baseline',len(before))

def freeze():
    log=max(stage.glob('Check-*.log'),key=lambda p:p.stat().st_mtime_ns)
    text=log.read_text(errors='replace')
    assert 'COATS DONE Check' in text and 'Success - 0 error(s)' in text
    assert 'D3D12 with Feature Level SM6 is supported and will be used' in text
    assert read(stage/'Write.json')==read(stage/'Check.json')
    assert 'Failed to compile Material /Game/Brood' not in text
    before=read(stage/'baseline.json')
    staged=stage/'Content'
    assert {p.relative_to(staged).as_posix() for p in (staged/'Brood').rglob('*.uasset')}==set(before)
    after=hashes(staged,before)
    assert {p for p in after if after[p]!=before[p]}==set(paths)
    assert read(stage/'Check.json')=={p:after[p] for p in paths}
    save('Grey',staged,read(stage/'Check.json'))
    (archive/'installed-grey.json').write_text(json.dumps(after,indent=2))

def switch(style,folder,apply):
    # The isolated palette experiment predates wound response on the live coats.
    grey=archive/('Grey' if folder==stage/'Content' else 'GreyWounds')
    original=archive/'Original'
    target,other=(grey,original) if style=='Grey' else (original,grey)
    desired,old=[read(d/'sha256.json') for d in (target,other)]
    assert set(desired)==set(old)==set(paths)
    incoming=packages(target,desired)
    rollback=packages(other,old)
    if hashes(folder,paths)==desired:
        print('Already',style)
        return
    check(folder,old)
    if not apply:
        print('Ready to switch four verified materials to',style)
        return
    if folder==content:
        active=subprocess.check_output(['tasklist','/FO','CSV','/NH']).lower()
        if b'unrealeditor' in active or b'"drey' in active:
            raise RuntimeError('Wait for editor and game to exit')
    def replace(rel,source,want,expected):
        dest=folder/rel
        assert dest.resolve().is_relative_to(folder/'Brood')
        with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False,suffix='.coat-tmp') as f:
            temp=Path(f.name)
            f.write(source[rel])
        try:
            check(folder,{rel:expected[rel]})
            if sha(temp)!=want[rel]:
                raise ValueError(rel)
            os.replace(temp,dest)
        finally:
            temp.unlink(missing_ok=True)
    done=[]
    try:
        for rel in paths:
            replace(rel,incoming,desired,old)
            done.append(rel)
        check(folder,desired)
    except BaseException:
        for rel in reversed(done):
            replace(rel,rollback,old,desired)
        raise
    print('Switched and verified',style,folder)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run without Python optimisation')
    parser=argparse.ArgumentParser()
    parser.add_argument('operation',choices=['prepare','freeze','Original','Grey'])
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if args.operation=='prepare':
        prepare()
    elif args.operation=='freeze':
        freeze()
        switch('Original',stage/'Content',True)
        check(stage/'Content',read(stage/'baseline.json'))
        switch('Grey',stage/'Content',True)
        check(stage/'Content',read(archive/'installed-grey.json'))
    else:
        switch(args.operation,content,args.apply)
