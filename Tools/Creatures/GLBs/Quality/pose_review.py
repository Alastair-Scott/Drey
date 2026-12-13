"""Load the final GLBs, pose them on their imported rigs and render a stress pose."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
root=Path('Assets/Creatures/Rigged').resolve()
shots={'nibbler_base':('Flee',24),'nibbler_mutated':('Attack',34),'springheel':('Vault',83),
       'bulwark':('Pursuit',37),'gallnut':('PouchHeave',112),'matriarch':('Pursuit',49)}
for name,(clip,tick) in shots.items():
    bpy.ops.wm.open_mainfile(filepath=str(root/name/(name+'.blend')))
    scene=bpy.context.scene
    scene.render.threads=4
    scene.render.resolution_x=660
    scene.render.resolution_y=480
    scene.cycles.samples=4
    scene.render.fps=100
    scene.frame_set(0)
    existing=set(scene.objects)
    src=root/'Quality'/name
    bpy.ops.import_scene.gltf(filepath=str(src/'close.glb'),bone_heuristic='BLENDER')
    skin,=[o for o in scene.objects if o.type=='MESH' and o not in existing and o.find_armature()]
    for original in existing:
        if original.type=='MESH':
            original.hide_render=True
    rig=skin.find_armature()
    rig.animation_data.use_nla=False
    act,=[a for a in bpy.data.actions if a.name.startswith(clip)]
    rig.animation_data.action=act
    scene.frame_set(tick)
    obj=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    rot=Vector((1,-.35,.08)).to_track_quat('Z','Y')
    bbox=[rot.inverted()@(obj.matrix_world@Vector(p)) for p in obj.bound_box]
    mid=rot@(sum(bbox,Vector())/8)
    scene.camera.location=mid+rot@Vector((0,0,18))
    scene.camera.rotation_euler=rot.to_euler()
    scene.camera.data.ortho_scale=1.06*max((max(col)-min(col))*scale for col,scale in zip(zip(*bbox),[1,660/480]))
    scene.render.filepath=str(src/'pose.png')
    bpy.ops.render.render(write_still=True)
