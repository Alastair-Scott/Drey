"""Bake the Queen's five in-place clips on the installed 31-joint donor. Run from repository root in Blender."""
import bpy, sys, struct, json
from pathlib import Path
from math import sin, cos, pi, tau, exp
from hashlib import sha256
from mathutils import Vector, Quaternion
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motion import rot, bend, bell, curve, ramp
from motion_io import root, pack, write_glb

source = root / 'HeavyRuntime'
stage = Path('Saved/Brood/Queen').resolve()
stage.mkdir(parents=True, exist_ok=True)
clips = dict(Sentinel=320, Biped=120, Swipe=190, Brood=310, Charge=300)
bpy.ops.wm.open_mainfile(filepath=str(source/'matriarch.blend'))
bones = bpy.data.objects['Rig_matriarch'].data.bones
axes = {b.name:b.matrix_local.to_quaternion() for b in bones}
rest = {b.name:b.head_local.copy() for b in bones}


def step(phase, period, stance, rise):
    # Constant backwards speed under load. Continue through toe-off and ease into the next contact.
    u = phase % 1
    if u < stance:
        return period * (u - .5*stance), 0
    v = (u - stance) / (1 - stance)
    return period * (u - .5*stance - ramp(v,0,1)), rise * sin(pi*v)**2


def pose(clip, tick):
    t = tick / 100
    walk = clip == 'Biped'
    idle = clip == 'Sentinel'
    wind = scrape = strike = follow = inhale = roar = pulse = dip = stamp = run = 0
    phase = 0
    if walk:
        phase = t/1.2
    if clip == 'Swipe':
        scrape = bell(t,.38,.38)
        wind = curve(t,(0,0),(.75,1),(.85,.96),(1.08,0))
        strike = curve(t,(.77,0),(1.05,1),(1.36,0))
        follow = curve(t,(1.01,0),(1.25,1),(1.9,0))
    if clip == 'Brood':
        inhale = curve(t,(0,0),(1.32,1),(1.63,0))
        roar = curve(t,(1.25,0),(1.60,1),(2.34,1),(3.10,0))
        pulse = sum(bell(t, 1.60+i*.18, .09) for i in range(5))
    if clip == 'Charge':
        dip = curve(t,(0,0),(.58,.78),(1.36,1),(1.55,.88))
        stamp = sum(bell(t,a,.105) for a in (.49,.94,1.35))
        run = ramp(t,1.34,1.52)
        phase = (t-1.50)/.50
    gait = 1 if walk else run
    a = tau * phase
    sway = sin(a)*gait
    swing = cos(a)*gait
    bob = cos(2*a-.5)*gait
    breath = sin(tau*t/3.2) if idle else 0
    twist = 5*swing + 21*wind - 16*strike - 28*follow
    lean = 2*bob + 12*scrape - 6*wind + 17*strike + 12*follow - 7*inhale + 16*roar + 26*dip
    shift = Vector((.128*sway+.12*wind-.14*follow,
                    -.24+.11*wind-.28*strike-.09*follow+.10*inhale-.14*roar+.045*pulse+.11*dip,
                    .095-.048*bob+.027*breath-.12*scrape-.13*strike+.065*inhale-.09*roar-.05*pulse-.18*dip-.08*stamp))
    turns, world, moves = {}, {}, {}
    def origin(k):
        parent = bones[k].parent.name
        if parent == 'root':
            return rest[k]+shift
        p,q = world[parent]
        return p+q@(rest[k]-rest[parent])
    def set_world(k,q):
        parent = bones[k].parent.name
        parent_q = world[parent][1] if parent in world else Quaternion()
        turns[k] = axes[k].inverted() @ parent_q.inverted() @ q @ axes[k]
        world[k] = origin(k), q
    set_world('pelvis',rot(-12+.22*lean,-4*swing,3*sway))
    set_world('spine',rot(-29+.65*lean,.42*twist,2*sway))
    set_world('chest',rot(-44+lean-2*breath,twist,-3*sway+6*wind-5*follow))
    set_world('neck',rot(-16+.83*lean-8*inhale+8*dip,.42*twist,2*sway))
    set_world('head',rot(10+1.8*bob-2*breath-18*inhale-12*roar+2*pulse+17*dip+5*strike,
                         .14*twist+4*breath,3*sway+5*wind-5*strike))
    set_world('jaw',world['head'][1] @ rot(-3+2*breath-6*inhale+19*roar+6*pulse+11*strike+4*dip))
    for i in range(1,7):
        lag = a-.42*i
        set_world(f'tail_{i:02}',rot(-13-1.35*i+3*gait*sin(2*lag)+2*breath+8*wind-6*strike+13*dip,
                                     (6+i)*gait*sin(lag)-.45*twist+4*breath))
    for side,sign,lag in [('.L',1,0),('.R',-1,.5)]:
        set_world('ear'+side,world['head'][1] @ rot(6*bob-19*dip-14*inhale+7*pulse,sign*4*breath))
        pull = wind if sign>0 else -.35*wind
        cut = strike if sign>0 else -.23*strike
        across = follow if sign>0 else -.18*follow
        drag = scrape if sign>0 else 0
        pendulum = sign*(11*swing-4*run*cos(a))
        set_world('upper_arm'+side,rot(9+pendulum+6*drag-26*inhale-10*roar-14*dip-12*strike-7*follow,
                      sign*(-14+35*pull-31*cut-59*across+8*inhale+17*dip),sign*(17+5*drag-14*inhale-13*roar-16*cut)))
        set_world('forearm'+side,rot(-5+pendulum+6*drag-25*inhale-14*roar-10*strike-16*dip,
                      sign*(-19+37*pull-29*cut-54*across+18*dip),sign*(14-14*inhale-13*roar-13*cut)))
        set_world('hand'+side,rot(4+pendulum*.6+4*drag-16*inhale-8*roar-6*strike-8*dip,
                      sign*(-10+30*pull-23*cut-54*across+15*dip),sign*(7-10*inhale)))
        dy,dz = step(phase+lag, 2.12 if walk else 12*.5/1.75, .55 if walk else .37, .29 if walk else .40)
        dy *= gait
        dz *= gait
        if clip == 'Charge':
            for plant in ([.49,1.35] if sign>0 else [.94]):
                dz += .26*bell(t,plant-.16,.16)
        thigh,shin,hock,foot,stride = [k+side for k in ('thigh','shin','hock','foot','stride')]
        p,q,r = rest[thigh],rest[shin],rest[hock]
        offset = Vector((0,dy-.40,dz))
        target = r+offset-origin(thigh)
        leg = (q-p).length+(r-q).length
        if target.length > leg-.07:
            target.length = leg-.07*exp(-(target.length-leg+.07)/.07)
        one,two = bend(q-p,r-q,target,q-p)
        set_world(thigh,one)
        set_world(shin,two)
        set_world(hock,rot())
        set_world(foot,rot())
        # Curl the much smaller pair against the belly. They never carry weight.
        tuck = rot(18-7*dip-14*inhale+sign*4*swing,-sign*34+twist*.42)
        set_world(stride,tuck)
        anchor = Vector((sign*1.14,-1.25,.28))
        delta = Vector((-sign*.09,-.14+.08*dip,.75+.14*inhale+.04*dip))
        offset = anchor + delta - rest['pelvis'] - tuck @ (anchor-rest['pelvis'])
        moves[stride] = list(axes['pelvis'].inverted() @ world['pelvis'][1].inverted() @ offset)
    # Seat the skinned hind pads through the heavy walk, preserving the airborne rush frames.
    if clip in ('Biped','Sentinel'):
        heights = {}
        for key in pad_bones:
            pt,q = world[key]
            row = np.array(q.to_matrix()[2])
            heights[key] = [*row,pt.z-row@rest[key]]
        shift.z -= float(np.min(pad_weights @ np.array(list(heights.values())).flatten()))
    return (turns,axes['pelvis'].inverted()@shift,1.), moves, 1+.13*inhale+.065*roar+.05*pulse+.018*breath


def unpack(file):
    raw = file.read_bytes()
    end = 20+struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:end]), bytearray(raw[end+8:])


donor = source/'matriarch_motion.glb'
assert sha256(donor.read_bytes()).hexdigest() == json.loads((source/'matriarch.json').read_text())['animated']
g,buf = unpack(stage/'current.glb')
g.pop('animations')
write_glb(stage/'bind.glb',g,buf)
def read(key, dtype, columns):
    i = g['meshes'][0]['primitives'][0]['attributes'][key]
    acc = g['accessors'][i]
    view = g['bufferViews'][acc['bufferView']]
    return np.frombuffer(buf,dtype,acc['count']*columns,view['byteOffset']).reshape(-1,columns)


pos = read('POSITION','<f4',3)
pads = (pos[:,1]<.14) & (pos[:,2]<.3)
xyz = np.column_stack((pos[pads,0],-pos[pads,2],pos[pads,1],np.ones(pads.sum())))
joints = read('JOINTS_0','u1',4)[pads]
weights = read('WEIGHTS_0','<f4',4)[pads]
pad_bones, coeff = [], []
for j,node in enumerate(g['skins'][0]['joints']):
    w = (weights*(joints==j)).sum(axis=1)
    if w.any():
        pad_bones.append(g['nodes'][node]['name'])
        coeff.append(xyz*w[:,None])
pad_weights = np.column_stack(coeff)
actions, translations, scales = {}, {}, {}
for name,n in clips.items():
    samples = [pose(name,i) for i in range(n+1)]
    if name in ['Biped','Sentinel']:
        samples[-1] = samples[0]
    actions[name] = [s[0] for s in samples]
    translations[name] = {k:[s[1][k] for s in samples] for k in samples[0][1]}
    scales[name] = [s[2] for s in samples]
pack('matriarch',actions,stage,source=(stage/'bind.glb').read_bytes(),translations=translations)
g,buf = unpack(stage/'matriarch_motion.glb')
nodes = {n['name']:i for i,n in enumerate(g['nodes'])}
# Swell only the throat. Cancel inherited scale at the skull.
for clip in g['animations']:
    for joint,exponent in [('neck',1),('head',-1)]:
        values = np.array([[s**exponent]*3 for s in scales[clip['name']]],dtype='<f4')
        clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=nodes[joint],path='scale')))
        clip['samplers'].append(dict(input=clip['samplers'][0]['input'],output=len(g['accessors']),interpolation='LINEAR'))
        g['accessors'].append(dict(bufferView=len(g['bufferViews']),componentType=5126,count=len(values),type='VEC3'))
        g['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=values.nbytes))
        buf.extend(values.tobytes())
write_glb(stage/'sample.glb',g,buf)
print('Sampled',clips)
