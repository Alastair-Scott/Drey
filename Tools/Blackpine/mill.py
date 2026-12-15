"""Build moving switch parts, patch the saws and align the mill collision. Blender 5.2."""
from pathlib import Path
import sys
import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
import valley as v
from abutments import abutments, cabinets

stage = v.OUT.parent / 'Frontier/Direct'
v.OUT = v.OUT.parent / 'Mill'
v.OUT.mkdir(exist_ok=True)
v.board = lambda *args: None
v.mill(abutments, cabinets, open_gates=True, collision=True)


def read(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(stage / name / ('SM_' + name + '.fbx')))
    src, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    mesh = bmesh.new()
    mesh.from_mesh(src.data)
    bmesh.ops.transform(mesh, matrix=src.matrix_world, verts=mesh.verts[:])
    bpy.data.objects.remove(src, do_unlink=True)
    return mesh


def save(mesh, name):
    data = bpy.data.meshes.new(name)
    mesh.to_mesh(data)
    mesh.free()
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(v.OUT / (name + '.fbx')), use_selection=True,
        axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', use_tspace=True)
    print(name, len(data.loop_triangles), obj.dimensions[:], flush=True)


# The hub passes through the front apron. The old cabinet UVs remain on both halves.
relay = read('Relay')
pin = Vector((.258, -.023, .509))
for handle in (False, True):
    part = relay.copy()
    bmesh.ops.bisect_plane(part, geom=part.verts[:] + part.edges[:] + part.faces[:],
        dist=.000001, plane_co=pin, plane_no=Vector((1,0,0)),
        clear_inner=handle, clear_outer=not handle)
    if handle:
        bmesh.ops.translate(part, verts=part.verts[:], vec=-pin)
    else:
        # Close the cut with a dark spindle seat. Sample the original iron texture.
        uv = part.loops.layers.uv.active
        sample = min(part.faces, key=lambda f: (f.calc_center_median() - pin).length_squared)
        patch = sample.loops[0][uv].uv.copy()
        core = bmesh.ops.create_cone(part, cap_ends=True, cap_tris=True, segments=24,
            radius1=.081, radius2=.081, depth=.038)
        for vert in core['verts']:
            x,y,z = vert.co
            vert.co = Vector((z+.238,x-.016,y+.508))
            for corner in vert.link_loops:
                corner[uv].uv = patch + Vector((x+z*.44,y+z*.36))*.038
    save(part, 'SM_RelayLever' if handle else 'SM_RelayBody')
relay.free()

# Seal small scan holes. Preserve UV islands on the old faces and take colours
# for the narrow fills from adjacent surfaces, avoiding unrelated atlas islands.
saw = read('Sawmill')
uv = saw.loops.layers.uv.active
bmesh.ops.remove_doubles(saw, verts=saw.verts[:], dist=.00004)
rim = [e for e in saw.edges if e.is_boundary]
patches = bmesh.ops.holes_fill(saw, edges=rim, sides=18)['faces']
filled = set(patches)
for f in patches:
    edge = max(f.edges, key=lambda e:e.calc_length())
    old = next((loop for loop in edge.link_loops if loop.face not in filled), None)
    if old is None:
        continue
    patch = old[uv].uv.lerp(old.link_loop_next[uv].uv,.5)
    for c in f.loops:
        p = c.vert.co - old.vert.co
        c[uv].uv = patch + Vector((p.x+p.z*.32,p.y+p.z*.41))*.044
    f.smooth = True
print('Sawmill seams',len(rim),sum(e.is_boundary for e in saw.edges),len(patches))
bmesh.ops.triangulate(saw, faces=patches)
saw.normal_update()
save(saw,'SM_SawLine')
