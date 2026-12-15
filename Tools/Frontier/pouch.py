"""Build a compact canvas first-aid pouch. The origin sits on the outside of the thigh."""

from pathlib import Path
from math import cos, sin
import bpy
import bmesh
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
mesh = bmesh.new()
uv = mesh.loops.layers.uv.new("Cloth")


def panel(center, size, radius, finish=0, cloth=False, angle=0):
    # Work in cm. Soft pieces are quilted across a rounded core. Keep hardware rigid.
    part = bmesh.new()
    bmesh.ops.create_cube(part, size=1)
    for v in part.verts:
        v.co = Vector([a * b for a, b in zip(v.co, size)])
    bmesh.ops.bevel(
        part, geom=part.verts[:] + part.edges[:], offset=radius, segments=3, affect="EDGES"
    )
    if cloth:
        bmesh.ops.subdivide_edges(part, edges=part.edges[:], cuts=2, use_grid_fill=True)
    part.normal_update()
    verts = {}
    for v in part.verts:
        x, y, z = v.co
        if cloth:
            a, b, c = [2 * t / d for t, d in zip(v.co, size)]
            edge = max(abs(b), abs(c))
            # A tension fold under the webbing, ripples near the stitched corners.
            p = 0.17 * sin(2.8 * z + 0.62 * y + 0.38 * sin(1.9 * y)) * edge**3 + 0.09 * sin(
                1.8 * y - 0.44 * z
            )
            x += a * (0.32 * (1 - b * b) * (1 - c * c) + p) * min(1, size[0] / 3)
            z += 0.09 * sin(0.48 * y + 0.24 * x)
            y += 0.08 * sin(0.59 * z)
        verts[v] = mesh.verts.new(
            Vector(center)
            + Vector((x, y * cos(angle) - z * sin(angle), z * cos(angle) + y * sin(angle)))
        )
    for f in part.faces:
        face = mesh.faces.new([verts[v] for v in f.verts])
        face.smooth = True
        axis = max(range(3), key=lambda i: abs(f.normal[i]))
        # U tile selects canvas, webbing, binding, metal, label or seam.
        for corner, v in zip(face.loops, f.verts):
            u = v.co.y / size[1] if axis != 1 else v.co.x / size[0]
            t = v.co.z / size[2] if axis != 2 else v.co.x / size[0]
            tile = 2 if finish == 4 and axis != 0 else finish
            corner[uv].uv = (tile + 0.5 + 0.98 * u, 0.5 + 0.98 * t)
    part.free()


# Two webbing tabs run into the existing trouser straps.
for side in (-1, 1):
    panel((-2.4, side * 6.1, 0.3), (5.8, 4.1, 3.9), 0.62, 1)
    panel((-0.8, side * 4.6, 0.5), (2.6, 2.1, 16.1), 0.41, 1)
panel((1.6, 0, 0), (7.4, 13.6, 16.6), 2.15, cloth=True)
panel((4.55, 0, -0.28), (1.9, 12.9, 14.9), 0.83, 1, True)
panel((5.12, 0, -0.23), (2.05, 12.2, 14.5), 0.98, 0, True)
# Folded lid and frayed edge, with a faded printed canvas patch.
panel((3.1, 0, 6.65), (6.8, 13.52, 3.65), 1.4, 0, True)
panel((6.1, 0, 3.78), (1.44, 12.59, 8.16), 0.68, 2, True)
panel((6.94, 0, 3.94), (0.42, 8.03, 6.72), 0.17, 4, False, -0.036)
for side in (-1, 1):
    panel((5.95, side * 5.45, -2.95), (0.54, 0.38, 6.6), 0.16, 2)
    panel((4.5, side * 6.52, 1.64), (0.58, 0.7, 9.45), 0.26, 1)
# Cinch strap, buckle and stitched pull.
panel((6.21, 0, -3.45), (0.78, 2.62, 7.29), 0.25, 1)
panel((6.65, 0, -1.8), (0.62, 3.24, 2.5), 0.23, 3)
panel((6.91, 0, -1.8), (0.39, 2.65, 1.77), 0.16, 1)
panel((6.84, -0.27, -4.5), (0.47, 2.13, 3.94), 0.21, 2, False, -0.13)
panel((7.1, -0.44, -5.69), (0.19, 1.85, 0.25), 0.08, 5)
bmesh.ops.triangulate(mesh, faces=mesh.faces[:])
mesh.normal_update()
data = bpy.data.meshes.new("MedicPouch")
mesh.to_mesh(data)
mesh.free()
for v in data.vertices:
    v.co *= 0.01
data.update()
obj = bpy.data.objects.new("SM_MedicPouch", data)
bpy.context.scene.collection.objects.link(obj)
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
out = Path("Saved/Frontier/SM_MedicPouch.fbx").resolve()
bpy.ops.export_scene.fbx(
    filepath=str(out),
    use_selection=True,
    mesh_smooth_type="FACE",
    bake_anim=False,
    axis_forward="-Y",
    axis_up="Z",
    use_tspace=True,
)
print("POUCH", len(data.polygons), obj.dimensions[:])
