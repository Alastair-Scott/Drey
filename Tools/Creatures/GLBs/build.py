"""Blender 5.2 background builder. Run through build.ps1 from the project root."""

import json
from math import radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from fits import FITS, skeleton

name = sys.argv[sys.argv.index('--')+1]
fit = FITS[name]
stage = Path('Saved/Brood').resolve()/name
dest = Path('Assets/Creatures/Rigged').resolve()/name
dest.mkdir(exist_ok=True, parents=True)
stats = json.loads((stage/'source.json').read_text())
data = np.load(stage/'mesh.npz')
xyz, faces = data['xyz'], data['faces']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.render.fps = 24


def material():
    mat = bpy.data.materials.new('M_'+name)
    if not mat.node_tree:
        mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')

    def node(kind, x, y):
        item = tree.nodes.new('ShaderNode'+kind)
        item.location = (x,y)
        return item

    def texture(stem, y):
        tex = node('TexImage', -1040, y)
        tex.image = bpy.data.images.load(str(stage/(stem+'.jpg')))
        tex.image.name = name+'_'+stem+'.jpg'
        if stem=='orm':
            tex.image.colorspace_settings.name = 'Non-Color'
        tex.image.pack()
        tex.image.filepath = '//'+tex.image.name
        return tex.outputs['Color']

    tint = node('MixRGB',-500,340)
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1
    tint.inputs[2].default_value = (*fit.tint,1)
    tint.label = 'Coat balance (linear)'
    tree.links.new(texture('color',340), tint.inputs[1])
    tree.links.new(tint.outputs[0],shader.inputs['Base Color'])
    split = node('SeparateColor',-700,-30)
    tree.links.new(texture('orm',-30),split.inputs[0])
    tree.links.new(split.outputs[1],shader.inputs['Roughness'])
    metal = node('Math',-460,-180)
    metal.operation = 'MULTIPLY'
    metal.inputs[1].default_value = .15
    metal.label = 'Suppress spurious metal on organic surfaces'
    tree.links.new(split.outputs[2],metal.inputs[0])
    tree.links.new(metal.outputs[0],shader.inputs['Metallic'])
    return mat


mesh = bpy.data.meshes.new(name)
mesh.from_pydata(xyz.tolist(), [], faces.tolist())
mesh.update()
assert not mesh.validate(), "Invalid working geometry"
mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
uv = mesh.uv_layers.new(name='UVMap')
uv.data.foreach_set('uv', data['uv'].ravel())
skin = bpy.data.objects.new('SK_'+name,mesh)
scene.collection.objects.link(skin)
skin.data.materials.append(material())
arm = bpy.data.armatures.new(name+'_skeleton')
rig = bpy.data.objects.new('Rig_'+name,arm)
scene.collection.objects.link(rig)
rig.select_set(True)
rig.show_in_front = True
arm.display_type = 'STICK'
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
bones = skeleton(fit)
for key, (parent, a, b) in bones.items():
    bone = arm.edit_bones.new(key)
    bone.head, bone.tail = Vector(a)*fit.length/100, Vector(b)*fit.length/100
    if parent:
        bone.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
groups = [skin.vertex_groups.new(name=k) for k in bones]
for vertex, (indices, amounts) in enumerate(zip(data['groups'].tolist(), data['weights'].tolist())):
    for idx, value in zip(indices,amounts):
        if value:
            groups[idx].add([vertex],value,'REPLACE')
skin.parent = rig
skin.modifiers.new('Skin','ARMATURE').object = rig
skin.select_set(True)
bpy.context.view_layer.update()


def rotate(key, axis, angle):
    pb = rig.pose.bones[key]
    local = pb.bone.matrix_local.to_3x3().inverted() @ Vector(axis)
    pb.rotation_quaternion = Quaternion(local,radians(angle))


def evaluated():
    bpy.context.view_layer.update()
    current = skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points = np.empty(len(xyz)*3,dtype=np.float32)
    current.data.vertices.foreach_get('co',points)
    return points.reshape(-1,3)


def reset():
    for pb in rig.pose.bones:
        pb.rotation_quaternion.identity()


def measure():
    baseline = evaluated()
    assert np.max(np.abs(baseline-xyz)) < 1e-5
    probes = ['head','jaw','tail_01','upper_arm.L','thigh.R']
    if fit.extra:
        probes.append(fit.extra[0]+'_1.L')
    x, y, z = xyz.T/fit.length
    checks = {}
    for key in probes:
        rotate(key,(0,0,1) if key=='tail_01' else (1,0,0),12)
        delta = np.linalg.norm(evaluated()-baseline,axis=1)
        target = np.array(bones[key][2])*fit.length/100
        dist = np.linalg.norm(xyz-target,axis=1)
        near = np.argpartition(dist,99)[:100]
        control = (y<-.33) if key.startswith(('tail','thigh')) else (y>.30)
        if key.startswith('scythe'):
            control = (z<.10)&(y<-.16)&(np.abs(x)<.09)
        if key.startswith('pouch'):
            control = x<-.06
        checks[key] = dict(max_mm=round(float(delta.max()*1000),3),
                           target_median_mm=round(float(np.median(delta[near])*1000),3),
                           control_max_mm=round(float(delta[control].max()*1000),3),
                           moved_over_1mm=int((delta>.001).sum()))
        reset()
    print('PROBES',checks,flush=True)
    stats['probes_12deg'] = checks


measure()
# Export the rest rig only. Attach the untouched JPEG buffers after export to avoid
# Blender re-encoding packed ORM channels or stripping scalar material factors.
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=str(stage/'skin.glb'),export_format='GLB',
                          use_selection=True,export_materials='NONE',export_animations=False,
                          export_texcoords=True,export_normals=True,export_yup=True)


def pose_keys():
    scene.frame_start, scene.frame_end = 1, 49
    angles = {'head':-9,'jaw':7,'tail_01':10,'tail_03':7,'upper_arm.L':-13,
              'forearm.L':-12,'thigh.R':10,'shin.R':-10,'ear.L':9}
    if fit.extra:
        angles[fit.extra[0]+'_1.L'] = -16
    for frame, strength in [(1,0),(13,1),(25,0),(37,-.55),(49,0)]:
        for key, angle in angles.items():
            axis = (0,0,1) if key.startswith('tail') else (1,0,0)
            rotate(key,axis,angle*(max(strength,0) if key=='jaw' else strength))
            rig.pose.bones[key].keyframe_insert(data_path='rotation_quaternion',frame=frame)
    rig.animation_data.action.name = 'QA_Flex_'+name
    scene.frame_set(1)


pose_keys()
stats.update(uniformScale=float(data['scale']),sizeMetres=np.ptp(xyz,axis=0).tolist(),
             bones=len(bones),weldedVertices=len(xyz),exportTriangles=len(faces),baseColorFactor=fit.tint,
             metallicFactor=.15)
scene.world = bpy.data.worlds.new('Studio')
if not scene.world.node_tree:
    scene.world.use_nodes = True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value = (.23,.24,.26,1)
scene.render.engine = 'CYCLES'
scene.cycles.samples = 6
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 2
scene.render.threads_mode = 'FIXED'
scene.render.threads = 6
scene.render.resolution_x = 900
scene.render.resolution_y = 620
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
L = fit.length
target = Vector((0,0,float(xyz[:,2].max()/2)))
for label, offset, power, color in [
    ('Key',(1.1,-1.3,1.7),70,(1,.91,.83)),
    ('Fill',(.4,1,.7),23,(.77,.85,1)),
    ('Edge',(-1.2,.8,1.3),100,(.95,.95,1))]:
    light = bpy.data.lights.new(label,'AREA')
    light.energy = power*L*L
    light.shape='DISK'
    light.size=1.2*L
    light.color=color
    ob=bpy.data.objects.new(label,light)
    scene.collection.objects.link(ob)
    ob.location = target + Vector(offset)*L
    ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
camera = bpy.data.cameras.new('Review')
scene.camera = bpy.data.objects.new('Review',camera)
scene.collection.objects.link(scene.camera)
camera.type='ORTHO'
camera.clip_start=.01
camera.clip_end=200


def view(frame, direction):
    scene.frame_set(frame)
    rotation = Vector(direction).to_track_quat('Z','Y')
    points = evaluated() @ np.array(rotation.to_matrix())
    center = rotation @ Vector((points.min(axis=0)+points.max(axis=0))/2)
    scene.camera.location = center + Vector(direction).normalized()*L*3
    scene.camera.rotation_euler = rotation.to_euler()
    width, height, _ = np.ptp(points,axis=0)
    camera.ortho_scale = 1.12*max(width,height*900/620)


view(1,(1,-.12,.10))
for obj in scene.objects:
    obj.hide_set(obj.type in {'LIGHT','CAMERA'})
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space = area.spaces.active
        space.region_3d.view_location = target
        space.region_3d.view_distance = L*1.5
        space.region_3d.view_rotation = Vector((1,-.65,.32)).to_track_quat('Z','Y')
        space.shading.color_type = 'TEXTURE'
skin.select_set(False)
bpy.ops.wm.save_as_mainfile(filepath=str(dest/(name+'.blend')))
for frame, label, direction in [(1,'rest',(1,-.12,.10)),(13,'flex',(1,-1.12,.32))]:
    view(frame,direction)
    scene.render.filepath = str(stage/(label+'.png'))
    bpy.ops.render.render(write_still=True)
(stage/'build.json').write_text(json.dumps(stats,indent=2))

