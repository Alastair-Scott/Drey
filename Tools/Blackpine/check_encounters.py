"""Offline encounter checks for Blender 5.2 using the existing level's FBX inputs."""
import json
from math import atan2, ceil, cos, degrees, radians, sin
import runpy
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Saved/Blackpine'
plan = json.loads((ROOT / 'Docs/Blackpine/encounters.json').read_text())
scene = json.loads((OUT / 'scene.json').read_text())
turn = plan['turn']
clearance = runpy.run_path(str(Path(__file__).with_name('clearance.py')))
capsules = clearance['capsules']
report = {'branches': {}, 'floorSamples': 0, 'sightlines': 0, 'failures': []}
up = Vector((0, 0, 1))


def geometry():
    """Mirror the exported Blender Y axis back to UE. Include firs near the tested positions."""
    vertices, faces = [], []
    anchors = [p for group in plan['groups'].values() for p in group]
    anchors.extend(p for pair in plan['hollow']['pairs'] for p in pair)
    anchors.extend(plan['laterFleePair'])
    anchors.extend(w['near'] for w in plan['waves'] if 'near' in w)
    anchors.append(scene['markers']['Matriarch'])
    for branch in turn['branches'].values():
        anchors.extend(branch[key] for key in ['stage', 'gate', 'subject', 'yard'])
    for item in scene['meshes']:
        if not item['collision']:
            continue
        bpy.ops.wm.fbx_import(filepath=str(OUT / (item['name']+'.fbx')))
        obj = bpy.context.active_object
        mesh = obj.data
        points = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
        polygons = [tuple(p.vertices) for p in mesh.polygons]
        transforms = [(0, 0, 0, 1, 0)]
        if item['name'] == 'SM_BlackFir':
            transforms = [tree for tree in scene['trees'] if any(
                (tree[0]-x)**2+(tree[1]-y)**2 < 30**2 for x,y,_ in anchors)]
        for x,y,z,scale,yaw in transforms:
            start = len(vertices)
            a, b = scale*cos(radians(yaw)), scale*sin(radians(yaw))
            vertices.extend((x+a*u+b*v, y+b*u-a*v, z+scale*w) for u,v,w in points)
            faces.extend(tuple(start+i for i in f) for f in polygons)
    return BVHTree.FromPolygons(vertices, faces)


def floor(p, height=1.1):
    p = Vector(p)
    hit, normal, _, _ = world.ray_cast(p+height*up, -up, height+0.5)
    report['floorSamples'] += 1
    if hit is None or abs(hit.z-p.z) > .35 or abs(normal.z) < .71:
        report['failures'].append(f'Check floor at {p} hit {hit}')
        return p
    return hit


def along(path, point):
    """Distance to the nearest projection along the checked route."""
    travelled = 0
    candidates = []
    for a,b in zip(path,path[1:]):
        a,b = Vector(a),Vector(b)
        delta = b-a
        t = max(0,min(1,(Vector(point)-a).dot(delta)/delta.length_squared))
        candidates.append(((a+delta*t-Vector(point)).length, travelled+delta.length*t))
        travelled += delta.length
    error, distance = min(candidates)
    assert error < .1, (point,error)
    return distance


def check_branch(name, branch):
    path = scene['routes'][name]
    positions = {key: along(path, branch[key]) for key in ['stage', 'gate', 'yard']}
    assert positions['stage'] < positions['gate'] < positions['yard']
    for key in positions:
        floor(branch[key])
    # Three lanes with the current 260 cm spring arm and 60 cm right shoulder offset.
    yaw = radians(branch['yaw'])
    ahead = Vector((cos(yaw),sin(yaw),0))
    right = up.cross(ahead)
    target = floor(branch['subject'])
    if target.z-branch['subject'][2] > .02:
        report.setdefault('spawnAdjustmentCm',{})[name] = round(100*(target.z-branch['subject'][2]),2)
    check_capsule('Squirrel',target,name+' pre-turn')
    check_capsule('Nibbler',target,name+' mutant')
    subject = target+capsules['Squirrel'][1]*.01*up
    gate = Vector(branch['gate'])
    grade = (target.z-gate.z)/(subject-gate).dot(ahead)
    move = (ahead+grade*up).normalized()
    for lane in [-1.5, 0, 1.5]:
        for t in [turn['watchAt'], turn['changeAt'], turn['rattleAt'], turn['restoreAt'], turn['attackAt']]:
            foot = floor(gate+lane*right+move*5*t)
            lens = foot+1.76*up-2.6*ahead+.6*right
            ray = subject-lens
            horizontal = degrees(atan2(ray.dot(right),ray.dot(ahead)))
            vertical = degrees(atan2(ray.z,ray.dot(ahead)))
            hit = world.ray_cast(lens,ray.normalized(),ray.length)[0]
            if hit or abs(horizontal)>42.5 or abs(vertical)>27:
                report['failures'].append(f'{name} lane {lane} at {t}s sight blocked {hit} or outside view {horizontal}, {vertical}')
            report['sightlines'] += 1
    report['branches'][name] = {k: round(v,2) for k,v in positions.items()}


def check_arrivals():
    """Estimate the opening for identical 5 m/s walks, before combat or navigation delay."""
    arrivals = {key: branch['yard']/5 for key,branch in report['branches'].items()}
    grace = plan['mill']['regroupSeconds']
    report['arrivalGapSeconds'] = round(abs(arrivals['ridge']-arrivals['creek']), 2)
    assert report['arrivalGapSeconds'] <= grace
    mill, = [w for w in plan['waves'] if w['on']=='yardReady']
    report['walkthroughs'] = {}
    for label,players in {
        'solo': [('creek',0)],
        'together': [('ridge',0)]*4,
        'split': [('ridge',0),('creek',0)]*2,
        'straggler': [('creek',0),('ridge',35)]
    }.items():
        times = [arrivals[branch]+delay for branch,delay in players]
        ready = min(max(times),min(times)+grace)
        report['walkthroughs'][label] = {
            'occupiedTrails': len({name for name,_ in players}),
            'firstWaveAt': round(ready+mill['after'],2),
            'totalFirstWave': mill['nibblers'][len(players)-1]
        }


def check_capsule(kind, feet, name, ahead=None):
    # Sample the vertical centre line of the capsule at <= 2 cm intervals.
    # The nearest triangle distance at each station must exceed the radius.
    radius,half = (v*.01 for v in capsules[kind])
    lift = .02 if kind in ('Squirrel','Nibbler') else .04
    length = 2*(half-radius)
    steps = max(1,ceil(length/.02))
    gap = min(world.find_nearest(feet+up*(lift+radius+length*i/steps))[3]
              for i in range(steps+1))-radius
    if gap < 0 and ahead is not None:
        # At a seam the capsule rests on the higher edge while its centre
        # may be on the lower side. Record the nominal overlap and real rise.
        rise = max(floor(feet+ahead*d).z for d in (-.05,.05))-feet.z
        if 0 < rise <= min(.44,half*.65):
            report.setdefault('stepUps',{})[name] = dict(overlapCm=round(-100*gap,2),liftCm=round(100*rise,2))
            check_capsule(kind,feet+up*rise,name)
            return
    if gap < 0:
        report['failures'].append(f'{name} {kind} intersects by {-gap*100:.2f} cm at {feet}')
    checks = report.setdefault('capsuleClearanceCm',{})
    checks[name] = round(gap*100,2)


bpy.ops.wm.read_factory_settings(use_empty=True)
world = geometry()
for i,pair in enumerate(plan['hollow']['pairs']):
    for step in range(11):
        pos = floor(Vector(pair[0]).lerp(Vector(pair[1]),step/10))
        check_capsule('Squirrel',pos,f'forager {i} step {step}')
for name,branch in turn['branches'].items():
    check_branch(name, branch)
for group,points in plan['groups'].items():
    for i,p in enumerate(points):
        surface = floor(p,1.8)
        rise = surface.z-p[2]
        if rise > .02:
            report.setdefault('spawnAdjustmentCm',{})[f'{group} {i}'] = round(100*rise,2)
        check_capsule('Nibbler',surface,f'{group} {i}')
for name,kind,p in clearance['heavy_sites'](plan,scene):
    check_capsule(kind,floor(p,1.65),name)
for wave in plan['waves']:
    if 'near' in wave:
        floor(wave['near'])
    assert len(wave['nibblers']) == 4 and all(k in plan['groups'] for k in wave['groups'])
boss = Vector(scene['markers']['Matriarch'])
boss.z = 7
for step in range(25):
    p = boss+Vector((0,-step*.5,0))
    check_capsule('Matriarch',floor(p),f'south lane {step}',Vector((0,-1,0)))
    # Check the ground on both sides at the 1.75x rest-pose arm span.
    for x in (-2.74*1.75,2.74*1.75):
        floor(p+Vector((x,0,0)),3.8)
for gate,centre,axis in [('entry',(519,-162,36.07),(1,0,0)),('exit',(550,-151,36.07),(0,1,0))]:
    for i in range(-6,7):
        p = Vector(centre)+Vector(axis)*(.25*i)
        for kind in ('Bulwark','Gallnut'):
            check_capsule(kind,floor(p),f'{gate} {kind} {i}',Vector(axis))
assert len({w['id'] for w in plan['waves']}) == len(plan['waves'])
assert plan['waves'][0]['id'] == 'mill'
assert max(w['after'] for w in plan['waves'] if w['on']=='coreDocked') < plan['shuttle']['after']
check_arrivals()
(OUT/'encounter-check.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
assert not report['failures']




