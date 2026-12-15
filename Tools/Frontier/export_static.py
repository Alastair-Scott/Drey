"""Convert reduced +Y-up GLBs into floor-centred, +X-facing Unreal props."""

import math
import sys

import bpy as b
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from split_pod import split_pod


def export(low, dest):
    b.ops.object.select_all(action="DESELECT")
    low.select_set(True)
    b.context.view_layer.objects.active = low
    b.ops.export_scene.fbx(
        filepath=str((dest / (low.name + ".fbx")).resolve()),
        use_selection=True,
        mesh_smooth_type="FACE",
        bake_anim=False,
        axis_forward="-Y",
        axis_up="Z",
        use_tspace=True,
    )
    print("DIRECT", low.name, len(low.data.loop_triangles), low.dimensions[:], flush=True)


angles = {"Seat": 0, "Logger": -90, "Winch": 180, "Decon": 0}
for name in sys.argv[sys.argv.index("--") + 1 :]:
    if name in ("Ash", "Finch", "Rook", "Pip"):
        continue
    dest = Path("Saved/Frontier/Direct") / name
    b.ops.wm.read_factory_settings(use_empty=True)
    b.ops.import_scene.gltf(
        filepath=str((dest / (name + ".glb")).resolve()), import_shading="NORMALS"
    )
    low = next(o for o in b.context.scene.objects if o.type == "MESH")
    low.data.transform(Matrix.Rotation(math.radians(angles.get(name, 90)), 4, "Z"))
    low.data.update()
    points = np.array([v.co for v in low.data.vertices])
    center = (points.min(0) + points.max(0)) * 0.5
    center[2] = points[:, 2].min()
    low.data.transform(Matrix.Translation(Vector(-center)))
    low.name = "SM_" + name
    low.data.materials.clear()
    export(low, dest)
    if name == "DropPod":
        for part in split_pod(low):
            export(part, dest)
