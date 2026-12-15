"""Probe the render-only Blender surfaces. Level collision remains a separate check."""
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

source = Path(__file__).resolve().parents[2] / 'Saved/Blackpine/Frontier'
surfaces = {}
for layer in ('Airlock', 'Gangway', 'PodHollow', 'SpillwayMill', 'Station09', 'StationTrim', 'FreightPad', 'FacilitySignals'):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.fbx(filepath=str(source / f'SM_{layer}.fbx'))
    obj, = bpy.context.selected_objects
    mesh = obj.data
    assert mesh.color_attributes[0].name == 'Albedo' and len(mesh.uv_layers) == 1, layer
    assert not mesh.validate(verbose=True), layer
    assert all(face.area > 1e-9 for face in mesh.polygons), layer
    points = [(p.x, -p.y, p.z) for p in (obj.matrix_world @ v.co for v in mesh.vertices)]
    surfaces[layer] = BVHTree.FromPolygons(points, [tuple(f.vertices) for f in mesh.polygons])
    print(layer, len(mesh.loop_triangles), 'triangles')


def clear(layer, start, end):
    delta = Vector(end) - Vector(start)
    hit = surfaces[layer].ray_cast(Vector(start), delta.normalized(), delta.length)[0]
    assert not hit, (layer, start, end, hit)


for lane in (-1, 0, 1):
    for z in (36.5, 37.6, 38.3):
        for layer in ('Station09', 'StationTrim'):
            clear(layer, (516,-162+lane,z), (524,-162+lane,z))
            clear(layer, (550+lane,-155,z), (550+lane,-146,z))
            y = -162+lane*.42  # Capsule radius along the central route past the archive plinth.
            clear(layer, (524,y,z), (547,y,z))
    clear('SpillwayMill', (292,-28+lane,7.67), (338,-28+lane,7.67))
    clear('FreightPad', (620+lane,37,8.1), (620+lane,92,8.1))

for x,y in ((249,-51), (291,-24)):
    clear('SpillwayMill', (x-2,y,7.74), (x-.92,y,7.28))
    clear('SpillwayMill', (x-2,y,7.38), (x-.70,y,7.38))  # Existing relay sign plane.
for layer in ('Station09', 'StationTrim'):
    clear(layer, (537,-164,37.81), (539,-164,37.94))
clear('FreightPad', (629.5,65,8.83), (630.9,65,8.15))
print('BLACKPINE_SHELLS_OK')
