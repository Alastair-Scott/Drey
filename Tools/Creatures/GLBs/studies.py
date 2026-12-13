"""Bake one offline tell per heavy creature using the fitted, packed working rigs."""
from pathlib import Path
import bpy,json,sys
import numpy as np
from math import sin,pi
from mathutils import Vector,Quaternion
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from motion import rot,bell,ramp,curve,bend
from motion_io import pack,rig_keys,root

STUDIES={
    'springheel':('Vault',174,[(0,'Set'),(32,'Wind up'),(45,'Leave'),(83,'Apex'),(121,'Touch down'),(132,'Absorb')]),
    'bulwark':('PlateWarning',208,[(0,'Set'),(48,'Knock one'),(84,'Knock two'),(120,'Knock three'),(161,'Brace')]),
    'gallnut':('PouchHeave',192,[(0,'Set'),(45,'Gurgle'),(88,'Inhale'),(112,'Hiss'),(133,'Recoil')]),
    'matriarch':('DockRoar',290,[(0,'Set'),(60,'Draw breath'),(123,'Roar'),(177,'Raise'),(211,'Strike'),(234,'Recover')])
}
out=root/'HeavyStudies'
out.mkdir(exist_ok=True)
stage=Path('Saved/Brood/HeavyStudies').resolve()
stage.mkdir(parents=True,exist_ok=True)

def sample(name,rig,t):
    # The fitted rigs have different rest angles. Use armature-space rotations on the original axes.
    joints={k:Quaternion() for k in rig.pose.bones.keys() if k!='root'}
    rotations={k:Quaternion() for k in joints}
    def turn(key,*angles):
        rotations[key]=rot(*angles)
        axes=rig.data.bones[key].matrix_local.to_quaternion()
        joints[key]=axes.inverted()@rot(*angles)@axes
    height=0
    if name=='springheel':
        load=bell(t,32,30)
        landing=bell(t,132,26)
        lift=bell(t,57,18)
        air=max(0,min(1,(t-45)/76))
        flight=4*air*(1-air)
        height=4.905*.76**2*air*(1-air)
        turn('spine',4*load-4*flight-4*lift+4*landing)
        turn('chest',-6*lift+3*landing)
        turn('neck',10*load-12*lift-5*flight)
        turn('head',-9*load+9*landing)
        turn('jaw',-8*load+8*lift)
        for side in ['.L','.R']:
            turn('upper_arm'+side,-10*flight-8*lift)
            turn('forearm'+side,-6*flight)
            turn('thigh'+side,30*flight+6*lift*flight)
            turn('shin'+side,-18*flight)
            turn('hock'+side,8*flight)
            turn('ear'+side,13*flight)
        whip=-13*load+19*flight-17*landing
    elif name=='bulwark':
        thump=sum(bell(t,at,13) for at in [48,84,120])
        roll=sum(sign*bell(t,at-5,18) for sign,at in [(1,48),(-1,84),(1,120)])
        brace=bell(t,161,47)
        turn('chest',1.2*thump,0,roll*1.3)
        turn('neck',-11*thump+13*brace,roll*6,roll*5)
        turn('head',8*thump-5*brace,-3*roll)
        turn('jaw',-7*brace+6*thump)
        for side,sign in [('.L',1),('.R',-1)]:
            turn('ear'+side,thump*14+sign*roll*5)
            turn('upper_arm'+side,-2.4*thump,0,-2*roll)
        whip=6*thump-9*brace
    elif name=='gallnut':
        fill=bell(t,88,69)
        heave=bell(t,112,20)
        twitch=sin(t*.23)*bell(t,52,46)
        recoil=bell(t,133,36)
        turn('neck',-12*fill+19*heave-5*recoil,4*twitch)
        turn('head',-7*fill+5*heave,0,4*twitch)
        turn('jaw',-13*fill+13*heave)
        for side,sign in [('.L',1),('.R',-1)]:
            turn('pouch_1'+side,8*fill-14*heave+sign*4*twitch,0,-sign*12*fill)
            turn('ear'+side,-7*fill+16*heave)
        whip=10*fill-8*recoil
    else:
        breath=bell(t,60,60)
        roar=bell(t,123,57)
        raise_arms=curve(t,(0,0),(71,.16),(125,.43),(177,1),(211,0))
        slam=bell(t,211,24)
        shake=sin(.42*t)*roar
        recover=bell(t,234,49)
        turn('spine',-3*roar-4*raise_arms+3*slam)
        turn('chest',-3*raise_arms+2*slam,0,2*shake)
        turn('neck',8*breath-11*roar+9*slam,6*shake)
        turn('head',-6*roar+3*shake,0,8*breath-3*recover)
        turn('jaw',-15*breath+10*roar+2*shake-6*slam)
        for side,sign in [('.L',1),('.R',-1)]:
            turn('upper_arm'+side,-32*raise_arms-7*slam,0,-sign*(13*roar+6*raise_arms))
            turn('forearm'+side,-20*raise_arms+5*slam)
            turn('hand'+side,21*raise_arms-6*slam)
            turn('ear'+side,12*roar)
        whip=3*breath-9*roar+5*slam
    for i in range(1,7):
        turn(f'tail_{i:02}',whip*(.58 if i==1 else .09),whip*(.21 if i<=2 else -.06))
    if name in ('springheel','bulwark'):
        # Solve to the original wrist contacts in the new chest frame. Release only in flight.
        blend=1-min(1,flight*2.3) if name=='springheel' else 1
        bones=rig.data.bones
        spine=bones['spine'].head_local
        chest=bones['chest'].head_local
        trunk=rotations['spine']
        torso=trunk@rotations['chest']
        for side in ['.L','.R']:
            upper,lower,paw=[k+side for k in ('upper_arm','forearm','hand')]
            a,b,c=[bones[k].head_local for k in (upper,lower,paw)]
            origin=spine+trunk@(chest-spine)+torso@(a-chest)
            one,two=bend(b-a,c-b,c-origin,b-a)
            for key,q in [(upper,torso.inverted()@one),(lower,one.inverted()@two),(paw,two.inverted())]:
                axes=bones[key].matrix_local.to_quaternion()
                joints[key]=axes.inverted()@rotations[key].slerp(q,blend)@axes
    inv=rig.data.bones['pelvis'].matrix_local.to_quaternion().inverted()
    return joints,inv@Vector((0,0,height)),1.

def protect_forepaws(skin,clipfile):
    # The Matriarch has walking paws directly under her long arms. Keep the lower
    # pair on the trunk in this study, with a gradual handoff at the shoulder.
    import struct
    raw=bytearray(clipfile.read_bytes())
    end=20+struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:end])
    def array(name,fmt,size):
        acc=g['accessors'][g['meshes'][0]['primitives'][0]['attributes'][name]]
        view=g['bufferViews'][acc['bufferView']]
        return np.frombuffer(raw,dtype=fmt,offset=end+8+view['byteOffset'],count=size*acc['count']).reshape(-1,size)
    points=array('POSITION','<f4',3)
    idx=array('JOINTS_0','u1',4)
    weights=array('WEIGHTS_0','<f4',4)
    names=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
    x,z,f=points.T
    w=np.abs(x)
    f=f+3
    def smooth(a,start,stop):
        u=np.clip((a-start)/(stop-start),0,1)
        return u*u*(3-2*u)
    envelope=np.maximum.reduce([
        smooth(w,1.69,1.84)*smooth(f,3.57,3.95),
        smooth(w,1.44,1.64)*smooth(f,3.85,4.25)*smooth(z,.62,1.1),
        smooth(z,1.28,2.13)*smooth(w,.94,1.53),
        smooth(f,5.10,5.25)])
    mat=np.zeros((len(points),len(names)),np.float32)
    np.add.at(mat,(np.arange(len(points))[:,None],idx),weights)
    arms=[i for i,k in enumerate(names) if k.startswith(('upper_arm','forearm','hand'))]
    moved=mat[:,arms].sum(axis=1)*(1-envelope)
    mat[:,arms]*=envelope[:,None]
    chest=smooth(z,.48,1.52)
    mat[:,names.index('chest')]+=moved*chest
    mat[:,names.index('pelvis')]+=moved*(1-chest)
    chosen=np.argsort(-mat,axis=1)[:,:4]
    values=np.take_along_axis(mat,chosen,axis=1)
    values[values<.0001]=0
    weights[:]=values/values.sum(axis=1,keepdims=True)
    idx[:]=np.where(weights>0,chosen,0)
    clipfile.write_bytes(raw)
    rows={tuple(point):i for i,point in enumerate(points) if moved[i]>.000001}
    count=0
    for v in skin.data.vertices:
        i=rows.get((v.co.x,v.co.z,-v.co.y))
        if i is None:
            continue
        count+=1
        for k in [grp.group for grp in v.groups]:
            skin.vertex_groups[k].remove([v.index])
        for k,amount in zip(idx[i],weights[i]):
            if amount>0:
                skin.vertex_groups[names[k]].add([v.index],float(amount),'REPLACE')
    assert count==len(rows),(count,len(rows))
    print('Reweighted',count,'arm boundary vertices',flush=True)

def build(name):
    clip,end,cues=STUDIES[name]
    bpy.ops.wm.open_mainfile(filepath=str(root/name/(name+'.blend')))
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    rig=bpy.data.objects['Rig_'+name]
    skin=bpy.data.objects['SK_'+name]
    rig.animation_data_clear()
    scene.render.fps=100
    scene.frame_start=0
    scene.frame_end=end
    scene.frame_set(0)
    scene.render.threads=4
    scene.render.resolution_x=680
    scene.render.resolution_y=480
    scene.cycles.samples=3
    scene.render.use_persistent_data=True
    frames=[sample(name,rig,t) for t in range(end+1)]
    action=bpy.data.actions.new(clip)
    rig_keys(rig,frames,action)
    pack(name,{clip:frames},out)
    if name=='matriarch':
        protect_forepaws(skin,out/(name+'_motion.glb'))
    for tick,label in cues:
        scene.timeline_markers.new(label,frame=tick)
    camera=scene.camera
    points=np.empty((len(skin.data.vertices),3),np.float32)
    bounds=[]
    for t in range(end+1):
        scene.frame_set(t)
        mesh=skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        mesh.vertices.foreach_get('co',points.ravel())
        bounds.append([*points.min(axis=0),*points.max(axis=0)])
    bounds=np.array(bounds)
    assert np.isfinite(bounds).all()
    center=(bounds[:,:3].min(axis=0)+bounds[:,3:].max(axis=0))/2
    camrot=Vector((1,-.40,.12)).to_track_quat('Z','Y')
    camera.rotation_euler=camrot.to_euler()
    camera.location=Vector(center)+camrot@Vector((0,0,20))
    span=bounds[:,3:].max(axis=0)-bounds[:,:3].min(axis=0)
    camera.data.ortho_scale=1.14*max(span[1]+.25*span[0],(span[2]+.07*span[0])*680/480)
    report=dict(clip=clip,ticks=end,cues=cues,min_mm=round(1000*float(bounds[:,2].min()),2),
        peak_floor_mm=round(1000*float(bounds[:,2].max()),2),max_height_m=round(float(bounds[:,5].max()),3))
    print('Study',name,report,flush=True)
    scene.frame_set(0)
    scene.render.filepath='//'+name+'_'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')))
    (out/(name+'.json')).write_text(json.dumps(report,indent=2))
    for tick,label in cues:
        scene.frame_set(tick)
        scene.render.filepath=str(stage/f'{name}_{tick:03}.png')
        bpy.ops.render.render(write_still=True)

for name in sys.argv[sys.argv.index('--')+1:] or STUDIES:
    build(name)
