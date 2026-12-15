"""Bake an in-place boarding performance for Manny. Run from the project root in Blender 5.2."""

from math import radians, sqrt, sin, pi
from pathlib import Path
import json

import bpy
from mathutils import Matrix, Quaternion, Vector

work = Path("Saved/Frontier/Board").resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(work / "idle.fbx"), use_image_search=False)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
assert arm.name == "root" and len(arm.pose.bones) == 161
scene.frame_set(1)
idle = {b.name: b.matrix.copy() for b in arm.pose.bones}
rest = {b.name: b.bone.matrix_local.copy() for b in arm.pose.bones}
arm.animation_data_clear()
# The shipped idle collapses a spare forearm helper to zero scale. A singular
# transform breaks the FBX importer's conversion of the hierarchy to quaternions.
arm.pose.bones["lowerarm_l_001"].scale = (1, 1, 1)
assert all(min(b.scale) > 0 for b in arm.pose.bones)
arm.scale = (1, 1, 1)
scene.unit_settings.scale_length = 0.01
scene.frame_start, scene.frame_end, scene.render.fps = 0, 150, 60
scene.render.fps_base = 1
previous = {}
expected = []
errors = []


def smooth(a, b, t):
    u = min(1, max(0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def pitch(degrees):
    return Quaternion((1, 0, 0), radians(degrees))


def turn(degrees):
    return Quaternion((0, 0, 1), -radians(degrees))


def lean(degrees):
    return Quaternion((0, 1, 0), radians(degrees))


def transform(p, q):
    return Matrix.LocRotScale(p, q, None)


def pose(name, q, p=None):
    """Resolve an absolute orientation against the parent's authored transform."""
    b = arm.pose.bones[name]
    parent = b.parent.name if b.parent else None
    base = world[parent] @ rest[parent].inverted() @ rest[name] if parent else rest[name]
    if p is None:
        p = base.translation
    world[name] = transform(p, q)
    local = base.inverted() @ world[name]
    rotation = local.to_quaternion()
    if name in previous:
        rotation.make_compatible(previous[name])
    previous[name] = rotation.copy()
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = rotation
    b.location = local.translation
    b.scale = (1, 1, 1)
    for field in ("rotation_quaternion", "location"):
        b.keyframe_insert(field, frame=frame, group=name)


def direction(a, b, source=rest):
    return source[b].translation - source[a].translation


def ankle(s):
    """Footprints in the stationary pod frame. Remove the animated stage transform."""
    name = "foot_" + s
    first = idle[name].translation
    right = s == "r"
    lift, land = (0.13, 0.60) if right else (0.565, 0.95)
    plant = Vector((-13, -64, 32.2) if right else (13, -77, 32.2))
    p = first.lerp(plant, smooth(lift + (0.035 if right else 0.077), land, t))
    p.z = (
        first.z
        + (32.2 - first.z) * smooth(lift, land - (0.145 if right else 0.185), t)
        + (13 if right else 10) * sin(pi * smooth(lift, land, t))
    )
    q = idle[name].to_quaternion().slerp(rest[name].to_quaternion(), smooth(lift, land, t))
    # Peel the heel up before swinging the boot over the coaming.
    q = (
        pitch(
            -16 * sin(pi * smooth(lift, land - 0.11, t))
            + 6 * sin(pi * smooth(land - 0.16, land, t))
        )
        @ q
    )
    if t >= land:
        p, q = plant, rest[name].to_quaternion()
    if right:
        # Short inside step during the pivot. Finish wide enough to brace in the seat.
        a, b = smooth(1.115, 1.385, t), smooth(1.505, 1.795, t)
        p = p.lerp(Vector((-3, -63, 32.2)), a).lerp(Vector((14, -75, 32.2)), b)
        p.z += 5 * sin(pi * a) + 6 * sin(pi * b)
        angle = 78 * a + 102 * b
    else:
        a = smooth(1.30, 1.615, t)
        p = p.lerp(Vector((-14, -77, 32.2)), a)
        p.y -= 12 * sin(pi * a)
        p.z += 7 * sin(pi * a)
        angle = 22 * smooth(1.13, 1.305, t) + 133 * a + 25 * smooth(1.615, 1.80, t)
    return turn(-yaw) @ (p - origin), turn(angle - yaw) @ q


def leg(s, sign):
    thigh, calf, foot = [k + "_" + s for k in ("thigh", "calf", "foot")]
    hip = world["pelvis"] @ (rest["pelvis"].inverted() @ rest[thigh].translation)
    target, q = ankle(s)
    thigh_axis, calf_axis = direction(thigh, calf), direction(calf, foot)
    a, b = thigh_axis.length, calf_axis.length
    axis = (target - hip).normalized()
    length = min((target - hip).length, a + b - 0.08)
    offset = (a * a - b * b + length * length) / (2 * length)
    # Match the original knee plane at rest, then point the knee towards the toes.
    start = direction(thigh, calf, idle)
    old_axis = direction(thigh, foot, idle).normalized()
    pole = (start - old_axis * start.dot(old_axis)).normalized()
    boot = q @ rest[foot].to_quaternion().inverted()
    ahead = (boot @ Vector((0.17 * sign, -1, 0))).lerp(Vector((0.2 * sign, -1, 0)), 0.56)
    pole = pole.lerp(ahead, smooth(0.02, 0.40, t))
    plane = (pole - axis * axis.dot(pole)).normalized()
    knee = hip + axis * offset + plane * sqrt(max(0, a * a - offset * offset))
    for joint, bone, aim in ((thigh, thigh_axis, knee - hip), (calf, calf_axis, target - knee)):
        rot = idle[joint].to_quaternion().slerp(rest[joint].to_quaternion(), release)
        aligned = turn(-19 * release * (boot @ Vector((0, -1, 0))).x) @ rot
        old = aligned @ rest[joint].to_quaternion().inverted() @ bone
        pose(joint, old.rotation_difference(aim) @ aligned)
    pose(foot, q)
    errors.append(((world[foot].translation - target).length, t, foot))
    pose("ik_" + foot, q, world[foot].translation)


def arms(s, sign):
    clav, upper, lower, hand = [k + "_" + s for k in ("clavicle", "upperarm", "lowerarm", "hand")]
    pose(clav, idle[clav].to_quaternion().slerp(chest @ rest[clav].to_quaternion(), release))
    swing = sign * (
        23 * bump(0.09, 0.50, 0.78) - 16 * bump(0.50, 0.87, 1.21) + 13 * bump(1.08, 1.36, 1.79)
    )
    brace = bump(1.68, 2.08, 2.42)
    sit = smooth(1.81, 2.41, t)
    # Counterbalance the lifted leg, then reach forward as the hips move back.
    spread = 8 + 6 * bump(0.17, 0.55, 1.02) + 6 * brace + 5 * sit
    shoulder = -5 + swing + 7 * brace - 3 * sit
    elbow = 20 + swing + 18 * bump(0.05, 0.50, 1.09) + 18 * brace + 53 * sit
    twist = turn(torso * 0.67)
    for joint, child, angle, width in (
        (upper, lower, shoulder, spread),
        (lower, hand, elbow, 2 - 8 * sit),
    ):
        original = direction(joint, child)
        target = twist @ pitch(-angle) @ lean(-sign * width) @ Vector((0, 0, -1))
        aligned = original.rotation_difference(target) @ rest[joint].to_quaternion()
        pose(joint, idle[joint].to_quaternion().slerp(aligned, release))
    relative = idle[lower].to_quaternion().inverted() @ idle[hand].to_quaternion()
    pose(hand, pitch(8 * sit) @ world[lower].to_quaternion() @ relative)
    if s == "r":
        pose("ik_hand_gun", world[hand].to_quaternion(), world[hand].translation)
    pose("ik_" + hand, world[hand].to_quaternion(), world[hand].translation)


def bump(start, peak, end):
    return smooth(start, peak, t) - smooth(peak, end, t)


for frame in range(151):
    t = frame / 60
    world = {name: idle[name] for name in ("ik_foot_root", "ik_hand_root")}
    release = smooth(0, 0.40, t)
    # These curves are shared with the stage actor. No travel is baked into root.
    yaw = 180 * smooth(1.15, 1.80, t)
    origin = Vector(
        (0, -76 * smooth(0.20, 1.15, t) - 43 * smooth(1.80, 2.45, t), 24 * smooth(0.57, 1.02, t))
    )
    sit = smooth(1.80, 2.39, t)
    load = bump(0.05, 0.49, 0.94)
    rise = bump(0.63, 0.93, 1.21)
    turn_in = bump(1.02, 1.36, 1.69)
    brace = bump(1.65, 2.05, 2.43)
    hips = -9 * load + 5 * rise + 5 * turn_in - 5 * bump(1.45, 1.64, 1.88)
    torso = 10 * load - 8 * rise + 17 * turn_in - 6 * bump(1.49, 1.70, 1.99)
    sway = (
        7 * bump(0, 0.29, 0.58)
        - 7 * bump(0.46, 0.71, 0.96)
        + 4 * bump(0.84, 1.18, 1.37)
        - 4 * bump(1.23, 1.45, 1.61)
        + 4 * bump(1.49, 1.66, 1.85)
    )
    height = (
        94
        - 4 * bump(0.01, 0.22, 0.39)
        - 9 * bump(0.28, 0.61, 0.95)
        - 3 * turn_in
        - 2 * bump(1.38, 1.62, 1.79)
        - 39 * sit
        - 1.5 * bump(2.27, 2.37, 2.45)
    )
    offset = -3 * load + 1 * rise - 4 * brace
    p = idle["pelvis"].translation.lerp(Vector((sway, offset, height)), smooth(0, 0.18, t))
    pelvis = turn(hips) @ lean(0.5 * sway) @ pitch(6 * load + 7 * brace - 6 * sit)
    pose(
        "pelvis",
        idle["pelvis"].to_quaternion().slerp(pelvis @ rest["pelvis"].to_quaternion(), release),
        p,
    )
    for i, mix in enumerate((0.15, 0.34, 0.57, 0.81, 1), 1):
        name = f"spine_{i:02d}"
        chest = (
            turn(hips + (torso - hips) * mix)
            @ lean(0.35 * sway)
            @ pitch((5 + 11 * load + 18 * brace - 9 * sit) * (0.43 + 0.57 * mix))
        )
        pose(name, idle[name].to_quaternion().slerp(chest @ rest[name].to_quaternion(), release))
    # The gaze finds the threshold and then leads the turn before the shoulders.
    look = 27 * bump(0.92, 1.23, 1.58) - 8 * bump(1.42, 1.64, 1.95)
    nod = 14 * bump(0.02, 0.31, 0.83) + 10 * bump(1.67, 2.07, 2.41) + 4 * bump(2.28, 2.37, 2.45)
    for name, mix in (("neck_01", 0.47), ("neck_02", 0.74), ("head", 1)):
        head = chest.slerp(turn(look) @ pitch(nod), mix)
        pose(name, idle[name].to_quaternion().slerp(head @ rest[name].to_quaternion(), release))
    for s, sign in (("r", -1), ("l", 1)):
        leg(s, sign)
        arms(s, sign)
    keys = ("pelvis", "head", "hand_r", "hand_l", "foot_r", "foot_l", "calf_r", "calf_l")
    expected.append({k: list(world[k].translation) for k in keys})
    if frame in (0, 12, 25, 36, 43, 57, 69, 85, 97, 108, 126, 147, 150):
        print("POSE", frame, {k: tuple(round(x, 1) for x in v) for k, v in expected[-1].items()})

assert max(errors)[0] < 0.01, max(errors)
scene.frame_set(0)
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
arm.animation_data.action.name = "A_Board"
bpy.ops.export_scene.fbx(
    filepath=str(work / "A_Board.fbx"),
    use_selection=True,
    object_types={"ARMATURE"},
    add_leaf_bones=False,
    bake_anim=True,
    bake_anim_simplify_factor=0,
    bake_anim_use_all_actions=False,
    bake_anim_use_nla_strips=False,
    apply_unit_scale=True,
)
(work / "expected.json").write_text(json.dumps(expected))
