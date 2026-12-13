"""Check authored morph/fur continuity after the reference surface pass."""
from pathlib import Path
import sys,json,bpy,numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
report={'surface_pass_revision':bpy.context.scene.get('surface_pass_revision'),'meshes':{},'groom_endpoints':[]}
for state in ['Base','Mutant','Transform']:
    obj=bpy.data.objects['SK_Nibbler_'+state];weights=[]
    for vertex in obj.data.vertices:
        total=sum(g.weight for g in vertex.groups);assert abs(total-1)<.001,(state,vertex.index,total)
    for key in obj.data.shape_keys.key_blocks if obj.data.shape_keys else []:
        a=np.empty(len(key.data)*3,dtype=np.float32);key.data.foreach_get('co',a);assert np.isfinite(a).all()
    report['meshes'][state]={'vertices':len(obj.data.vertices),'weights_normalized':True,'morphs_finite':True}

def values(data,name,size,components):
    a=np.empty(size*components,dtype=np.float32);data.attributes[name].data.foreach_get('vector',a);return a.reshape(size,components)
for part in ['Body','Tail','Ear_L','Ear_R']:
    transition=bpy.data.objects['GROOM_Transform_'+part].data
    base=bpy.data.objects['GROOM_Base_'+part].data
    mutant=bpy.data.objects['GROOM_Mutant_'+part].data
    a=values(transition,'position',len(transition.points),3)
    b=values(base,'position',len(base.points),3)
    start=float(np.max(np.linalg.norm(a-b,axis=1)));assert start<1e-6,(part,'normal endpoint mismatch',start)
    target=values(transition,'mutation_position',len(transition.points),3).reshape(-1,5,3)
    expected=values(mutant,'position',len(mutant.points),3).reshape(-1,5,3)
    if part=='Body':
        uv=values(transition,'surface_uv_coordinate',len(transition.curves),2)
        mutant_uv=values(mutant,'surface_uv_coordinate',len(mutant.curves),2)
        indices={p.tobytes():i for i,p in enumerate(uv)}
        target=target[[indices[p.tobytes()] for p in mutant_uv]]
    end=float(np.max(np.linalg.norm(target-expected,axis=2)));assert end<1e-6,(part,'mutant endpoint mismatch',end)
    report['groom_endpoints'].append({'part':part,'normal_error_metres':start,'mutant_error_metres':end,'matched_mutant_strands':len(expected)})
report['passed']=True
(build.DEST/'surface_validation.json').write_text(json.dumps(report,indent=2))
print('SURFACE_AND_GROOM_CONTINUITY_PASSED',flush=True)
