"""Clone the approved baseline into a new, isolated UE project. No writes to Content."""
import hashlib,json,re,shutil,struct,sys
from pathlib import Path

root=Path(__file__).resolve().parents[4]
scratch=root/'Saved/Brood'
rigs=root/'Assets/Creatures/Rigged'
forms={'Base':'nibbler_base','Mutant':'nibbler_mutated','Bulwark':'bulwark',
       'Matriarch':'matriarch','Springheel':'springheel','Gallnut':'gallnut'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def mesh_only(src,dst,expected):
    assert sha(src)==expected,src
    raw=src.read_bytes()
    end=20+struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:end])
    primitive=g['meshes'][0]['primitives'][0]
    # Keep the rig and mesh accessors only. No animation, texture or material side effects.
    used=sorted([*primitive['attributes'].values(),primitive['indices'],g['skins'][0]['inverseBindMatrices']])
    assert used==list(range(7)),used
    primitive.pop('material')
    for k in ('animations','textures','materials','images'):
        del g[k]
    g['accessors']=g['accessors'][:len(used)]
    views=g['bufferViews']
    g['bufferViews']=[]
    buf=bytearray()
    for i,a in enumerate(g['accessors']):
        v=views[a['bufferView']].copy()
        offset=end+8+v.get('byteOffset',0)
        a['bufferView']=i
        v['byteOffset']=len(buf)
        g['bufferViews'].append(v)
        buf.extend(raw[offset:offset+v['byteLength']])
        buf.extend(bytes(-len(buf)%4))
    g['buffers']=[dict(byteLength=len(buf))]
    js=json.dumps(g,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    dst.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf),len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
    return g['accessors'][primitive['indices']]['count']//3

def stage(name):
    assert re.fullmatch('BroodQuality[0-9]+',name)
    dest=scratch/name
    dest.mkdir()
    (dest/'Config').mkdir()
    (dest/'Inputs').mkdir()
    (dest/(name+'.uproject')).write_bytes((scratch/'Nibbler/Nibbler.uproject').read_bytes())
    (dest/'Config/DefaultEngine.ini').write_text('[ConsoleVariables]\nInterchange.FeatureFlags.Import.Texture=False\n')
    baseline={}
    # Use the original import projects so the baseline survives the upgrade.
    for prev in ['Nibbler','HeavyPhase2']:
        source=scratch/prev/'Content'
        manifest=json.loads((scratch/prev/'installed.json').read_text())
        for path,expected in manifest.items():
            src=source/path
            assert src.resolve().is_relative_to(source/'Brood') and sha(src)==expected,path
            target=dest/'Content'/path
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,target)
            assert sha(target)==expected
        baseline.update(manifest)
    assert len(baseline)==51
    jobs={}
    for form,creature in forms.items():
        nib=form in ['Base','Mutant']
        quality=rigs/'Quality'/creature
        audit=json.loads((quality/'audit.json').read_text())
        cur=rigs/('FirstTurn' if nib else 'HeavyRuntime')/(creature+'_motion.glb')
        meta=json.loads((cur.parent/'checks.json').read_text())['files'][creature] if nib else json.loads((cur.parent/(creature+'.json')).read_text())
        length=json.loads((rigs/creature/'report.json').read_text())['sizeMetres'][1]*100
        lods=[]
        for index,k in enumerate(['close','current','mid','far']):
            if form=='Gallnut' and k=='far':
                continue
            filename=f'SK_{form}_LOD{index}.glb'
            glb=cur if k=='current' else quality/(k+'.glb')
            data=dest/'Inputs'/filename
            triangles=mesh_only(glb,data,audit[k]['sha256'])
            assert triangles==audit[k]['triangles']
            lods.append(dict(file=filename,sha=sha(data),triangles=triangles))
        jobs[form]=dict(length=length,clips=meta['clips'],lods=lods,mesh=f'Brood/{form}/SK_{form}/SkeletalMeshes/SK_{form}.uasset')
        print(form,[v['triangles'] for v in lods])
    (dest/'stage.json').write_text(json.dumps(dict(baseline=baseline,jobs=jobs),indent=2))

if __name__=='__main__':
    stage(sys.argv[1])
