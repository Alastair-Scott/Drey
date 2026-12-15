"""Blender 5.2. Fit and skin one cleaned scan, then measure the imported jog."""

import json
import sys

import bmesh
import bpy as b
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector

tmp = Path("Saved/Frontier")
name = sys.argv[sys.argv.index("--") + 1]
base = tmp / "Direct" / name


def read(src):
    b.ops.wm.read_factory_settings(use_empty=True)
    b.ops.import_scene.gltf(filepath=str(src.resolve()), import_shading="NORMALS")
    return max(
        (o for o in b.context.scene.objects if o.type == "MESH"), key=lambda x: len(x.data.vertices)
    )


def select(o):
    b.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    b.context.view_layer.objects.active = o


o = read(base / (name + ".glb"))
# Smooth the fitted surface across glTF vertex splits while retaining per-corner UVs.

surface = bmesh.new()
surface.from_mesh(o.data)
bmesh.ops.remove_doubles(surface, verts=surface.verts[:], dist=0.000001)
surface.to_mesh(o.data)
surface.free()
select(o)
b.ops.object.shade_smooth()

b.ops.import_scene.fbx(filepath=str((tmp / "jog.fbx").resolve()), use_image_search=False)
s = b.context.scene
arm = next(p for p in s.objects if p.type == "ARMATURE")
for v in list(s.objects):
    if v != arm and v != o:
        b.data.objects.remove(v, do_unlink=True)
act = arm.animation_data.action
arm.animation_data.action = None
for pose in arm.pose.bones:
    pose.matrix_basis = Matrix.Identity(4)
b.context.view_layer.update()
print("root", arm.matrix_world)
# Work in a common frame with feet at zero. Rotate the forearms onto Manny's A pose.
P = np.array([o.matrix_world @ v.co for v in o.data.vertices])
# Align the scan with the frontal A pose and remove capture offsets.
if name == "Pip":
    P[:, :2] = P[:, [1, 0]] * [1, -1]
P[:, 2] -= P[:, 2].min()
P /= P[:, 2].max()
P[:, 1] -= {"Pip": -0.026, "Rook": -0.031, "Finch": 0, "Ash": 0}[name]

side = np.where(P[:, 0] >= 0, 1.0, -1.0)
P[:, 0] *= side
x, y, z = P.T


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def blend(a, b, t):
    return a + (b - a) * t[:, None]


def joint(n):
    return np.array(arm.matrix_world @ arm.data.bones[n].head_local)


def segment(a, end_point, n, u):
    start, end = joint(n), joint(u)
    axis = np.array(end_point) - a
    M = np.array(Vector(axis).rotation_difference(Vector(end - start)).to_matrix())
    return (P - np.array(a)) @ M.T * (np.linalg.norm(end - start) / np.linalg.norm(axis)) + start


# Shoulder, elbow, wrist, knuckle landmarks in normalized scan coordinates.
S, E, W, H, span = {
    "Pip": (
        [0.113, 0.016, 0.794],
        [0.164, 0.021, 0.666],
        [0.225, -0.014, 0.55],
        [0.24, -0.039, 0.494],
        1.0,
    ),
    "Finch": (
        [0.097, 0.012, 0.79],
        [0.137, 0.009, 0.664],
        [0.194, -0.009, 0.55],
        [0.213, -0.025, 0.494],
        0.87,
    ),
    "Rook": (
        [0.161, 0.015, 0.79],
        [0.235, -0.008, 0.666],
        [0.273, -0.052, 0.55],
        [0.283, -0.078, 0.494],
        1.31,
    ),
}["Pip" if name == "Ash" else name]
upper = segment(S, E, "upperarm_l", "lowerarm_l")
lower = segment(E, W, "lowerarm_l", "hand_l")
hand = segment(W, H, "hand_l", "middle_01_l")
isarm = (
    ease(
        (
            x / span
            - np.interp(
                z,
                [0.39, 0.5, 0.57, 0.61, 0.645, 0.68, 0.75, 0.81, 0.85],
                [0.158, 0.158, 0.143, 0.137, 0.124, 0.109, 0.096, 0.09, 0.085],
            )
        )
        / np.interp(z, [0.64, 0.68, 0.73, 0.8], [0.018, 0.012, 0.046, 0.055])
        + 0.5
    )
    * ease((z - 0.38) / 0.035)
    * ease((0.865 - z) / 0.044)
)
elbow = ease((0.666 - z + 0.38 * (x - E[0])) / 0.085 + 0.5)
wrist = ease((0.55 - z + 0.19 * (x - W[0])) / 0.055 + 0.5)
arms = blend(blend(upper, lower, elbow), hand, wrist)
fit = P * 1.825
if name == "Rook":
    # Retain the broad shoulder plates but align the hip and boot centres to Manny.
    fit[:, 0] *= np.interp(z, [0, 0.42, 0.7, 1], [0.76, 0.78, 0.94, 0.94])
    fit[:, 1] *= 0.84
fit[:, 1] += np.interp(
    z, [0, 0.19, 0.29, 0.51, 0.70, 0.82, 1], [0.005, 0.005, -0.013, -0.018, -0.011, 0.0, 0.0]
)
fit[:, 0] -= np.interp(z, [0, 0.25, 0.49, 0.59], [0.018, 0.022, 0.012, 0]) * ease(x / 0.065)
fit[:, 2] = np.interp(
    z, [0, 0.084, 0.282, 0.51, 0.80, 0.90, 1], [0, 0.101, 0.504, 0.936, 1.44, 1.625, 1.825]
)
fit = blend(fit, arms, isarm)
fit[:, 0] *= side
# Bind to Manny's unmodified reference transforms. Keep the helmet and gloves rigid.
weights = {}


def add(n, w):
    weights[n] = weights.get(n, 0.0) + w


def pair(n, w):
    for sign, suffix in [(1, "_l"), (-1, "_r")]:
        add(n + suffix, w * (side == sign))


grip = isarm * wrist
pair("hand", grip)
pair("lowerarm", isarm * (1 - wrist) * elbow)
pair("upperarm", isarm * (1 - elbow))
legs = ease((0.513 - z + 0.16 * (x - 0.06)) / 0.110 + 0.5) * ease((x + 0.012) / 0.055)
knees = ease((0.282 - z + 0.15 * y) / 0.089 + 0.5)
foot = ease((0.084 - z) / 0.06 + 0.5)
toe = ease((-y - 0.081) / 0.04 + 0.5)
leg = legs * (1 - isarm)
pair("thigh", leg * (1 - knees))
pair("calf", leg * knees * (1 - foot))
pair("foot", leg * foot * (1 - toe))
pair("ball", leg * foot * toe)
body = 1 - isarm - leg
prev = np.ones(len(P))
for n, h, width in [
    ("pelvis", 0.565, 0.08),
    ("spine_01", 0.595, 0.07),
    ("spine_02", 0.627, 0.07),
    ("spine_03", 0.67, 0.07),
    ("spine_04", 0.745, 0.11),
    ("spine_05", 0.859, 0.04),
    ("neck_01", 0.876, 0.027),
    ("neck_02", 0.891, 0.022),
]:
    follow = ease((z - h) / width + 0.5)
    add(n, body * (prev - follow))
    prev = follow
add("head", body * prev)
mat = np.stack(list(weights.values()), axis=1)
# Smooth transitions over actual mesh edges including duplicate UV vertices.
_, ix = np.unique(
    P * np.column_stack((side, np.ones_like(side), np.ones_like(side))), axis=0, return_inverse=True
)
ix = ix.ravel()
N = ix.max() + 1
E = np.array([e.vertices[:] for e in o.data.edges])
E = ix[E]
E = np.unique(np.vstack([E, E[:, ::-1]]), axis=0)
a, d = E.T
idx = np.unique(ix, return_index=True)[1]


def smooth(vals, it, k):
    v = vals[idx]
    counts = np.maximum(1, np.bincount(a, minlength=N))[:, None]
    for _ in range(it):
        w = np.zeros_like(v)
        np.add.at(w, a, v[d])
        v = v * (1 - k) + k * w / counts
    return v[ix]


mat = smooth(mat, 10 if name == "Rook" else 6, 0.48)
orig = np.column_stack((x * side, y, z)) * 1.825
fit = orig + smooth(fit - orig, 6, 0.50)
mat[mat < 0.003] = 0
mat[np.arange(len(P))[:, None], np.argsort(mat, axis=1)[:, :-4]] = 0
mat /= mat.sum(axis=1, keepdims=True)
assert np.isfinite(mat).all()
o.data.vertices.foreach_set("co", (fit * 100).astype(np.float32).ravel())
if o.data.has_custom_normals:
    select(o)
    b.ops.mesh.customdata_custom_splitnormals_clear()
o.data.update()
for j, n in enumerate(weights):
    if mat[:, j].max() == 0:
        continue
    g = o.vertex_groups.new(name=n)
    for i in np.flatnonzero(mat[:, j] > 0):
        g.add([int(i)], float(mat[i, j]), "REPLACE")
o.name = "SK_" + name
o.parent = arm
o.matrix_parent_inverse = Matrix.Identity(4)
o.matrix_basis = Matrix.Identity(4)
mod = o.modifiers.new("Manny", "ARMATURE")
mod.object = arm
select(o)
arm.select_set(True)
b.context.view_layer.update()
print("skin", len(o.vertex_groups), len(arm.data.bones), o.dimensions[:])
assert arm.name == "root"
s.unit_settings.scale_length = 0.01
arm.scale = (1, 1, 1)
b.context.view_layer.update()
o.data.materials.clear()
b.ops.export_scene.fbx(
    mesh_smooth_type="FACE",
    filepath=str((base / (o.name + ".fbx")).resolve()),
    use_selection=True,
    object_types={"ARMATURE", "MESH"},
    add_leaf_bones=False,
    bake_anim=False,
    apply_unit_scale=True,
)
s.unit_settings.scale_length = 1
arm.scale = (0.01, 0.01, 0.01)
arm.animation_data.action = act
edge = np.array([e.vertices[:] for e in o.data.edges])


def lengths(points):
    return np.linalg.norm(points[edge[:, 0]] - points[edge[:, 1]], axis=1)


rest = lengths(fit)
measurements = []
for frame in range(1, 56, 4):
    s.frame_set(frame)
    evaluated = o.evaluated_get(b.context.evaluated_depsgraph_get())
    vertices = np.array([evaluated.matrix_world @ v.co for v in evaluated.data.vertices])
    ratio = lengths(vertices) / np.maximum(rest, 0.00001)
    measurements.append(float(np.mean((rest > 0.002) & (ratio > 1.25))))
report = dict(
    mesh=name,
    bones=len(arm.data.bones),
    weighted=len(o.vertex_groups),
    triangles=len(o.data.loop_triangles),
    height=float(np.ptp(fit[:, 2])),
    max_stretch_fraction=max(measurements),
)
print("RIG", report)
assert len(arm.data.bones) == 161 and max(measurements) < 0.10
(base / "rig.json").write_text(json.dumps(report, indent=2))
