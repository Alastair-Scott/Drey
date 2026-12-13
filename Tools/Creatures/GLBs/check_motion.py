"""Reimport the exported actions into clean Blender scenes and check skin bounds against the authored poses."""
from pathlib import Path
import bpy,json
import numpy as np

out=Path('Assets/Creatures/Rigged/FirstTurn').resolve()
stage=Path('Saved/Brood/FirstTurn').resolve()
report=json.loads((stage/'motion.json').read_text())
bounds=json.loads((stage/'bounds.json').read_text())
for name,meta in report.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=100
    bpy.ops.import_scene.gltf(filepath=str(out/(name+'_motion.glb')),bone_heuristic='BLENDER')
    rig,=[o for o in scene.objects if o.type=='ARMATURE']
    skin,=[o for o in scene.objects if o.type=='MESH' and o.find_armature()]
    rig.animation_data.use_nla=False
    print('Imported',list(bpy.data.actions.keys()),flush=True)
    for clip,end in meta['clips'].items():
        action,=[a for a in bpy.data.actions if a.name.startswith(clip)]
        rig.animation_data.action=action
        assert np.allclose(action.frame_range,(0,end),atol=.0001,rtol=0), (clip,action.frame_range)
        expected={int(row[0]):row[1:] for row in json.loads((stage/(clip+'.json')).read_text())}
        errors=[]
        floor=[]
        knee=[]
        for tick in range(end+1):
            scene.frame_set(tick)
            if clip in ('Flee','Chase'):
                # Blender's importer reconstructs bone tails. Use actual joint origins.
                for side in ['.L','.R']:
                    hip=rig.pose.bones['thigh'+side].head
                    joint=rig.pose.bones['shin'+side].head
                    knee.append((hip.z-joint.z)*1000)
            obj=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
            pts=np.empty((len(obj.data.vertices),3),np.float32)
            obj.data.vertices.foreach_get('co',pts.ravel())
            assert np.isfinite(pts).all()
            low=pts.min(axis=0)
            floor.append(float(low[2]))
            if tick in expected:
                actual=np.concatenate((low,pts.max(axis=0)))
                errors.append(float(np.max(np.abs(actual-expected[tick]))))
        if knee:
            print(clip,'minimum hip to knee drop mm',min(knee),flush=True)
            assert min(knee)>35
            bounds[clip]['minimumKneeDropMM']=round(min(knee),3)
        print(clip,'worst AABB deviation in mm',max(errors)*1000,'min Z mm',min(floor)*1000,flush=True)
        assert max(errors)<.0001 and min(floor)>-.005
        bounds[clip].update(roundTripMaxBoundsErrorMM=round(1000*max(errors),5),min_z_mm=round(1000*min(floor),3))
(out/'checks.json').write_text(json.dumps(dict(files=report,measurements=bounds),indent=2))
