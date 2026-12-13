"""Reopen the two-clip GLBs independently and check paw contact and rear joint heights."""
from pathlib import Path
import bpy,json
import numpy as np

out=Path('Assets/Creatures/Rigged/HeavyRuntime').resolve()
measurements={}
for name in ['springheel','bulwark','gallnut','matriarch']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=100
    bpy.ops.import_scene.gltf(filepath=str(out/(name+'_motion.glb')),bone_heuristic='BLENDER')
    rig,=[o for o in scene.objects if o.type=='ARMATURE']
    skin,=[o for o in scene.objects if o.type=='MESH' and o.find_armature()]
    rig.animation_data.use_nla=False
    meta=json.loads((out/(name+'.json')).read_text())
    measurements[name]={}
    for clip,end in meta['clips'].items():
        action,=[a for a in bpy.data.actions if a.name.startswith(clip)]
        rig.animation_data.action=action
        assert np.allclose(action.frame_range,(0,end),atol=.0001,rtol=0), (clip,action.frame_range)
        floor=[]
        knee=[]
        for tick in range(end+1):
            scene.frame_set(tick)
            for side in ['.L','.R']:
                hip=rig.pose.bones['thigh'+side].head
                joint=rig.pose.bones['shin'+side].head
                knee.append((hip.z-joint.z)*1000)
            obj=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
            pts=np.empty((len(obj.data.vertices),3),np.float32)
            obj.data.vertices.foreach_get('co',pts.ravel())
            assert np.isfinite(pts).all()
            floor.append(float(pts[:,2].min())*1000)
            if not tick:
                first=pts
        result=dict(minimumKneeDropMM=round(min(knee),3),floorMM=[round(min(floor),3),round(max(floor),3)],
                    endDifferenceMM=round(float(np.max(abs(first-pts)))*1000,3))
        measurements[name][clip]=result
        print('MEASURE',name,clip,result,flush=True)
        assert min(floor)>-5
        if clip=='Pursuit':
            assert result['endDifferenceMM']<.1 and max(map(abs,floor))<.1 and min(knee)>0
(out/'playback.json').write_text(json.dumps(measurements,indent=2))
