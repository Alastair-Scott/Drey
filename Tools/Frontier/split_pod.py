"""Cut a working hatch in the aligned capsule. Keep both pivots at the landing feet."""

import bpy
import bmesh
from mathutils import Vector


def panel(piece, centre, size, slope=0.0):
    # Give the liner real depth and rolled edges, including on the top and sill.
    block = bmesh.ops.create_cube(piece, size=1, calc_uvs=True)["verts"]
    for v in block:
        v.co = Vector([a * b for a, b in zip(v.co, size)])
        v.co.x -= slope * v.co.z
        v.co += Vector(centre)
    edges = {e for v in block for e in v.link_edges}
    for v in block:
        for f in v.link_faces:
            f.material_index = 1
    bmesh.ops.bevel(
        piece, geom=[*block, *edges], offset=0.003, segments=3, affect="EDGES", material=1
    )


def split_pod(closed):
    source = bmesh.new()
    source.from_mesh(closed.data)
    bmesh.ops.remove_doubles(source, verts=source.verts[:], dist=1e-6)
    for axis, distance in [(1, -0.165), (1, 0.165), (2, 0.20), (2, 0.80), (0, 0.12)]:
        normal = Vector([float(i == axis) for i in range(3)])
        bmesh.ops.bisect_plane(
            source,
            geom=source.verts[:] + source.edges[:] + source.faces[:],
            dist=1e-6,
            plane_co=distance * normal,
            plane_no=normal,
        )
    for face in source.faces:
        x, y, z = face.calc_center_median()
        face.material_index = int(x >= 0.12 and abs(y) <= 0.165 and 0.20 <= z <= 0.80)
    for hatch, name in enumerate(("PodShell", "PodHatch")):
        piece = source.copy()
        bmesh.ops.delete(
            piece, geom=[f for f in piece.faces if f.material_index != hatch], context="FACES"
        )
        for face in piece.faces:
            face.material_index = 0
        # A sealed steel inner panel conceals the back of the porthole casting.
        # The frame tapers with the capsule. Heights are measured above the original feet.
        if hatch:
            panel(piece, (0.19, 0, 0.50), (0.034, 0.324, 0.596), 0.182)
            for side in (-1, 1):
                panel(piece, (0.204, 0.155 * side, 0.50), (0.070, 0.017, 0.597), 0.17)
                for z in (0.28, 0.53, 0.72):
                    panel(
                        piece,
                        (0.193 - 0.18 * (z - 0.50), 0.139 * side, z),
                        (0.061, 0.036, 0.044),
                        0.18,
                    )
            for z in (0.235, 0.392, 0.586, 0.758):
                panel(piece, (0.169 - 0.182 * (z - 0.50), 0, z), (0.019, 0.267, 0.018), 0.182)
        else:
            for side in (-1, 1):
                panel(piece, (0.178, 0.17 * side, 0.50), (0.116, 0.021, 0.604), 0.161)
                panel(piece, (0.208, 0.16 * side, 0.50), (0.019, 0.013, 0.602), 0.161)
            panel(piece, (0.134, 0, 0.806), (0.129, 0.348, 0.027))
            panel(piece, (0.193, 0, 0.192), (0.166, 0.339, 0.016))
        bmesh.ops.triangulate(piece, faces=piece.faces[:])
        piece.normal_update()
        mesh = bpy.data.meshes.new(name)
        mesh.materials.append(bpy.data.materials.new("Capsule"))
        mesh.materials.append(bpy.data.materials.new("Jamb"))
        piece.to_mesh(mesh)
        piece.free()
        mesh.update()
        obj = bpy.data.objects.new("SM_" + name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        yield obj
    source.free()
