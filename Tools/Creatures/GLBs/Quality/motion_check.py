"""Compare each derived skin with the current GLB at 17 poses per clip."""
import json,sys
from geometry import GLB,donor,forms,out,project,np,matrices
from scipy.sparse import csr_matrix

def skin(geo):
    xyz=geo['POSITION']
    p=np.column_stack((xyz,np.ones(len(xyz),dtype='f')))
    j=geo['JOINTS_0'].astype(int)
    w=geo['WEIGHTS_0']
    assert abs(w.sum(1)-1).max()<1e-5
    cols=(j[:,:,None]*4+np.arange(4)).ravel()
    data=(w[:,:,None]*p[:,None,:]).ravel()
    return csr_matrix((data,cols,np.arange(len(p)+1)*16),shape=(len(p),len(geo.g['skins'][0]['joints'])*4))

def measure(name):
    old=GLB(donor(name))
    primary=skin(old)
    result={}
    for level in ['close','standard','mid','far']:
        geo=GLB(out/name/(level+'.glb'))
        model=skin(geo)
        pts=geo['POSITION']
        _,tri,bary=project(pts,old)
        result[level]={}
        for clip in old.g['animations']:
            floors=[]
            differences=[]
            controls=[]
            for t in np.linspace(0,1,17):
                m=matrices(old,clip,t)[:,:3,:].transpose(0,2,1).reshape(-1,3).astype('f')
                orig=primary@m
                posed=model@m
                # Compare displacement, removing rest-surface detail from the metric.
                ref=np.einsum('ijk,ij->ik',(orig-old['POSITION'])[tri],bary)
                delta=np.linalg.norm(posed-pts-ref,axis=1)*1000
                floors.append(float((posed[:,1].min()-orig[:,1].min())*1000))
                differences.append(np.percentile(delta,[95,99,100]))
                controls.append(float(np.linalg.norm(posed-pts,axis=1).max()))
            assert max(controls)>.001 and np.isfinite(differences).all()
            result[level][clip['name']]=dict(worst_displacement_delta_mm_p95_p99_max=np.round(np.max(differences,axis=0),3).tolist(),
                                            lowest_point_delta_mm=np.round([min(floors),max(floors)],3).tolist())
        print(name,level,'mm',np.max([r['worst_displacement_delta_mm_p95_p99_max'] for r in result[level].values()],axis=0),
              'floor change',max(abs(v) for r in result[level].values() for v in r['lowest_point_delta_mm']),flush=True)
    (out/name/'motion.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':
    for name in sys.argv[1:] or forms:
        measure(name)
