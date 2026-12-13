"""Open both on-disk deliverables, verify embedded maps, rest bounds and actual skin motion."""
from hashlib import sha256
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector
import numpy as np

name = sys.argv[sys.argv.index('--')+1]
dest = Path('Assets/Creatures/Rigged').resolve()/name
stats = json.loads((dest/'report.json').read_text())


def positions(obj):
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points = np.empty(len(evaluated.data.vertices)*3,dtype='f')
    evaluated.data.vertices.foreach_get('co',points)
    return points.reshape(-1,3)


def check(blend):
    mesh, = [o for o in bpy.context.scene.objects if o.type=='MESH' and o.find_armature()]
    rig, = [o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    assert len(rig.data.bones)==stats['bones']
    assert len(mesh.data.polygons)==stats['exportTriangles']
    assert len(mesh.data.uv_layers)==1
    textures = [n.image for n in mesh.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE']
    assert len(textures)==2
    assert {sha256(t.packed_file.data).hexdigest() for t in textures} == set(stats['imageHashes'].values())
    assert all(tuple(t.size)==(8192,8192) for t in textures)
    rest = positions(mesh)
    assert np.allclose(np.ptp(rest,axis=0),stats['sizeMetres'],atol=1e-5)
    if blend:
        bpy.context.scene.frame_set(13)
        assert np.abs(positions(mesh)-rest).max()>.01
        bpy.context.scene.frame_set(1)
        rig.animation_data_clear()
    for key, expected in stats['probes_12deg'].items():
        pb = rig.pose.bones[key]
        axis = (0,0,1) if key=='tail_01' else (1,0,0)
        pb.rotation_mode='QUATERNION'
        original = pb.rotation_quaternion.copy()
        pb.rotation_quaternion = Quaternion(pb.bone.matrix_local.to_3x3().inverted() @ Vector(axis), radians(12))
        delta = 1000*np.linalg.norm(positions(mesh)-rest,axis=1).max()
        pb.rotation_quaternion = original
        assert abs(delta-expected['max_mm'])<.05, (key,delta,expected)
    print(name,'blend' if blend else 'glb','verified',flush=True)


bpy.ops.wm.open_mainfile(filepath=str(dest/(name+'.blend')))
check(True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(dest/(name+'.glb')),bone_heuristic='BLENDER')
check(False)

