"""Baked, constraint-free squirrel animation for Blender 5.2.

Coordinates are armature-local metres, -Y forward, Z up. ``animate_rig`` reads the
rest skeleton and creates quaternion/translation/scale keys on the real bones.
It creates no controllers and never changes geometry, materials or rest bones.
"""
from __future__ import annotations

import json
import math
import numpy as np
from dataclasses import dataclass
from typing import Literal, TypedDict

import bpy
from mathutils import Matrix, Quaternion, Vector

FPS = 24
TAU = math.tau
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
_GEOMETRY_PROXIES: dict[int, dict[str, np.ndarray]] = {}


class ClipResult(TypedDict):
    name: str
    action: bpy.types.Action
    start_frame: int
    end_frame: int
    fps: int
    loop: bool


@dataclass(frozen=True)
class Limb:
    upper: str
    lower: str
    paw: str
    front: bool
    left: bool
    hip: Vector
    knee: Vector
    ankle: Vector
    toe: Vector
    upper_length: float
    lower_length: float
    paw_length: float
    paw_rotation: Quaternion

    @property
    def length(self) -> float:
        return self.upper_length + self.lower_length


def _smooth(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


def _window(t: float, begin: float, peak: float, end: float) -> float:
    if t <= begin or t >= end:
        return 0.0
    if t < peak:
        return _smooth((t - begin) / (peak - begin))
    return 1.0 - _smooth((t - peak) / (end - peak))


def _hermite(a: float, b: float, slope_a: float, slope_b: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return (2*t3 - 3*t2 + 1)*a + (t3 - 2*t2 + t)*slope_a + (-2*t3 + 3*t2)*b + (t3 - t2)*slope_b


def _reset(rig: bpy.types.Object) -> None:
    for bone in rig.pose.bones:
        bone.location = (0, 0, 0)
        bone.rotation_mode = 'QUATERNION'
        bone.rotation_quaternion = (1, 0, 0, 0)
        bone.scale = (1, 1, 1)


def _rotate(rig: bpy.types.Object, name: str, axis: Vector, radians: float) -> None:
    """Express an armature-axis rotation in the bone's authored rest basis."""
    bone = rig.pose.bones.get(name)
    if bone is None:
        return
    local_axis = bone.bone.matrix_local.to_quaternion().inverted() @ axis
    bone.rotation_quaternion = bone.rotation_quaternion @ Quaternion(local_axis, radians)


def _translate(rig: bpy.types.Object, name: str, displacement: Vector) -> None:
    bone = rig.pose.bones.get(name)
    if bone is not None:
        bone.location += bone.bone.matrix_local.to_quaternion().inverted() @ displacement


def _scale(rig: bpy.types.Object, name: str, values: tuple[float, float, float]) -> None:
    bone = rig.pose.bones.get(name)
    if bone is not None:
        bone.scale = values


def _head_stabilize(rig: bpy.types.Object, pitch: float, yaw: float, roll: float = 0.0) -> None:
    """Keep gaze largely independent of the bobbing parent spine."""
    head = rig.pose.bones.get('head')
    if head is None:
        return
    bpy.context.view_layer.update()
    matrix = head.matrix.copy()
    rotation = Quaternion(Z, yaw) @ Quaternion(Y, roll) @ Quaternion(X, pitch) @ head.bone.matrix_local.to_quaternion()
    head.matrix = Matrix.LocRotScale(matrix.translation, rotation, Vector((1, 1, 1)))


def _parent_delta(rig: bpy.types.Object, limb: Limb) -> Matrix:
    upper = rig.pose.bones[limb.upper]
    if upper.parent is None:
        return Matrix.Identity(4)
    return upper.parent.matrix @ upper.parent.bone.matrix_local.inverted()


def _orient(bone: bpy.types.PoseBone, position: Vector, target: Vector, reference_rotation: Quaternion) -> None:
    original_direction = reference_rotation @ Y
    direction = (target - position).normalized()
    rotation = original_direction.rotation_difference(direction) @ reference_rotation
    bone.matrix = Matrix.LocRotScale(position, rotation, Vector((1, 1, 1)))



def _read_geometry_proxies(rig: bpy.types.Object) -> None:
    """Read solid weighted skin extrema, including nails past a paw's bone end.

    Alpha cards and hidden modelling source objects do not define collision.
    This is an optional quality refinement: bare skeletons still animate.
    """
    clouds: dict[str, list[Vector]] = {}
    to_rig = rig.matrix_world.inverted()
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or obj.name.startswith(('SOURCE_', 'GROOM_')):
            continue
        if not any(m.type == 'ARMATURE' and m.object == rig for m in obj.modifiers):
            continue
        solid = set()
        for polygon in obj.data.polygons:
            material = obj.data.materials[polygon.material_index] if polygon.material_index < len(obj.data.materials) else None
            label = material.name.lower() if material else ''
            if not any(word in label for word in ('furcard', 'fur_card', 'groom', 'strand', 'hair')):
                solid.update(polygon.vertices)
        transform = to_rig @ obj.matrix_world
        for index in solid:
            vertex = obj.data.vertices[index]
            if not vertex.groups:
                continue
            group = max(vertex.groups, key=lambda g:g.weight)
            if group.weight < .72:
                continue
            name = obj.vertex_groups[group.group].name
            if name not in rig.data.bones:
                continue
            local = rig.data.bones[name].matrix_local.inverted() @ (transform @ vertex.co)
            clouds.setdefault(name, []).append(local)
    directions = []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                if i or j or k:
                    directions.append((i, j, k))
    for step in range(24):
        a = TAU*step/24
        c, q = math.cos(a), math.sin(a)
        directions.extend(((c,q,0), (c,0,q), (0,c,q)))
    axes = np.asarray(directions, dtype=np.float64)
    proxies = {}
    for name, vertices in clouds.items():
        points = np.asarray([tuple(v) for v in vertices], dtype=np.float64)
        extrema = np.unique(np.argmax(points @ axes.T, axis=0))
        proxies[name] = points if '_paw.' in name else points[extrema]
    _GEOMETRY_PROXIES[rig.as_pointer()] = proxies


def _contact_toe(rig: bpy.types.Object, limb: Limb, toe: Vector, pitch: float, *, paw_roll: float = 0.0, planted: bool = False) -> Vector:
    points = _GEOMETRY_PROXIES.get(rig.as_pointer(), {}).get(limb.paw)
    if points is None or len(points) == 0:
        return toe
    rotation = Quaternion(Y, paw_roll) @ Quaternion(X, pitch) @ limb.paw_rotation
    offset = points-np.asarray((0, limb.paw_length, 0))
    up_row = np.asarray(rotation.to_matrix(), dtype=np.float64)[2]
    lowest = float(np.min(offset @ up_row))+toe.z
    shift = .001-lowest
    result = toe.copy()
    result.z += shift if planted else max(0.0, shift)
    return result


def _ground_corpse(rig: bpy.types.Object) -> None:
    proxies = _GEOMETRY_PROXIES.get(rig.as_pointer(), {})
    lowest = float('inf')
    for name, points in proxies.items():
        if name not in rig.pose.bones:
            continue
        matrix = np.asarray(rig.pose.bones[name].matrix, dtype=np.float64)
        lowest = min(lowest, float(np.min(points @ matrix[2,:3]+matrix[2,3])))
    if lowest < .001:
        _translate(rig, 'root', Vector((0, 0, .001-lowest)))
        bpy.context.view_layer.update()


def _solve_limb(rig: bpy.types.Object, limb: Limb, toe: Vector, pitch: float, *, paw_roll: float = 0.0, knee_up: float = 0.0) -> tuple[float, float]:
    """Two-bone analytic IK, preserving the rest-pose knee side and bone roll.

    Toe positions are absolute armature-space goals. The foot rotates about its
    toe during toe-off so the support point does not slide vertically.
    """
    upper, lower, paw = (rig.pose.bones[n] for n in (limb.upper, limb.lower, limb.paw))
    toe = _contact_toe(rig, limb, toe, pitch, paw_roll=paw_roll)
    delta = _parent_delta(rig, limb)
    hip, reference_knee, reference_ankle = (delta @ p for p in (limb.hip, limb.knee, limb.ankle))
    paw_rotation = Quaternion(Y, paw_roll) @ Quaternion(X, pitch) @ limb.paw_rotation
    ankle_goal = toe - paw_rotation @ Vector((0, limb.paw_length, 0))
    ray = ankle_goal - hip
    original_distance = ray.length
    minimum = abs(limb.upper_length - limb.lower_length) + 1e-7
    maximum = (limb.upper_length + limb.lower_length) * .9995
    distance = min(maximum, max(minimum, original_distance))
    direction = ray.normalized() if original_distance > 1e-8 else Vector((0, 0, -1))
    ankle = hip + direction * distance
    # Transport the rest knee PLANE, not the raw knee-to-hip vector.
    # Projecting the latter onto each new aim can reverse its sign when the foot
    # passes under the hip, producing a visible 130-degree elbow snap.
    plane_normal = (reference_knee-hip).cross(reference_ankle-hip)
    if plane_normal.length < 1e-7:
        pole = delta.to_quaternion() @ Vector((0, 1 if limb.front else -1, .05))
        plane_normal = pole.cross(reference_ankle-hip)
    plane_normal.normalize()
    bend = direction.cross(plane_normal)
    if bend.length < 1e-7:
        bend = reference_knee-hip
        bend -= direction*bend.dot(direction)
    if bend.length < 1e-7:
        bend = direction.cross(X)
    bend.normalize()
    if knee_up:
        upwards = Z-direction*Z.dot(direction)
        if upwards.length > 1e-6:
            upwards.normalize()
            mixed = bend*(1-knee_up)+upwards*knee_up
            if mixed.length > 1e-6:
                bend = mixed.normalized()
    along = (limb.upper_length**2 + distance**2 - limb.lower_length**2) / (2*distance)
    across = math.sqrt(max(0.0, limb.upper_length**2 - along**2))
    # A fleshy hock has thickness even though IK bones are infinitesimal.
    # Raise the pole along its bend circle only when a low, nearly horizontal
    # lower leg would put that volume through the ground.
    skin = _GEOMETRY_PROXIES.get(rig.as_pointer(), {}).get(limb.lower)
    if skin is not None and across > 1e-6 and knee_up < .5:
        radius = float(np.max(np.linalg.norm(skin[:, (0, 2)], axis=1)))
        knee_floor = max(ankle.z+limb.length*.075, radius*1.28+.005)
        base_height = hip.z+direction.z*along
        if base_height+bend.z*across < knee_floor:
            up = Z-direction*Z.dot(direction)
            if up.length > 1e-6:
                up.normalize()
                angle = math.atan2(direction.dot(bend.cross(up)), bend.dot(up))
                low, high = 0.0, 1.0
                for _ in range(12):
                    ratio = (low+high)*.5
                    candidate = Quaternion(direction, angle*ratio) @ bend
                    if base_height+candidate.z*across < knee_floor:
                        low = ratio
                    else:
                        high = ratio
                bend = Quaternion(direction, angle*high) @ bend
    knee = hip + direction * along + bend * across
    reference = delta.to_quaternion()
    _orient(upper, hip, knee, reference @ upper.bone.matrix_local.to_quaternion())
    bpy.context.view_layer.update()
    _orient(lower, knee, ankle, reference @ lower.bone.matrix_local.to_quaternion())
    bpy.context.view_layer.update()
    paw.matrix = Matrix.LocRotScale(ankle, paw_rotation, Vector((1, 1, 1)))
    bpy.context.view_layer.update()
    # Parent breathing/stretch can introduce a tiny shear that L/R/S channels
    # cannot represent exactly. Bake a small local ankle correction so planted
    # toes remain exact, rather than retaining millimetres of ground drift.
    if abs(original_distance-distance) < 1e-6:
        desired_toe = toe
    else:
        desired_toe = ankle + paw_rotation @ Vector((0, limb.paw_length, 0))
    actual_toe = paw.matrix @ Vector((0, limb.paw_length, 0))
    if (actual_toe-desired_toe).length > 1e-8:
        parent_delta = paw.parent.matrix @ paw.parent.bone.matrix_local.inverted() if paw.parent else Matrix.Identity(4)
        basis = (parent_delta @ paw.bone.matrix_local).to_3x3()
        paw.location += basis.inverted_safe() @ (desired_toe-actual_toe)
        bpy.context.view_layer.update()
    actual_toe = paw.matrix @ Vector((0, limb.paw_length, 0))
    return abs(original_distance - distance), (actual_toe - toe).length


def _read_limbs(rig: bpy.types.Object) -> list[Limb]:
    limbs = []
    for front in (True, False):
        for left in (True, False):
            prefix = 'front' if front else 'hind'
            side = 'L' if left else 'R'
            names = [f'{prefix}_{part}.{side}' for part in ('upper', 'lower', 'paw')]
            if not all(n in rig.data.bones for n in names):
                raise ValueError(f'Missing required limb chain: {names}')
            upper, lower, paw = [rig.data.bones[n] for n in names]
            # Joint positions, rather than guessed scale constants, define IK.
            hip, knee, ankle, toe = (v.copy() for v in (upper.head_local, lower.head_local, paw.head_local, paw.tail_local))
            if min((knee-hip).length, (ankle-knee).length, (toe-ankle).length) < 1e-5:
                raise ValueError(f'Degenerate rest limb: {names}')
            if (upper.tail_local-knee).length > .05*(knee-hip).length or (lower.tail_local-ankle).length > .05*(ankle-knee).length:
                raise ValueError(f'Non-contiguous rest limb joints: {names}')
            limbs.append(Limb(*names, front, left, hip, knee, ankle, toe, (knee-hip).length, (ankle-knee).length, paw.length, paw.matrix_local.to_quaternion()))
    return limbs


def _tail(rig: bpy.types.Object, phase: float, amount: float, root_pitch: float = 0.0, stiffen: float = 0.0) -> None:
    names = [b.name for b in rig.pose.bones if b.name.startswith('tail_')]
    names.sort()
    count = max(1, len(names))
    for i, name in enumerate(names):
        lag = i * .40
        tip = (i+1)/count
        pitch = amount*(.45+.55*tip)*math.sin(phase-lag) - root_pitch*.12*(1-tip)
        _rotate(rig, name, X, pitch*(1-.65*stiffen))
        _rotate(rig, name, Y, amount*.38*tip*math.sin(phase*.5-lag*.7)*(1-stiffen))
        _rotate(rig, name, Z, amount*.32*tip*math.sin(phase-lag+.6))


def _ear(rig: bpy.types.Object, side: str, pitch: float, splay: float = 0.0) -> None:
    _rotate(rig, f'ear.{side}', X, pitch)
    _rotate(rig, f'ear.{side}', Y, splay if side == 'L' else -splay)


def _gait_goal(limb: Limb, phase: float, stride: float, clearance: float, duty: float) -> tuple[Vector, float, bool]:
    phase %= 1.0
    toe = limb.toe.copy()
    # Centre the moving ankle below its hip, rather than carrying a crouched
    # rest pose's forward foot offset through an already long swing arc.
    toe.y = limb.hip.y + (limb.toe.y-limb.ankle.y)
    if phase < duty:
        u = phase/duty
        toe.y += stride*(u-.5)
        pitch = -.10*(1-_smooth(u/.15)) + .32*_smooth((u-.72)/.28)
        return toe, pitch, True
    u = (phase-duty)/(1-duty)
    slope = stride*(1-duty)/duty
    toe.y += _hermite(stride*.5, -stride*.5, slope, slope, u)
    toe.z += clearance*math.sin(math.pi*u)**2
    if u < .25:
        pitch = .32 + (-.30-.32)*_smooth(u/.25)
    elif u < .75:
        pitch = -.30 + .06*_smooth((u-.25)/.5)
    else:
        pitch = -.24 + .14*_smooth((u-.75)/.25)
    return toe, pitch, False


def _support_adjustment(rig: bpy.types.Object, goals: list[tuple[Limb, Vector, float, bool]], limit: float) -> float:
    """Compress the body if a planted foot would otherwise be unreachable."""
    down = 0.0
    for limb, toe, pitch, stance in goals:
        hip = _parent_delta(rig, limb) @ limb.hip
        ankle = toe - (Quaternion(X, pitch) @ limb.paw_rotation) @ Vector((0, limb.paw_length, 0))
        horizontal_squared = (hip.x-ankle.x)**2 + (hip.y-ankle.y)**2
        reach = limb.length*.994
        available_height = math.sqrt(max(0, reach*reach-horizontal_squared))
        down = max(down, hip.z-ankle.z-available_height)
    down = min(limit, max(0.0, down))
    if down:
        _translate(rig, 'root', Vector((0, 0, -down)))
        bpy.context.view_layer.update()
    return down


def _clip_pose(rig: bpy.types.Object, state: str, clip: str, t: float, limbs: list[Limb], body: float, leg: float) -> list[tuple[Limb, Vector, float, bool]]:
    mutant = state == 'mutant'
    goals = [(limb, limb.toe.copy(), 0.0, True) for limb in limbs]
    head_pitch, head_yaw, head_roll = (.035 if mutant else 0.0), 0.0, 0.0
    root_pitch = 0.0
    if clip == 'Idle':
        breath = math.sin(TAU*t*4)
        _scale(rig, 'chest', (1+.012*breath,)*3)
        _rotate(rig, 'neck', X, .008*math.sin(TAU*t*2))
        head_pitch += .009*math.sin(TAU*t*2+.4)
        head_yaw = .025*math.sin(TAU*t)
        flick_l = _window(t, .22, .245, .30)
        flick_r = _window(t, .62, .64, .70)
        _ear(rig, 'L', -.18*flick_l, .05*flick_l)
        _ear(rig, 'R', -.16*flick_r, .035*flick_r)
        _tail(rig, TAU*t*2, .012 if mutant else .009)
        if mutant:
            for side, sign in [('L', 1), ('R', -1)]:
                _rotate(rig, 'aux_upper.'+side, Y, sign*.014*breath)
    elif clip in ('Scamper', 'Bound'):
        cycles = 2
        phase = (t*cycles) % 1
        a = TAU*phase
        duty = .37 if not mutant else .42
        stride = min(body*1.10, leg*(.65 if not mutant else .62))
        root_pitch = (.095 if not mutant else .065)*math.cos(a-.10)
        bob = leg*(-.075 + .100*(.5-.5*math.cos(2*a-1.2)))
        _translate(rig, 'root', Vector((0, 0, bob)))
        _rotate(rig, 'root', X, root_pitch)
        _rotate(rig, 'pelvis', Y, .014*math.sin(a+.5))
        _rotate(rig, 'spine', X, -.075*math.sin(a-.4))
        _scale(rig, 'spine', (1+.025*math.sin(a-.4),)*3)
        _rotate(rig, 'chest', X, .045*math.sin(a-.4))
        _rotate(rig, 'neck', X, -.035*math.sin(a))
        head_pitch = .025 if mutant else -.010
        head_yaw = .009*math.sin(a)
        _tail(rig, TAU*t*cycles*2, .038 if not mutant else .030, root_pitch)
        goals = []
        for limb in limbs:
            # A bound couples the hinds, rather than a dog-like diagonal trot.
            offset = (0 if limb.front else .50) + (0 if limb.left else (.035 if limb.front else .015))
            local_phase = (phase-offset) % 1
            toe, pitch, stance = _gait_goal(limb, local_phase, stride*(1 if limb.front else 1.03), leg*(.30 if not mutant else .22), duty if limb.front else duty-.04)
            toe.x += (1 if limb.left else -1)*leg*.012*math.sin(a)
            goals.append((limb, toe, pitch, stance))
        for side, shift in [('L', 0), ('R', .14)]:
            _rotate(rig, 'aux_upper.'+side, X, .10*math.sin(a+shift))
            _rotate(rig, 'aux_lower.'+side, X, -.08*math.sin(a+shift))
    elif clip == 'Sniff':
        lower = _window(t, .04, .26, .90)
        pulse = math.sin(TAU*t*15)*_window(t, .18, .35, .72)
        _translate(rig, 'root', Vector((0, 0, -leg*.11*lower)))
        _rotate(rig, 'neck', X, .19*lower)
        head_pitch = .28*lower + .017*pulse
        head_yaw = .11*math.sin(TAU*t*1.5)*lower
        _ear(rig, 'L', -.10*_window(t, .55, .58, .65))
        _tail(rig, TAU*t*2, .009)
    elif clip == 'Startle':
        recoil = _window(t, .02, .17, .85)
        crouch = _window(t, .00, .10, .30)
        _translate(rig, 'root', Vector((0, body*.055*recoil, leg*(.10*recoil-.16*crouch))))
        _rotate(rig, 'root', X, -.12*recoil)
        _rotate(rig, 'chest', X, -.13*recoil)
        head_pitch = -.10*recoil
        head_yaw = -.20*recoil
        head_roll = .045*recoil
        _ear(rig, 'L', -.38*recoil, .12*recoil)
        _ear(rig, 'R', -.30*recoil, .10*recoil)
        _tail(rig, TAU*t*2, .018, stiffen=recoil)
        for i, (limb, toe, pitch, stance) in enumerate(goals):
            if limb.front:
                toe = toe+Vector((0, body*.02*recoil, leg*.30*recoil))
                goals[i] = (limb, toe, -.12*recoil, recoil<.02)
    elif clip == 'Threaten':
        rise = _window(t, .04, .27, .93)
        growl = .5+.5*math.sin(TAU*t*4)
        _translate(rig, 'root', Vector((0, 0, leg*.025*rise)))
        _rotate(rig, 'chest', X, -.11*rise)
        head_pitch = -.055*rise
        head_yaw = .055*math.sin(TAU*t)*rise
        _rotate(rig, 'jaw', X, .14*rise+.045*growl*rise)
        for side, sign in [('L', 1), ('R', -1)]:
            _rotate(rig, 'aux_upper.'+side, Y, sign*.38*rise)
            _rotate(rig, 'aux_upper.'+side, X, -.32*rise)
            _rotate(rig, 'aux_lower.'+side, X, .19*rise)
            _ear(rig, side, -.22*rise, .10*rise)
        _tail(rig, TAU*t*2, .026, stiffen=rise*.5)
    elif clip == 'Attack':
        anticipation = _window(t, .00, .29, .43)
        strike = _window(t, .29, .43, .70)
        recover = _window(t, .42, .60, .96)
        _translate(rig, 'root', Vector((0, -body*.095*strike+body*.025*anticipation, -leg*(.09*anticipation+.045*strike))))
        _rotate(rig, 'root', X, -.055*anticipation+.085*strike)
        _rotate(rig, 'spine', X, -.11*anticipation+.16*strike)
        _rotate(rig, 'chest', Z, .075*anticipation-.10*strike+.025*recover)
        head_pitch = -.08*anticipation+.07*strike
        head_yaw = .035*anticipation-.06*strike
        _rotate(rig, 'jaw', X, .38*_window(t, .10, .35, .58))
        for side, sign, delay in [('L', 1, 0), ('R', -1, .035)]:
            prepare = _window(t-delay, .00, .29, .43)
            hit = _window(t-delay, .29, .43, .70)
            _rotate(rig, 'aux_upper.'+side, X, -.75*prepare-.04*hit)
            _rotate(rig, 'aux_upper.'+side, Y, sign*(.16*prepare-.24*hit))
            _rotate(rig, 'aux_lower.'+side, X, -.25*prepare+.08*hit)
            _rotate(rig, 'aux_blade.'+side, X, .22*prepare-.12*hit)
            _ear(rig, side, -.25*anticipation)
        for i, (limb, toe, pitch, stance) in enumerate(goals):
            if limb.front:
                lift = _window(t, .07 if limb.left else .10, .27, .45)
                toe += Vector((0, -body*.04*strike, leg*.23*lift))
                goals[i] = (limb, toe, -.20*lift, lift<.015)
        _tail(rig, TAU*t*2, .028, root_pitch=-.055*anticipation+.085*strike)
    elif clip == 'Death':
        drop = _smooth((t-.05)/.45)
        settle = _window(t, .38, .55, .85)
        roll = 1.38*drop+.035*settle
        pelvis = rig.data.bones.get('pelvis')
        pivot = pelvis.head_local.copy() if pelvis else Vector((0, 0, leg*.8))
        pivot.x = 0
        pivot_shift = pivot - Quaternion(Y, roll) @ pivot
        pivot_shift += Vector((leg*.18*drop, body*.035*drop, -leg*.26*drop))
        _translate(rig, 'root', pivot_shift)
        _rotate(rig, 'root', Y, roll)
        _rotate(rig, 'spine', X, .22*drop)
        _rotate(rig, 'chest', Z, -.13*drop)
        _rotate(rig, 'jaw', X, .19*drop)
        head_pitch = .10*drop
        head_roll = roll*.91
        # Once falling, limbs fold freely instead of pinning all four paws.
        for limb in limbs:
            _rotate(rig, limb.upper, X, (.30 if limb.front else -.28)*drop)
            _rotate(rig, limb.lower, X, .55*drop)
            _rotate(rig, limb.paw, X, -.15*drop)
        for side, sign in [('L', 1), ('R', -1)]:
            _rotate(rig, 'aux_upper.'+side, Y, -sign*.55*drop)
            _rotate(rig, 'aux_upper.'+side, X, -.35*drop)
            _rotate(rig, 'aux_lower.'+side, X, -.70*drop)
            _rotate(rig, 'aux_blade.'+side, X, -.35*drop)
            _ear(rig, side, -.20*drop)
        _tail(rig, TAU*t*2, .020*(1-drop), stiffen=drop)
        goals = []
    bpy.context.view_layer.update()
    if goals:
        goals = [(limb, _contact_toe(rig, limb, toe, pitch, planted=stance), pitch, stance) for limb, toe, pitch, stance in goals]
        _support_adjustment(rig, goals, leg*.40)
    _head_stabilize(rig, head_pitch, head_yaw, head_roll)
    return goals



def _settle_death_limbs(rig: bpy.types.Object, limbs: list[Limb], t: float, leg: float) -> None:
    """Fold corpse legs with the torso while keeping joints above the floor."""
    drop = _smooth((t-.05)/.45)
    if drop < 1e-6:
        return
    roll = 1.38*drop+.035*_window(t, .38, .55, .85)
    for limb in limbs:
        paw = rig.pose.bones[limb.paw]
        toe = paw.matrix @ Vector((0, limb.paw_length, 0))
        hip = _parent_delta(rig, limb) @ limb.hip
        toe = toe.lerp(hip, .35*drop)
        floor = leg*.065
        toe.z += max(0.0, floor-toe.z)*drop
        _solve_limb(rig, limb, toe, -.15*drop, paw_roll=roll*.91, knee_up=drop)


def _aux_ground_clearance(rig: bpy.types.Object, leg: float) -> None:
    """Baked auxiliary-chain clearance, including lowered long scythe tips.

    The upper joint rotates the already-authored chain as a whole. This avoids
    translating a blade away from its wrist and preserves each strike's timing.
    """
    clearance = leg*.035
    for side in ('L', 'R'):
        names = [f'aux_{part}.{side}' for part in ('upper', 'lower', 'blade')]
        if not all(name in rig.pose.bones for name in names):
            continue
        upper = rig.pose.bones[names[0]]
        for _ in range(3):
            bpy.context.view_layer.update()
            points = []
            for name in names:
                b = rig.pose.bones[name]
                points.extend((b.matrix.translation.copy(), b.matrix @ Vector((0, b.bone.length, 0))))
                for local in _GEOMETRY_PROXIES.get(rig.as_pointer(), {}).get(name, []):
                    points.append(b.matrix @ Vector(local))
            point = min(points, key=lambda p:p.z)
            if point.z >= clearance-1e-6:
                break
            pivot = upper.matrix.translation.copy()
            vector = point-pivot
            radius = vector.length
            if radius < 1e-6 or pivot.z < clearance:
                break
            height = min(radius*.999, clearance-pivot.z)
            planar = Vector((vector.x, vector.y, 0))
            if planar.length < 1e-6:
                planar = Vector((0, -1, 0))
            planar.normalize()
            desired = planar*math.sqrt(max(0.0, radius*radius-height*height))+Z*height
            turn = vector.rotation_difference(desired)
            current = upper.matrix.copy()
            upper.matrix = Matrix.LocRotScale(pivot, turn @ current.to_quaternion(), current.to_scale())
        bpy.context.view_layer.update()


def _fcurves(action: bpy.types.Action):
    """Use Blender 5's slots/layers; support older actions without assuming it."""
    seen = set()
    for layer in action.layers:
        for strip in layer.strips:
            for bag in getattr(strip, 'channelbags', ()):
                for curve in bag.fcurves:
                    if curve.as_pointer() not in seen:
                        seen.add(curve.as_pointer())
                        yield curve


def _animate_rig_impl(rig: bpy.types.Object, state: Literal['base', 'mutant']) -> list[ClipResult]:
    """Create baked 24 fps clips on an applied-scale squirrel armature.

    Required bones: root plus the four ``front/hind_upper/lower/paw.L/R`` chains.
    Other named body, ear, auxiliary and tail bones are optional. Parent chains
    and bone roll are read from the rig. The function returns new Action objects
    and clip metadata; it does not save a file or export assets. Existing actions
    are retained. The first generated Idle is made active on frame one.
    """
    if state not in ('base', 'mutant'):
        raise ValueError("state must be 'base' or 'mutant'")
    if rig.type != 'ARMATURE' or 'root' not in rig.pose.bones:
        raise ValueError('Expected an armature object with a root bone')
    if max(abs(value-1) for value in rig.scale) > 1e-4:
        raise ValueError('Apply rig object scale before animation authoring')
    if rig.constraints or any(b.constraints for b in rig.pose.bones):
        raise ValueError('Expected a deform rig without existing constraints')
    rig.animation_data_create()
    rig.animation_data.action = None
    _reset(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.context.view_layer.update()
    limbs = _read_limbs(rig)
    _read_geometry_proxies(rig)
    leg = sum(limb.length for limb in limbs)/len(limbs)
    head = rig.data.bones.get('head')
    pelvis = rig.data.bones.get('pelvis')
    body = abs(head.head_local.y-pelvis.head_local.y) if head and pelvis else leg*1.5
    body = max(body, leg)
    specs = [('Idle', 97, True), ('Scamper', 25, True), ('Sniff', 73, False), ('Startle', 37, False)] if state == 'base' else [('Idle', 97, True), ('Bound', 33, True), ('Threaten', 61, False), ('Attack', 37, False), ('Death', 49, False)]
    scene = bpy.context.scene
    scene.render.fps = FPS
    results: list[ClipResult] = []
    diagnostics = []
    rig_label = rig.name.removeprefix('RIG_').removeprefix('rig_')
    for name, end, loop in specs:
        action = bpy.data.actions.new(f'A_{rig_label}_{name}')
        action.use_fake_user = True
        rig.animation_data.action = action
        first_pose = None
        previous_quats = {}
        max_contact_error, max_reach_error = 0.0, 0.0
        for frame in range(1, end+1):
            rig.animation_data.action = None
            _reset(rig)
            # The old action must not be evaluated after resetting this pose.
            # We author a complete snapshot, then insert keys on every bone.
            t = (frame-1)/(end-1)
            goals = _clip_pose(rig, state, name, t, limbs, body, leg)
            for limb, toe, pitch, stance in goals:
                reach_error, contact_error = _solve_limb(rig, limb, toe, pitch)
                max_reach_error = max(max_reach_error, reach_error)
                if stance:
                    max_contact_error = max(max_contact_error, contact_error)
            if name == 'Death':
                _settle_death_limbs(rig, limbs, t, leg)
            if state == 'mutant':
                _aux_ground_clearance(rig, leg)
            if name == 'Death':
                _ground_corpse(rig)
            if loop and frame == end and first_pose is not None:
                for bone in rig.pose.bones:
                    loc, quat, scale = first_pose[bone.name]
                    bone.location, bone.rotation_quaternion, bone.scale = loc.copy(), quat.copy(), scale.copy()
            if first_pose is None:
                first_pose = {bone.name:(bone.location.copy(),bone.rotation_quaternion.copy(),bone.scale.copy()) for bone in rig.pose.bones}
            rig.animation_data.action = action
            for bone in rig.pose.bones:
                quaternion = bone.rotation_quaternion.copy()
                if bone.name in previous_quats and quaternion.dot(previous_quats[bone.name]) < 0:
                    quaternion.negate()
                    bone.rotation_quaternion = quaternion
                previous_quats[bone.name] = quaternion
                bone.keyframe_insert('location', frame=frame, group=bone.name)
                bone.keyframe_insert('rotation_quaternion', frame=frame, group=bone.name)
                bone.keyframe_insert('scale', frame=frame, group=bone.name)
        for curve in _fcurves(action):
            for point in curve.keyframe_points:
                point.interpolation = 'LINEAR'
        action['state'] = state
        action['clip'] = name
        action['fps'] = FPS
        action['loop'] = loop
        action['root_motion'] = False
        action['max_stance_contact_error_metres'] = max_contact_error
        action['max_ik_reach_error_metres'] = max_reach_error
        action['authoring'] = 'Baked analytic two-bone IK; no live constraints'
        diagnostics.append(dict(name=name, max_stance_contact_error_metres=max_contact_error, max_ik_reach_error_metres=max_reach_error))
        results.append(dict(name=name,action=action,start_frame=1,end_frame=end,fps=FPS,loop=loop))
    rig['animation_diagnostics_json'] = json.dumps(diagnostics)
    rig.animation_data.action = results[0]['action']
    scene.frame_start, scene.frame_end = 1, results[0]['end_frame']
    scene.frame_set(1)
    return results


def animate_rig(rig: bpy.types.Object, state: Literal['base', 'mutant']) -> list[ClipResult]:
    """Bake clips while temporarily suspending expensive skin/groom evaluation.

    Geometry visibility is restored even if authoring fails. The returned
    actions are fully baked and need neither this helper nor live constraints.
    """
    visibility = []
    try:
        for obj in bpy.context.scene.objects:
            if obj.type in {'MESH', 'CURVE', 'CURVES', 'SURFACE', 'META', 'FONT', 'VOLUME', 'POINTCLOUD'}:
                visibility.append((obj, obj.hide_viewport))
                obj.hide_viewport = True
        bpy.context.view_layer.update()
        return _animate_rig_impl(rig, state)
    finally:
        for obj, hidden in visibility:
            obj.hide_viewport = hidden
        bpy.context.view_layer.update()
