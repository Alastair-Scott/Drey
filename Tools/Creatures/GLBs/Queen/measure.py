"""Measure each sample across all LODs. Export bone trajectories for independent UE reload comparison."""
from pathlib import Path
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Quality'))
from geometry import GLB, matrices, np, igl
from motion_check import skin

work = Path('Saved/Brood/Queen')
g = GLB(work/'sample.glb')
rig = g.g['skins'][0]
keys = [g.g['nodes'][i]['name'] for i in rig['joints']]
bind = np.linalg.inv(g.read(rig['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1))
levels = ['close','current','mid','far']
models = [GLB(work/(k+'.glb')) for k in levels]
skins = [skin(m) for m in models]
expect = {}
report = {}
for clip in g.g['animations']:
    name = clip['name']
    n = len(g.read(clip['samplers'][0]['input']))-1
    motion = np.array([matrices(g,clip,i/n) for i in range(n+1)])
    joints = (motion@bind)[:,:,:3,3]
    tracked = ['root','head','jaw','neck','hand.L','hand.R','foot.L','foot.R','stride.L','stride.R']
    expect[name] = {k:(joints[:,keys.index(k)][:,[0,2,1]]*100).round(4).tolist() for k in tracked}
    if name in ('Biped','Sentinel'):
        assert abs(motion[0]-motion[-1]).max()<1.e-6
    report[name] = {}
    for key,geo,model in zip(levels,models,skins):
        floor,peak,clearance = [],[],[]
        for i,m in enumerate(motion):
            height = model@m[:,1,:].flatten().astype('f')
            floor.append(height.min()*1.75)
            peak.append(height.max()*1.75)
            if name=='Brood' and i in (160,178,196,214,232):
                # Exact distance to posed triangles, not just the nearest vertex.
                mouth = joints[i,keys.index('jaw')]+[0,-.19,.89]
                pts = (model@m[:,:3].transpose(0,2,1).reshape(-1,3).astype('f')).astype(float)
                triangles = geo['indices'].reshape(-1,3).astype(np.int64)
                locations = np.array([mouth,[0,2.37,2.86]])
                dist = np.sqrt(igl.point_mesh_squared_distance(locations,pts,triangles)[0])*1.75
                clearance.append(dict(t=i/100,forward_up_m=(mouth[[2,1]]*1.75).round(3).tolist(),
                                      live_fallback_clearance_m=dist.round(3).tolist()))
                assert min(dist)>.38
        assert np.isfinite(peak+floor).all()
        assert min(peak)>6
        row = dict(floor_m=[round(float(h),4) for h in (min(floor),max(floor))],
                   height_m=[round(float(h),4) for h in (min(peak),max(peak))])
        print(name,key,row,flush=True)
        if clearance:
            row['launches']=clearance
        report[name][key]=row
    if name=='Swipe':
        pts = models[0]['POSITION']
        select = (pts[:,0]>1.8)&(pts[:,1]<1.1)&(pts[:,2]>2.25)
        for i in (38,105):
            v = skins[0][select]@motion[i,:,:3].transpose(0,2,1).reshape(-1,3).astype('f')
            print('Swipe claw at',i,(v[v[:,1].argmin()]*1.75).round(3))
(work/'expected.json').write_text(json.dumps(expect))
(work/'measure.json').write_text(json.dumps(report,indent=2))
