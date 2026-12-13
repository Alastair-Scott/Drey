"""Offline review of the sampled GLB, using the donor's lighting."""
import bpy
from pathlib import Path
from mathutils import Vector

stage = Path('Saved/Brood/Queen').resolve()
bpy.ops.wm.open_mainfile(filepath=str(Path('Assets/Creatures/Rigged/matriarch/matriarch.blend').resolve()))
scene = bpy.context.scene
scene.render.resolution_x = 560
scene.render.resolution_y = 430
scene.cycles.samples = 4
scene.render.fps = 100
scene.frame_set(0)
old = set(scene.objects)
bpy.ops.import_scene.gltf(filepath=str(stage/'sample.glb'),bone_heuristic='BLENDER')
skin, = [o for o in scene.objects if o.type=='MESH' and o not in old and o.find_armature()]
for obj in old:
    if obj.type=='MESH':
        obj.hide_render=True
rig=skin.find_armature()
rig.animation_data.use_nla=False
for clip,tick,angle in [('Sentinel',0,-.25),('Biped',30,-.6),('Biped',90,-3),('Swipe',38,-1),
                        ('Swipe',75,-1),('Swipe',105,-1),('Brood',132,-.7),('Brood',160,-.12),
                        ('Brood',160,-3),('Charge',100,-.32),('Charge',163,-.8)]:
    rig.animation_data.action = next(a for a in bpy.data.actions if a.name.startswith(clip))
    scene.frame_set(tick)
    obj=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    rot=Vector((1,angle,.07)).to_track_quat('Z','Y')
    bbox=[rot.inverted()@(obj.matrix_world@Vector(p)) for p in obj.bound_box]
    mid=rot@(sum(bbox,Vector())/8)
    scene.camera.location=mid+rot@Vector((0,0,18))
    scene.camera.rotation_euler=rot.to_euler()
    scene.camera.data.ortho_scale=1.03*max((max(col)-min(col))*scale for col,scale in zip(zip(*bbox),[1,560/430]))
    scene.render.filepath=str(stage/f'{clip}{tick}_{angle}.png')
    bpy.ops.render.render(write_still=True)
