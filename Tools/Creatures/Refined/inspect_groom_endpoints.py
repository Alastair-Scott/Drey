from pathlib import Path
import bpy,numpy as np,sys,json
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
for rig in [o for o in bpy.data.objects if o.type=='ARMATURE']:
    rig.animation_data_clear()
    for bone in rig.pose.bones:bone.matrix_basis.identity()
bpy.context.scene.frame_set(73);bpy.context.view_layer.update()
report=[]
for part in ['Body','Tail','Ear_L','Ear_R']:
    m=bpy.data.objects['GROOM_Mutant_'+part];t=bpy.data.objects['GROOM_Transform_'+part]
    def positions(obj):
        e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());a=np.empty(len(e.data.points)*3,dtype=np.float32)
        e.data.attributes['position'].data.foreach_get('vector',a);a=a.reshape(-1,5,3)
        matrix=np.asarray(e.matrix_world);return a@matrix[:3,:3].T+matrix[:3,3]
    def attr(obj,name,width):
        a=np.empty(len(obj.data.curves)*width,dtype=np.float32);obj.data.attributes[name].data.foreach_get('vector',a);return a.reshape(-1,width)
    match=np.arange(len(m.data.curves))
    if part=='Body':
        uv=attr(t,'surface_uv_coordinate',2);indices={p.tobytes():i for i,p in enumerate(uv)}
        match=np.array([indices[p.tobytes()] for p in attr(m,'surface_uv_coordinate',2)])
    a=positions(m);b=positions(t)[match]
    report.append({'part':part,'evaluated_max_error_m':float(np.linalg.norm(a-b,axis=2).max()),'evaluated_mean_error_m':float(np.linalg.norm(a-b,axis=2).mean()),'root_mean_error_m':float(np.linalg.norm(a[:,0]-b[:,0],axis=1).mean()),'color_max_error':float(np.abs(attr(m,'groom_color',3)-attr(t,'groom_color',3)[match]).max())})
print(json.dumps(report,indent=2),flush=True)
(build.DEST/'evaluated_groom_validation.json').write_text(json.dumps(report,indent=2))
