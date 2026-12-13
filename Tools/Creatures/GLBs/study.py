"""First turn. Use the original two armatures and a common expanding, irregular 3D material boundary."""
from pathlib import Path
from mathutils import Vector
from math import radians,sin,cos,pi
import bpy,sys,random
sys.path.insert(0,str(Path(__file__).parent))
sys.dont_write_bytecode=True
from motion import ramp,curve

out=Path('Assets/Creatures/Rigged/FirstTurn').resolve()
stage=Path('Saved/Brood/FirstTurn').resolve()
bpy.ops.wm.open_mainfile(filepath=str(stage/'animation.blend'))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.render.use_persistent_data=True
scene.render.threads_mode='FIXED'
scene.render.threads=8
scene.cycles.samples=3
scene.cycles.use_denoising=True
scene.cycles.max_bounces=2
scene.cycles.transparent_max_bounces=32
scene.cycles.diffuse_bounces=1
scene.render.resolution_x=960
scene.render.resolution_y=540
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Winter')
scene.world.color=(.13,.18,.26)

def add(name,data=None,pos=(0,0,0)):
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    o.location=pos
    return o

def node(tree,kind,x,y):
    n=tree.nodes.new('ShaderNode'+kind)
    n.location=x,y
    return n

anchor=add('Study travel only')
anchor.empty_display_size=.04
origin=add('Shoulder wave',pos=(0,-.17,.21))
origin.parent=anchor
origin.empty_display_size=.03
for form in ['base','mutated']:
    rig=bpy.data.objects['Rig_nibbler_'+form]
    rig.parent=anchor
    rig.hide_set(True)
    skin=bpy.data.objects['SK_nibbler_'+form]
    tree=skin.data.materials[0].node_tree
    link=tree.links.new
    bsdf=tree.nodes.get('Principled BSDF')
    output=tree.nodes.get('Material Output')
    output.location=850,200
    pos=node(tree,'TexCoord',-1250,-500)
    pos.object=origin
    length=node(tree,'VectorMath',-980,-490)
    length.operation='LENGTH'
    link(pos.outputs['Object'],length.inputs[0])
    noise=node(tree,'TexNoise',-975,-720)
    noise.inputs['Scale'].default_value=26
    noise.inputs['Detail'].default_value=4
    link(pos.outputs['Object'],noise.inputs['Vector'])
    dist=node(tree,'Math',-760,-510)
    dist.operation='MULTIPLY_ADD'
    link(noise.outputs[0],dist.inputs[0])
    dist.inputs[1].default_value=.09
    link(length.outputs['Value'],dist.inputs[2])
    width=node(tree,'Value',-755,-720)
    width.label='Reveal radius, metres'
    for f,v in [(0,0),(315,0),(324,.092),(343,.145),(358,.323),(378,.358),(401,.574),(423,.76),(562,.76)]:
        width.outputs[0].default_value=v
        width.outputs[0].keyframe_insert('default_value',frame=f)
    edge=node(tree,'Math',-520,-510)
    edge.operation='SUBTRACT'
    link(dist.outputs[0],edge.inputs[0])
    link(width.outputs[0],edge.inputs[1])
    mask=node(tree,'Math',-250,-500)
    mask.operation='LESS_THAN' if form=='mutated' else 'GREATER_THAN'
    mask.inputs[1].default_value=.03 if form=='mutated' else -.04
    link(edge.outputs[0],mask.inputs[0])
    # Wine-coloured contact edge on the emerging tissue.
    if form=='mutated':
        rim=node(tree,'Math',-230,-690)
        rim.operation='GREATER_THAN'
        link(edge.outputs[0],rim.inputs[0])
        rim.inputs[1].default_value=.016
        bsdf.inputs['Emission Color'].default_value=(.9,.028,.009,1)
        link(rim.outputs[0],bsdf.inputs['Emission Strength'])
    ghost=node(tree,'BsdfTransparent',160,-380)
    mix=node(tree,'MixShader',550,120)
    link(mask.outputs[0],mix.inputs[0])
    link(ghost.outputs[0],mix.inputs[1])
    link(bsdf.outputs[0],mix.inputs[2])
    link(mix.outputs[0],output.inputs['Surface'])
    for f,hidden in ([(0,False),(424,True)] if form=='base' else [(0,True),(316,False)]):
        for key in ('hide_render','hide_viewport'):
            setattr(skin,key,hidden)
            skin.keyframe_insert(key,frame=f)

# A cold clearing with broken branches, scattered needles and patches of snow.
rng=random.Random(131)
def material(label,c):
    mat=bpy.data.materials.new(label)
    if not mat.node_tree:
        mat.use_nodes=True
    shader=mat.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value=(*c,1)
    shader.inputs['Roughness'].default_value=.88
    return mat
snow=material('Powder',(.32,.39,.47))
tree=snow.node_tree
pos=node(tree,'TexCoord',-990,60)
noise=node(tree,'TexNoise',-760,20)
noise.inputs['Scale'].default_value=8
noise.inputs['Detail'].default_value=6
tree.links.new(pos.outputs['Object'],noise.inputs[0])
color=node(tree,'ValToRGB',-460,180)
color.color_ramp.elements[0].position=.28
color.color_ramp.elements[0].color=(.026,.041,.062,1)
color.color_ramp.elements[1].position=.69
color.color_ramp.elements[1].color=(.43,.52,.62,1)
tree.links.new(noise.outputs[0],color.inputs[0])
shader=tree.nodes['Principled BSDF']
tree.links.new(color.outputs[0],shader.inputs['Base Color'])
bump=node(tree,'Bump',-370,-170)
bump.inputs['Strength'].default_value=.5
bump.inputs['Distance'].default_value=.018
tree.links.new(noise.outputs[0],bump.inputs['Height'])
tree.links.new(bump.outputs[0],shader.inputs['Normal'])
bpy.ops.mesh.primitive_plane_add(size=50,location=(0,0,-.001))
floor=bpy.context.object
floor.name='Snow'
floor.data.materials.append(snow)

def sticks(name,segments,tint):
    verts=[]
    faces=[]
    for a,b,r,ratio in segments:
        q=(b-a).to_track_quat('Z','Y')
        idx=len(verts)
        for pos,rad in [(a,r),(b,r*ratio)]:
            for i in range(9):
                angle=2*pi*i/9
                verts.append(pos+q@Vector((rad*cos(angle),rad*sin(angle),0)))
        for i in range(9):
            k=(i+1)%9
            faces.append((idx+i,idx+k,idx+k+9,idx+i+9))
        faces.append(tuple(idx+9+i for i in range(9)))
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    o=add(name,data)
    o.data.materials.append(material(name,tint))
    return o

forest=[]
litter=[]
for i in range(220):
    x=rng.uniform(-11,2)
    y=rng.uniform(-5,13)
    if x>-.9 and y<1.7:
        continue
    p=Vector((x,y,-.04))
    r=rng.uniform(.035,.19)
    forest.append((p,p+Vector((rng.uniform(-.23,.23),0,5)),r,.71))
    for j in range(4):
        h=rng.uniform(.1,1.8)
        litter.append((p+Vector((0,0,h)),p+Vector((rng.uniform(-.7,.7),rng.uniform(-.8,.8),h+.12)),.015,.13))
for i in range(1050):
    x=rng.uniform(-1.5,1)
    y=rng.uniform(-4,2)
    if abs(x)<.25 and rng.random()<.7:
        continue
    p=Vector((x,y,.0006))
    a=rng.random()*2*pi
    l=rng.uniform(.012,.094)
    litter.append((p,p+Vector((cos(a)*l,sin(a)*l,.001)),l*.026,.22))
pine=sticks('Pines',forest,(.022,.031,.041))
bark=pine.data.materials[0].node_tree
coord=node(bark,'TexCoord',-1230,0)
grain=node(bark,'VectorMath',-1000,100)
grain.operation='MULTIPLY'
grain.inputs[1].default_value=(1,1,.16)
bark.links.new(coord.outputs['Object'],grain.inputs[0])
rough=node(bark,'TexNoise',-760,80)
rough.inputs['Scale'].default_value=24
rough.inputs['Detail'].default_value=4
bark.links.new(grain.outputs[0],rough.inputs['Vector'])
rampnode=node(bark,'ValToRGB',-440,90)
rampnode.color_ramp.elements[0].position=.32
rampnode.color_ramp.elements[0].color=(.009,.011,.013,1)
rampnode.color_ramp.elements[1].position=.66
rampnode.color_ramp.elements[1].color=(.16,.115,.09,1)
bark.links.new(rough.outputs[0],rampnode.inputs[0])
trunk=bark.nodes['Principled BSDF']
bark.links.new(rampnode.outputs[0],trunk.inputs['Base Color'])
fade=node(bark,'MapRange',-530,-230)
fade.inputs['From Min'].default_value=2.4
fade.inputs['From Max'].default_value=10
depth=node(bark,'CameraData',-840,-280)
bark.links.new(depth.outputs['View Distance'],fade.inputs['Value'])
trunk.inputs['Emission Color'].default_value=(.08,.14,.21,1)
bark.links.new(fade.outputs[0],trunk.inputs['Emission Strength'])
sprays=[]
for a,b,r,ratio in litter[:380]:
    if r<.012:
        continue
    for j in range(25):
        pct=rng.uniform(.36,1)
        start=a.lerp(b,pct)
        end=start+(b-a)*.16+Vector((rng.uniform(-.08,.08),rng.uniform(-.08,.08),rng.uniform(-.15,.01)))
        sprays.append((start,end,.022*(1.25-pct),.11))
sticks('Spruce tips',sprays,(.022,.058,.052))
sticks('Needles',litter,(.068,.041,.029))
for label,offset,power,tint,size in [
        ('Winter sky',(1.1,-1.2,2.4),82,(.74,.87,1),2.6),
        ('Snow rim',(-1.4,.8,1.55),148,(.59,.82,1),1.1),
        ('Low sun',(.6,-2,1.05),58,(1,.66,.39),1.1)]:
    light=bpy.data.lights.new(label,'AREA')
    light.shape='DISK'
    light.energy=power
    light.color=tint
    light.size=size
    obj=add(label,light,offset)
    obj.rotation_euler=(Vector((0,0,.24))-obj.location).to_track_quat('-Z','Y').to_euler()
    obj.parent=anchor

cam=bpy.data.cameras.new('First turn')
camera=add('First turn',cam)
scene.camera=camera
cam.clip_start=.01
cam.dof.use_dof=True
cam.dof.aperture_fstop=4.2
cam.lens=55
for f in range(563):
    # Illustrative motion of the actor separate from the in-place rig.
    # Constant horizontal velocity while airborne, then absorb landing and accelerate.
    elapsed=max(0,f-460)
    travel=.035*(elapsed-3) if elapsed>=6 else .035*elapsed**2/12
    if elapsed>44:
        dt=elapsed-44
        travel-=.025*(dt-4) if dt>=8 else .025*dt**2/16
    if elapsed>60:
        travel+=.029*(elapsed-60)**2/24
    if f>=532:
        travel=1.989+(f-532)*.039
    anchor.location.y=-travel
    anchor.keyframe_insert('location',frame=f)
    closer=ramp(f,0,308)
    release=ramp(f,414,482)
    angle=radians(24+22*closer-23*release)
    distance=1.91-.075*closer+.53*release
    center=Vector((0,-.045-travel-.087*release,.229+.004*closer+.087*release))
    camera.location=center+Vector((cos(angle),-sin(angle),.15+.05*release))*distance
    camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
    cam.dof.focus_distance=distance-.1
    camera.keyframe_insert('location',frame=f)
    camera.keyframe_insert('rotation_euler',frame=f)
    cam.keyframe_insert('dof.focus_distance',frame=f)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='TEXTURE'
scene.frame_set(0)
scene.render.filepath='//frames/Turn_'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'FirstTurn.blend'))
