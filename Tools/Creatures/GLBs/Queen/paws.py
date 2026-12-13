"""Isolate the small underbelly paws from the load-bearing feet, using the existing stride joints."""
from pathlib import Path
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Quality'))
from geometry import GLB, donor, out, np
from stage import mesh_only, sha

work = Path('Saved/Brood/Queen')


def smooth(a, lo, hi):
    v = np.clip((a-lo)/(hi-lo),0,1)
    return v*v*(3-2*v)


def separate(src, dst):
    g = GLB(src)
    x,z,f = g['POSITION'].T
    w = abs(x)
    names = [g.g['nodes'][i]['name'] for i in g.g['skins'][0]['joints']]
    joints = g['JOINTS_0'].copy()
    weights = g['WEIGHTS_0'].copy()
    # The feet are separate islands below 27 cm. Fade to the original chest and thigh weights
    # at their upper attachment, leaving all long arm and claw influences alone.
    area = smooth(f,.26,.75)*smooth(z,1.13,.36)*smooth(w,.18,.77)*smooth(f,2.14,1.91)*smooth(w,1.80,1.64)
    rows = np.flatnonzero(area>0)
    values = np.zeros((len(rows),len(names)),np.float32)
    np.add.at(values,(np.arange(len(rows))[:,None],joints[rows]),weights[rows])
    values *= 1-area[rows,None]
    ids = np.where(x[rows]>0,names.index('stride.L'),names.index('stride.R'))
    values[np.arange(len(rows)),ids] += area[rows]
    chosen = np.argsort(-values,axis=1)[:,:4]
    best = np.take_along_axis(values,chosen,axis=1)
    joints[rows] = np.where(best>0,chosen,0)
    weights[rows] = best/best.sum(axis=1,keepdims=True)
    g.save(dst,dict(JOINTS_0=joints,WEIGHTS_0=weights))
    check = GLB(dst)
    for key in g.ids.keys()-{'JOINTS_0','WEIGHTS_0'}:
        assert np.array_equal(g[key],check[key])
    assert check.g['nodes']==g.g['nodes'] and check.g['skins']==g.g['skins']


if __name__=='__main__':
    work.mkdir(parents=True,exist_ok=True)
    folder = out/'matriarch'
    audit = json.loads((folder/'audit.json').read_text())
    for i,key in enumerate(['close','current','mid','far']):
        src = donor('matriarch') if key=='current' else folder/(key+'.glb')
        assert sha(src)==audit[key]['sha256']
        target = work/(key+'.glb')
        separate(src,target)
        triangles = mesh_only(target,work/f'SK_Matriarch_LOD{i}.glb',sha(target))
        assert triangles==audit[key]['triangles']
        print(key,triangles)
