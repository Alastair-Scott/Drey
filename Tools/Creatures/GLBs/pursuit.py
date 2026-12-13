"""Append in-place pursuit to the four validated studies, keeping their action tracks intact."""
import bpy, json, struct, sys
import numpy as np
from math import sin, cos, tau, exp, pi
from mathutils import Vector, Quaternion
from pathlib import Path
from hashlib import sha256
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from motion import rot,bend,ramp
from motion_io import pack,rig_keys,root,write_glb
from fits import FITS

src=root/'HeavyStudies'
out=root/'HeavyRuntime'
stage=Path('Saved/Brood/HeavyPhase2').resolve()
for folder in (out,stage):
    folder.mkdir(parents=True,exist_ok=True)

# Cycle in centiseconds, paw travel each way, clearance, torso sway, stance fraction.
gaits={'springheel':(34,.145,.100,.016,.32),'bulwark':(74,.195,.099,.046,.52),
       'gallnut':(44,.081,.059,.012,.41),'matriarch':(98,.37,.178,.068,.54)}

def paw(phase,stance,step,lift):
    u=phase%1
    if u<stance:
        return Vector((0,step*(2*u/stance-1),0))
    v=(u-stance)/(1-stance)
    return Vector((0,step*cos(v*pi),lift*sin(v*pi)**2))

def walking_paws(raw,rig,skin):
    # The long arms must stay free during pursuit. Two weight transfers from the
    # pelvis to identical child transforms leave the original roar unchanged.
    end=20+struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:end])
    buf=bytearray(raw[end+8:])
    sk=g['skins'][0]
    joints=sk['joints']
    parent=next(i for i in joints if g['nodes'][i]['name']=='pelvis')
    pi=joints.index(parent)
    acc=g['accessors'][sk['inverseBindMatrices']]
    view=g['bufferViews'][acc['bufferView']]
    offset=view['byteOffset']
    mats=buf[offset:offset+view['byteLength']]
    view['byteOffset']=len(buf)
    buf.extend(mats+mats[64*pi:64*(pi+1)]*2)
    view['byteLength']+=128
    acc['count']+=2
    def read(attr,kind,cols):
        a=g['accessors'][g['meshes'][0]['primitives'][0]['attributes'][attr]]
        v=g['bufferViews'][a['bufferView']]
        return np.frombuffer(buf,dtype=kind,offset=v['byteOffset'],count=cols*a['count']).reshape(-1,cols)
    pos=read('POSITION','<f4',3)
    idx=read('JOINTS_0','u1',4)
    weights=read('WEIGHTS_0','<f4',4)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    bones=rig.data.edit_bones
    for side in ('L','R'):
        key='stride.'+side
        b=bones.new(key)
        b.parent=bones['pelvis']
        b.head,b.tail,b.roll=b.parent.head,b.parent.tail,b.parent.roll
        g['nodes'][parent]['children'].append(len(g['nodes']))
        joints.append(len(g['nodes']))
        g['nodes'].append(dict(name=key))
        skin.vertex_groups.new(name=key)
    bpy.ops.object.mode_set(mode='OBJECT')
    names=[g['nodes'][i]['name'] for i in joints]
    rows={}
    for i,(x,z,f) in enumerate(pos):
        fraction=ramp(z,1.27,.46)*ramp(f,.05,.54)*ramp(abs(x),.16,.52)
        if fraction<=0 or pi not in idx[i]:
            continue
        new=len(joints)-(2 if x>0 else 1)
        row={int(k):float(w) for k,w in zip(idx[i],weights[i]) if w>0}
        row[new]=row[pi]*fraction
        row[pi]-=row[new]
        best=sorted(row,key=row.get,reverse=True)[:4]
        total=sum(row[k] for k in best)
        idx[i]=0
        weights[i]=0
        for j,k in enumerate(best):
            if row[k]>0:
                idx[i,j]=k
                weights[i,j]=row[k]/total
        rows[(x,-f,z)]=i
    for v in skin.data.vertices:
        i=rows.get(tuple(v.co))
        if i is not None:
            for n in [grp.group for grp in v.groups]:
                skin.vertex_groups[n].remove([v.index])
            for k,w in zip(idx[i],weights[i]):
                if w>0:
                    skin.vertex_groups[names[k]].add([v.index],float(w),'REPLACE')
    path=stage/'paw_bind.glb'
    write_glb(path,g,buf)
    return path.read_bytes()

def sample(name,rig,t):
    ticks,step,lift,sway,stance=gaits[name]
    a=tau*t
    boss=name=='matriarch'
    quick=name=='springheel'
    shift=Vector((sway*sin(a),0,-lift*(.20+.18*cos(2*a-.6))))
    bones=rig.data.bones
    turns={}
    world={}
    def origin(key):
        b=bones[key]
        if key=='pelvis':
            return b.head_local+shift
        pt,q=world[b.parent.name]
        return pt+q@(b.head_local-b.parent.head_local)
    def add(key,q,absolute=False):
        b=bones[key]
        parent=world[b.parent.name][1] if key!='pelvis' else Quaternion()
        local=parent.inverted()@q if absolute else q
        axes=b.matrix_local.to_quaternion()
        turns[key]=axes.inverted()@local@axes
        world[key]=(origin(key),parent@local)
    add('pelvis',rot())
    add('spine',rot((3 if quick else 1.2)*sin(2*a),1.5*sin(a)))
    add('chest',rot(.8*cos(2*a),-2*sin(a),1.7*sin(a)))
    add('neck',rot(2.7*sin(2*a-.4),2*sin(a+.3)))
    add('head',rot(-2*cos(2*a),-1.6*sin(a),-1.2*sin(a)))
    add('jaw',rot(2+2*sin(2*a)))
    for i in range(1,7):
        add(f'tail_{i:02}',rot((4 if i==1 else 1)*sin(2*a-.4*i),(6 if i==1 else 2)*sin(a-.45*i)))
    inv=bones['pelvis'].matrix_local.to_quaternion().inverted()
    extra={}
    for side,lag in [('.L',0),('.R',.5)]:
        add('ear'+side,rot(5*sin(2*a-1)))
        if name=='gallnut':
            add('pouch_1'+side,rot(5*sin(2*a-.5),3*sin(a)))
        for front in (True,False):
            offset=paw(t+lag+(.5 if front else 0),stance,step,lift)
            if front and boss:
                extra['stride'+side]=inv@(offset-shift)
                swing=sin(a+tau*lag)
                add('upper_arm'+side,rot(7*swing-5))
                add('forearm'+side,rot(-4*swing))
                add('hand'+side,rot(5*cos(a+tau*lag)))
                continue
            first,second,last=[k+side for k in (('upper_arm','forearm','hand') if front else ('thigh','shin','foot'))]
            p,q,r=[bones[k].head_local for k in (first,second,last)]
            axis=(r-p).normalized()
            pole=q-p-axis*(q-p).dot(axis)
            if quick and not front:
                offset.z*=.72
            # Ease toward full extension to avoid a knee pop near a straight leg.
            target=r+offset-origin(first)
            reach=(q-p).length+(r-q).length
            margin=reach*.055
            excess=target.length-(reach-margin)
            if excess>0:
                target.length=reach-margin*exp(-excess/margin)
            one,two=bend(q-p,r-q,target,pole)
            add(first,one,True)
            add(second,two,True)
            if not front:
                add('hock'+side,two,True)
            add(last,rot(),True)
    return (turns,inv@shift,1.),extra

def build(name):
    ticks=gaits[name][0]
    bpy.ops.wm.open_mainfile(filepath=str(src/(name+'.blend')))
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    rig=bpy.data.objects['Rig_'+name]
    skin=bpy.data.objects['SK_'+name]
    scene.frame_set(0)
    raw=(src/(name+'_motion.glb')).read_bytes()
    original=sha256(raw).hexdigest()
    if name=='matriarch':
        raw=walking_paws(raw,rig,skin)
    samples=[sample(name,rig,t/ticks) for t in range(ticks)]
    samples.append(samples[0])
    frames=[s[0] for s in samples]
    moves={k:[list(s[1][k]) for s in samples] for k in samples[0][1]}
    scene.frame_end=ticks
    scene.timeline_markers.clear()
    rig.animation_data_clear()
    action=bpy.data.actions.new('Pursuit')
    rig_keys(rig,frames,action)
    for k,values in moves.items():
        b=rig.pose.bones[k]
        for t,v in enumerate(values):
            b.location=v
            b.keyframe_insert('location',frame=t,group=k)
    points=np.empty((len(skin.data.vertices),3),np.float32)
    def evaluate(t):
        scene.frame_set(t)
        mesh=skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        mesh.vertices.foreach_get('co',points.ravel())
        assert np.isfinite(points).all()
        return points.copy()
    # The proxy's toe pads extend below the fitted control points. Seat the lowest
    # pad at the ground plane using pelvis translation, never root movement.
    floor=[float(evaluate(t)[:,2].min()) for t in range(ticks+1)]
    inv=rig.data.bones['pelvis'].matrix_local.to_quaternion().inverted()
    for t,dz in enumerate(floor):
        turns,off,scale=frames[t]
        frames[t]=(turns,off-inv@Vector((0,0,dz)),scale)
        p=rig.pose.bones['pelvis']
        p.location=frames[t][1]
        p.keyframe_insert('location',frame=t,group='pelvis')
    start=evaluate(0)
    lowest=[]
    for t in range(ticks+1):
        pts=evaluate(t)
        lowest.append(float(pts[:,2].min()))
    assert np.max(abs(start-pts))<.0001
    assert max(map(abs,lowest))<.0001
    pack(name,{'Pursuit':frames},out,source=raw,translations={'Pursuit':moves})
    meta=json.loads((src/(name+'.json')).read_text())
    file=out/(name+'_motion.glb')
    report=dict(study=original,animated=sha256(file.read_bytes()).hexdigest(),clips={meta['clip']:meta['ticks'],'Pursuit':ticks},
                length_cm=FITS[name].length*100,tint=FITS[name].tint,correction_mm=[round(min(floor)*1000,2),round(max(floor)*1000,2)],
                floor_error_mm=round(max(map(abs,lowest))*1000,4))
    print(name,report,flush=True)
    (out/(name+'.json')).write_text(json.dumps(report,indent=2))
    scene.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')))
    for tick in [ticks//4,ticks*3//4]:
        scene.frame_set(tick)
        scene.render.filepath=str(stage/f'{name}_{tick:03}.png')
        bpy.ops.render.render(write_still=True)

for name in sys.argv[sys.argv.index('--')+1:] or gaits:
    build(name)
