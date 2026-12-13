"""Generate original rigged squirrel-mutant prototype assets for Unreal Engine.
Run with Blender 5.2: blender --background --factory-startup --python build_creatures.py
"""
from pathlib import Path
import bpy, math, random, json, argparse, sys
from mathutils import Vector

ROOT = Path(r'C:\Projects\Random\xy-game\Assets\Creatures')
FPS = 24
CONFIGS = [
 dict(name='Nibbler',scale=.34,bulk=.82,fur=1.0,armor=.14,aux=.35,kind='Small infiltrator',color=(.26,.065,.018,1)),
 dict(name='Razorback',scale=.95,bulk=.9,fur=.65,armor=.85,aux=1.0,kind='Medium melee runner',color=(.19,.040,.011,1)),
 dict(name='Spitter',scale=1.08,bulk=1.14,fur=.45,armor=.7,aux=.7,kind='Medium ranged attacker',color=(.13,.085,.018,1)),
 dict(name='Dreadnought',scale=1.9,bulk=1.42,fur=.7,armor=1.25,aux=1.35,kind='Large armoured bruiser',color=(.11,.035,.013,1)),
]

def material(name,color,rough=.5,metal=0,subsurface=0):
 m=bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=color;p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 p.inputs['Subsurface Weight'].default_value=subsurface
 # Object coordinates keep surface breakup useful before texture authoring.
 tex=m.node_tree.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=38;tex.inputs['Detail'].default_value=3
 bump=m.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.006
 m.node_tree.links.new(tex.outputs['Fac'],bump.inputs['Height']);m.node_tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
 return m

def fresh():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for datablocks in [bpy.data.meshes,bpy.data.armatures,bpy.data.actions,bpy.data.materials,bpy.data.curves]:
  for d in list(datablocks):
   if d.users==0:datablocks.remove(d)
 scene=bpy.context.scene;bpy.context.preferences.filepaths.save_version=0;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1;scene.render.fps=FPS
 scene.world.color=(.025,.025,.025)

class Creature:
 def __init__(self,c):
  self.c=c;self.scale=c['scale'];self.bulk=c['bulk'];self.parts=[];self.bones={};self.rng=random.Random(42+len(c['name']))
  self.collection=bpy.data.collections.new('CREATURE_'+c['name']);bpy.context.scene.collection.children.link(self.collection)
  self.mat={
   'fur':material('M_RustFur',c['color'],.88),
   'furLight':material('M_FurTips',(c['color'][0]*1.65,c['color'][1]*1.7,c['color'][2]*1.5,1),.86),
   'dark':material('M_DarkFur',(.035,.015,.011,1),.86),
   'flesh':material('M_ExposedMuscle',(.22,.018,.025,1),.38,subsurface=.09),
   'sinew':material('M_Sinew',(.34,.055,.048,1),.37),
   'chitin':material('M_Chitin',(.035,.022,.018,1),.32,.12),
   'edge':material('M_ChitinEdge',(.15,.080,.035,1),.42),
   'tooth':material('M_Incisor',(.62,.43,.16,1),.32),
   'eye':material('M_BlackEye',(.004,.002,.001,1),.08),
   'nose':material('M_Nose',(.045,.017,.015,1),.32),
   'mouth':material('M_Mouth',(.025,.001,.004,1),.45),
   'sac':material('M_BileSac',(.24,.31,.035,1),.28,subsurface=.2),
  }
 def vec(self,p):return Vector(p)*self.scale
 def addbone(self,name,head,tail,parent=None):self.bones[name]=(Vector(head),Vector(tail),parent)
 def mesh(self,name,verts,faces,mat,weights):
  data=bpy.data.meshes.new(name);data.from_pydata([tuple(self.vec(v)) for v in verts],[],faces);data.update()
  obj=bpy.data.objects.new(name,data);self.collection.objects.link(obj);obj.data.materials.append(self.mat[mat])
  groups={}
  for i,w in enumerate(weights):
   for bone,value in w.items():
    if value>0:
     if bone not in groups:groups[bone]=obj.vertex_groups.new(name=bone)
     groups[bone].add([i],value,'REPLACE')
  for p in data.polygons:p.use_smooth=True
  self.parts.append(obj);return obj
 def sphere(self,name,center,radii,mat,bone,seg=20,rings=12,weightfn=None):
  center=Vector(center);verts=[];faces=[];weights=[]
  for j in range(rings+1):
   theta=math.pi*j/rings
   for i in range(seg):
    phi=math.tau*i/seg;pos=center+Vector((radii[0]*math.sin(theta)*math.cos(phi),radii[1]*math.sin(theta)*math.sin(phi),radii[2]*math.cos(theta)))
    # Small controlled undulation avoids mathematically perfect spheres.
    if mat not in ['eye','nose','tooth']:
     pos += (pos-center)*(.015*math.sin(i*2.3+j*1.7))
    verts.append(pos);weights.append(weightfn(pos) if weightfn else {bone:1})
  for j in range(rings):
   for i in range(seg):
    a=j*seg+i;b=j*seg+(i+1)%seg;faces.append((a,b,b+seg,a+seg))
  return self.mesh(name,verts,faces,mat,weights)
 def tube(self,name,points,radii,mat,bones,sides=10,flatten=1):
  points=list(map(Vector,points));verts=[];faces=[];weights=[]
  for j,(p,r) in enumerate(zip(points,radii)):
   direction=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
   axis=direction.cross(Vector((1,0,0)))
   if axis.length<.01:axis=direction.cross(Vector((0,1,0)))
   axis.normalize();side=direction.cross(axis).normalized()
   for k in range(sides):
    angle=math.tau*k/sides;verts.append(p+r*(math.cos(angle)*axis+math.sin(angle)*side*flatten))
    if isinstance(bones,dict):weights.append(bones)
    elif isinstance(bones,str):weights.append({bones:1})
    else:
     bone=bones[min(j,len(bones)-1)]
     weights.append(bone if isinstance(bone,dict) else {bone:1})
  for j in range(len(points)-1):
   for k in range(sides):
    a=j*sides+k;b=j*sides+(k+1)%sides;faces.append((a,b,b+sides,a+sides))
  faces += [tuple(reversed(range(sides))),tuple((len(points)-1)*sides+k for k in range(sides))]
  return self.mesh(name,verts,faces,mat,weights)
 def tuft(self,verts,faces,weights,base,direction,length,width,bone):
  base=Vector(base);direction=Vector(direction).normalized();u=direction.cross(Vector((1,0,0)))
  if u.length<.1:u=direction.cross(Vector((0,1,0)))
  u.normalize();v=direction.cross(u);start=len(verts)
  for along,rad in [(0,width),(.55,width*.65),(1,0.001)]:
   p=base+direction*length*along+Vector((0,.1*length*along,0))
   for k in range(5):
    a=math.tau*k/5;verts.append(p+u*rad*math.cos(a)+v*rad*math.sin(a));weights.append({bone:1})
  for j in range(2):
   for k in range(5):
    a=start+j*5+k;b=start+j*5+(k+1)%5;faces.append((a,b,b+5,a+5))
 def furpatch(self,name,center,radii,count,bone,length=.1,backonly=False):
  verts=[];faces=[];weights=[];center=Vector(center)
  for _ in range(count):
   z=self.rng.uniform(-.8,1);a=self.rng.random()*math.tau;rad=math.sqrt(1-z*z);n=Vector((rad*math.cos(a),rad*math.sin(a),z))
   if backonly and n.z<.1:continue
   p=center+Vector((n.x*radii[0],n.y*radii[1],n.z*radii[2]))
   d=(n*.55+Vector((0,.4,.2))).normalized()
   self.tuft(verts,faces,weights,p,d,length*self.rng.uniform(.6,1.35),length*.045,bone)
  return self.mesh(name,verts,faces,'furLight',weights)
 def bodyweights(self,p):
  y=p.y
  if y>.16:
   t=min(1,(y-.16)/.24);return {'pelvis':.5+.5*t,'chest':.5-.5*t}
  if y<-.30:
   t=min(1,(-y-.30)/.34);return {'chest':1-t*.8,'neck':t*.8}
  return {'pelvis':max(0,(y+.3)/.46)*.5,'chest':1-max(0,(y+.3)/.46)*.5}
 def skeleton(self):
  self.addbone('root',(0,0,0),(0,0,.15))
  self.addbone('pelvis',(0,.35,.63),(0,.05,.66),'root')
  self.addbone('chest',(0,.05,.66),(0,-.40,.76),'pelvis')
  self.addbone('neck',(0,-.40,.76),(0,-.62,.84),'chest')
  self.addbone('head',(0,-.62,.84),(0,-.92,.86),'neck')
  self.addbone('jaw',(0,-.67,.76),(0,-.96,.72),'head')
  tail=[(0,.40,.66),(0,.70,.84),(0,.84,1.14),(0,.88,1.48),(0,.72,1.76),(0,.46,1.85)]
  for i in range(5):self.addbone('tail_%02d'%(i+1),tail[i],tail[i+1],'pelvis' if i==0 else 'tail_%02d'%i)
  for side,sign in [('L',1),('R',-1)]:
   for typ,points in [('front',[(sign*.23,-.36,.72),(sign*.32,-.23,.35),(sign*.34,-.51,.11),(sign*.34,-.70,.065)]),('hind',[(sign*.24,.30,.64),(sign*.40,.43,.36),(sign*.35,.20,.11),(sign*.35,.00,.065)])]:
    for i,name in enumerate(['upper','lower','paw']):self.addbone(typ+'_'+name+'.'+side,points[i],points[i+1],('chest' if typ=='front' else 'pelvis') if i==0 else typ+'_'+['upper','lower','paw'][i-1]+'.'+side)
   aux=[(sign*.19,-.10,.85),(sign*.48,-.20,1.03),(sign*.64,-.48,.78),(sign*.62,-.73,.45)]
   for i,name in enumerate(['upper','lower','blade']):self.addbone('aux_'+name+'.'+side,aux[i],aux[i+1],'chest' if i==0 else 'aux_'+['upper','lower','blade'][i-1]+'.'+side)
  armdata=bpy.data.armatures.new('SKEL_'+self.c['name']);arm=bpy.data.objects.new('RIG_'+self.c['name'],armdata);self.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;arm.select_set(True)
  bpy.ops.object.mode_set(mode='EDIT')
  for name,(head,tail,parent) in self.bones.items():
   b=armdata.edit_bones.new(name);b.head=self.vec(head);b.tail=self.vec(tail)
   if parent:b.parent=armdata.edit_bones[parent]
  bpy.ops.object.mode_set(mode='OBJECT');arm.show_in_front=True;armdata.display_type='OCTAHEDRAL';self.arm=arm
  for b in arm.pose.bones:b.rotation_mode='XYZ'
 def model(self):
  b=self.bulk
  self.sphere('Torso',(0,-.02,.68),(.25*b,.50,.27*b),'flesh' if self.c['armor']>.3 else 'fur','chest',32,20,self.bodyweights)
  self.sphere('Haunches',(0,.28,.61),(.29*b,.30,.30*b),'fur','pelvis',24,16)
  self.sphere('ShoulderMantle',(0,-.30,.78),(.27*b,.27,.25*b),'fur','chest',24,16)
  self.sphere('Throat',(0,-.53,.79),(.18*b,.25,.18*b),'flesh' if self.c['armor']>.3 else 'fur','neck',24,14)
  self.sphere('Skull',(0,-.71,.88),(.176,.245,.194),'fur','head',32,20)
  self.sphere('MuzzleL',(.065,-.91,.80),(.084,.115,.073),'furLight','head')
  self.sphere('MuzzleR',(-.065,-.91,.80),(.084,.115,.073),'furLight','head')
  self.sphere('Nose',(0,-1.015,.835),(.052,.030,.037),'nose','head')
  # The dark oral cavity and a separate hinged jaw read even during the attack.
  self.sphere('OralCavity',(0,-.885,.736),(.116,.10,.098),'mouth','head')
  self.sphere('LowerJaw',(0,-.84,.682),(.128,.17,.060),'fur','jaw')
  self.sphere('Tongue',(0,-.91,.715),(.065,.095,.012),'sinew','jaw')
  for sign,side in [(1,'L'),(-1,'R')]:
   self.sphere('EyeSocket.'+side,(sign*.145,-.79,.925),(.051,.069,.055),'dark','head')
   self.sphere('Eye.'+side,(sign*.166,-.825,.936),(.028,.034,.030),'eye','head',24,14)
   self.sphere('Brow.'+side,(sign*.141,-.79,.977),(.056,.087,.020),'fur','head')
   self.sphere('Ear.'+side,(sign*.15,-.62,1.09),(.057,.039,.14),'fur','head')
   self.sphere('EarInner.'+side,(sign*.15,-.66,1.097),(.033,.012,.105),'sinew','head')
   self.furpatch('EarTufts.'+side,(sign*.15,-.62,1.18),(.055,.035,.065),25,'head',.045)
   self.tube('UpperIncisor.'+side,[(sign*.039,-.981,.795),(sign*.041,-.998,.738),(sign*.037,-1.008,.672)],[.025,.023,.009],'tooth','head',8,flatten=.7)
   self.tube('LowerIncisor.'+side,[(sign*.032,-.953,.683),(sign*.035,-.984,.731)],[.022,.009],'tooth','jaw',8)
   # Whiskers are tapered geometry, exported without a grooming dependency.
   for k in range(5):
    x=sign*.105;y=-.94+k*.015;z=.82+k*.009
    self.tube('Whisker.%s.%d'%(side,k),[(x,y,z),(sign*.26,y-.04,z+.015),(sign*(.34+k*.012),y-.02,z+.04)],[.003,.0015,.0003],'dark','head',4)
   for typ in ['front','hind']:
    names=[typ+'_'+n+'.'+side for n in ['upper','lower','paw']]
    p0=self.bones[names[0]][0];p1=self.bones[names[1]][0];p2=self.bones[names[2]][0];p3=self.bones[names[2]][1]
    pts=[p0,p0.lerp(p1,.4),p1,p1.lerp(p2,.55),p2,p3]
    rs=[.115*b,.125*b,.075*b,.055,.045,.048]
    if typ=='hind':rs=[r*1.25 for r in rs]
    self.tube(typ+'Limb.'+side,pts,rs,'flesh' if typ=='front' and self.c['armor']>.3 else 'fur',[names[0],names[0],{names[0]:.5,names[1]:.5},names[1],{names[1]:.5,names[2]:.5},names[2]],14)
    self.sphere(typ+'Knee.'+side,p1,(.075*b,.073*b,.085*b),'chitin' if self.c['armor']>.3 else 'fur',names[1])
    self.sphere(typ+'Paw.'+side,p3,(.076,.09,.040),'fur',names[2])
    self.furpatch(typ+'LimbTufts.'+side,p0.lerp(p1,.3),(.12*b,.10,.16),int(45*self.c['fur']),names[0],.045)
    for k in range(4):
     toe=Vector((p3.x+(k-1.5)*.032,p3.y-.03,p3.z))
     self.tube(typ+'Toe.%s.%d'%(side,k),[toe,toe+Vector((0,-.10,-.012)),toe+Vector((0,-.16,.005))],[.021,.016,.001],'tooth',names[2],7)
   auxnames=['aux_'+n+'.'+side for n in ['upper','lower','blade']]
   pts=[self.bones[auxnames[0]][0],self.bones[auxnames[1]][0],self.bones[auxnames[2]][0],self.bones[auxnames[2]][1]]
   # Small Nibblers retain a subtler secondary claw silhouette.
   factor=self.c['aux'];anchor=pts[0]
   pts=[anchor+(p-anchor)*factor for p in pts]
   self.tube('AuxScythe.'+side,pts,[.067*factor,.072*factor,.052*factor,.002],'chitin',[auxnames[0],{auxnames[0]:.35,auxnames[1]:.65},auxnames[2],auxnames[2]],12)
   for i in [0,1]:self.sphere('AuxJoint.%s.%d'%(side,i),pts[i+1],(.075*factor,)*3,'edge',auxnames[i+1],16,10)
   # Exposed rib/tendon arcs frame the side of the abdomen.
   if self.c['armor']>.3:
    for k in range(6):
     y=.19-k*.085
     self.tube('Rib.%s.%d'%(side,k),[(sign*.10,y,(.68+.23*b if self.c['name']=='Dreadnought' else .87*b)),(sign*.24*b,y-.015,.79),(sign*.26*b,y+.01,.61),(sign*.17*b,y+.025,.49)],[.018,.025,.022,.008],'sinew','chest',8)
    for k in range(4):
     y=-.33+k*.14
     self.tube('FlankSpine.%s.%d'%(side,k),[(sign*.23*b,y,.86),(sign*.34*b,y+.03,.99),(sign*.38*b,y+.13,1.10)],[.055,.034,.001],'chitin','chest',8)
  # A bushy, strongly curved tail is the primary squirrel silhouette.
  tailpts=[self.bones['tail_%02d'%(i+1)][0] for i in range(5)]+[self.bones['tail_05'][1]]
  tailr=[.11,.17,.23,.25,.21,.07]
  self.tube('TailCore',tailpts,tailr,'fur',['tail_01','tail_02','tail_03','tail_04','tail_05','tail_05'],20,flatten=.88)
  for i in range(1,6):
   pos=tailpts[i];r=tailr[i]
   self.furpatch('TailPlume_%02d'%i,pos,(r,r*.82,r*1.15),210,'tail_%02d'%min(i+1,5),.095 if i<5 else .065)
   if self.c['armor']>.3 and i<5:
    self.tube('TailHook_%02d'%i,[pos+Vector((0,-r*.7,.05)),pos+Vector((0,-r-.07,.16)),pos+Vector((0,-r-.17,.10))],[.057,.035,.001],'chitin','tail_%02d'%min(i+1,5),10)
  self.furpatch('HaunchCoat',(0,.28,.62),(.29*b,.28,.29*b),int(360*self.c['fur']),'pelvis',.055)
  self.furpatch('ShoulderCoat',(0,-.26,.79),(.28*b,.26,.25*b),int(280*self.c['fur']),'chest',.055,True)
  self.furpatch('CrownCoat',(0,-.69,1.03),(.17,.19,.09),85,'head',.040,True)
  # Layered dorsal shields and swept spines differentiate the armoured castes.
  if self.c['armor']>.3:
   for k in range(7):
    y=-.45+k*.14;z=.93+.035*math.sin(k)
    width=(.12 if self.c['name']=='Razorback' else .17)*b
    self.sphere('DorsalShield_%02d'%k,(0,y,z),(width,.13,.065),'chitin','chest' if k<4 else 'pelvis',16,10)
    self.tube('DorsalSpine_%02d'%k,[(0,y,z+.02),(0,y+.06,z+.14*self.c['armor']),(0,y+.15,z+.24*self.c['armor'])],[.065,.045,.001],'edge','chest' if k<4 else 'pelvis',9)
  if self.c['name']=='Spitter':
   for sign in [-1,1]:
    self.sphere('BileReservoir',(sign*.24,-.28,.88),(.15,.20,.18),'sac','chest',28,18)
    for k in range(4):self.tube('SacVein',[(sign*.25,-.44+k*.065,.96),(sign*.36,-.40+k*.065,.89),(sign*.29,-.34+k*.065,.76)],[.012,.016,.006],'flesh','chest',7)
   self.sphere('ThroatGland',(0,-.57,.65),(.14,.16,.12),'sac','neck')
  if self.c['name']=='Dreadnought':
   for sign in [-1,1]:
    for k in range(3):
     self.sphere('ShoulderCarapace',(sign*(.18+k*.028),-.29+k*.09,.98),(.20,.15,.09),'chitin','chest',20,12)
    self.tube('CheekTusk',[(sign*.17,-.75,.78),(sign*.25,-.91,.68),(sign*.21,-1.02,.74)],[.053,.034,.001],'tooth','head',10)
 def combine(self):
  bpy.ops.object.select_all(action='DESELECT')
  for ob in self.parts:ob.select_set(True)
  bpy.context.view_layer.objects.active=self.parts[0];bpy.ops.object.join();self.meshobj=bpy.context.object;self.meshobj.name='SK_'+self.c['name']
  mod=self.meshobj.modifiers.new('Creature skin','ARMATURE');mod.object=self.arm;self.meshobj.parent=self.arm
  self.meshobj['asset_stage']='Procedural rigged prototype; requires sculpt/retopology/texturing polish'
  self.meshobj['forward_axis']='Blender -Y; Z up; metres; export FBX -Y forward / Z up'
  self.meshobj['gameplay_caste']=self.c['kind']
 def resetpose(self):
  for p in self.arm.pose.bones:p.location=(0,0,0);p.rotation_euler=(0,0,0);p.scale=(1,1,1)
 def animate(self):
  self.arm.animation_data_create();self.actions=[]
  for title,end in [('Idle',49),('Run',25),('Attack',29),('Death',41),('Pounce',33),('Unfold',37)]:
   action=bpy.data.actions.new('A_'+self.c['name']+'_'+title);action.use_fake_user=True;self.arm.animation_data.action=action
   for frame in range(1,end+1,2):
    self.resetpose();t=(frame-1)/(end-1);a=math.tau*t;pose=self.arm.pose.bones
    if title=='Idle':
     pose['chest'].scale=(1+.025*math.sin(a),1,1+.03*math.sin(a));pose['head'].rotation_euler.x=.035*math.sin(a)
     for i in range(1,6):pose['tail_%02d'%i].rotation_euler.y=.045*math.sin(a+i*.45)
     pose['jaw'].rotation_euler.x=.045*(.5+.5*math.sin(a*2))
    elif title=='Run':
     pose['root'].location.z=.045*self.scale*(1-math.cos(a*2));pose['chest'].rotation_euler.x=.10*math.sin(a*2)
     for side,phase in [('L',0),('R',math.pi)]:
      for typ,offset in [('front',0),('hind',math.pi)]:
       phasea=a+phase+offset;pose[typ+'_upper.'+side].rotation_euler.x=.62*math.sin(phasea);pose[typ+'_lower.'+side].rotation_euler.x=.48*max(0,-math.sin(phasea));pose[typ+'_paw.'+side].rotation_euler.x=-.24*math.sin(phasea)
      pose['aux_upper.'+side].rotation_euler.x=.15*math.sin(a+phase)
     for i in range(1,6):pose['tail_%02d'%i].rotation_euler.x=.055*math.sin(a+i*.7)
    elif title=='Attack':
     wind=math.sin(math.pi*min(t/.4,1)) if t<.4 else 0
     strike=math.sin(math.pi*max(0,min(1,(t-.35)/.45)))
     pose['chest'].rotation_euler.x=-.22*wind+.30*strike;pose['head'].rotation_euler.x=-.10*wind+.25*strike
     pose['jaw'].rotation_euler.x=.55*math.sin(math.pi*t)
     for side,sign in [('L',1),('R',-1)]:
      pose['aux_upper.'+side].rotation_euler.y=sign*(-.45*wind+.7*strike);pose['aux_lower.'+side].rotation_euler.x=-.65*strike
      pose['front_upper.'+side].rotation_euler.x=-.24*wind+.4*strike
     if self.c['name']=='Spitter':pose['neck'].scale=(1+.16*math.sin(math.pi*t),)*3
    elif title=='Death':
     fall=min(1,t/.65);smooth=fall*fall*(3-2*fall);pose['root'].rotation_euler.y=1.12*smooth;pose['root'].location.z=-.28*self.scale*smooth;pose['jaw'].rotation_euler.x=.32*smooth
     for side in ['L','R']:
      for typ in ['front','hind']:pose[typ+'_upper.'+side].rotation_euler.x=.5*smooth;pose[typ+'_lower.'+side].rotation_euler.x=.8*smooth
      pose['aux_upper.'+side].rotation_euler.y=(.6 if side=='L' else -.6)*smooth
     for i in range(1,6):pose['tail_%02d'%i].rotation_euler.x=.18*smooth
    elif title=='Pounce':
     jump=math.sin(math.pi*t)**2;pose['root'].location.z=.55*self.scale*jump;pose['chest'].rotation_euler.x=-.30*math.sin(a);pose['jaw'].rotation_euler.x=.4*jump
     for side in ['L','R']:
      pose['front_upper.'+side].rotation_euler.x=-.8*jump;pose['hind_upper.'+side].rotation_euler.x=.6*jump;pose['hind_lower.'+side].rotation_euler.x=.8*jump
    elif title=='Unfold':
     smooth=t*t*(3-2*t)
     pose['chest'].scale=(.74+.26*smooth,.72+.28*smooth,.65+.35*smooth)
     pose['head'].rotation_euler.x=.25*(1-smooth);pose['jaw'].rotation_euler.x=.48*math.sin(math.pi*t)
     for side,sign in [('L',1),('R',-1)]:
      pose['aux_upper.'+side].scale=(.08+.92*smooth,)*3;pose['aux_upper.'+side].rotation_euler.y=sign*.65*(1-smooth)
     for i in range(1,6):pose['tail_%02d'%i].rotation_euler.x=.19*(1-smooth)
    for p in pose:
     p.keyframe_insert('location',frame=frame,group=p.name);p.keyframe_insert('rotation_euler',frame=frame,group=p.name);p.keyframe_insert('scale',frame=frame,group=p.name)
   self.actions.append((action,end,title))
  self.arm.animation_data.action=None;self.resetpose();bpy.context.scene.frame_set(1)
 def export(self):
  folder=ROOT/self.c['name'];(folder/'Animations').mkdir(parents=True,exist_ok=True)
  scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=49
  self.arm.animation_data.action=None;self.resetpose()
  bpy.ops.object.select_all(action='DESELECT');self.arm.select_set(True);self.meshobj.select_set(True);bpy.context.view_layer.objects.active=self.arm
  common=dict(use_selection=True,axis_forward='-Y',axis_up='Z',global_scale=1,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',add_leaf_bones=False,armature_nodetype='NULL',use_armature_deform_only=True,path_mode='AUTO',use_custom_props=True)
  bpy.ops.export_scene.fbx(filepath=str(folder/('SK_'+self.c['name']+'.fbx')),object_types={'ARMATURE','MESH'},bake_anim=False,**common)
  for action,end,title in self.actions:
   self.arm.animation_data.action=action;scene.frame_end=end;scene.frame_set(1);self.meshobj.select_set(False)
   bpy.ops.export_scene.fbx(filepath=str(folder/'Animations'/(action.name+'.fbx')),object_types={'ARMATURE'},bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1,bake_anim_simplify_factor=0,**common)
  self.arm.animation_data.action=self.actions[0][0];scene.frame_end=49;scene.frame_set(1)
  return folder

def point_at(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def studio(creature):
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
 scene.render.resolution_x=1120;scene.render.resolution_y=1120;scene.render.resolution_percentage=100
 scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.035,.045,.06,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.4
 scene.view_settings.view_transform='AgX'
 s=creature.scale
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.025*s));plane=bpy.context.object;plane.name='STUDIO_Ground';plane.data.materials.append(material('StudioGround',(.018,.022,.025,1),.75))
 for name,loc,power,size,color in [('Key',(3,-4,5),650,4,(1,.77,.57)),('Fill',(-3,-1,2.5),380,4,(.53,.72,1)),('Rim',(0,3,4),850,3,(1,.52,.28))]:
  data=bpy.data.lights.new(name,'AREA');data.energy=power*s*s;data.shape='DISK';data.size=size*s;data.color=color;obj=bpy.data.objects.new('STUDIO_'+name,data);scene.collection.objects.link(obj);obj.location=Vector(loc)*s;point_at(obj,(0,0,.8*s))
 data=bpy.data.cameras.new('CreatureCamera');cam=bpy.data.objects.new('STUDIO_Camera',data);scene.collection.objects.link(cam);cam.location=Vector((2.7,-3.4,2.25))*s;point_at(cam,(0,.05,.89*s));data.type='ORTHO';data.ortho_scale=2.75*s;scene.camera=cam
 return cam

def build(c):
 fresh();creature=Creature(c);creature.skeleton();creature.model();creature.combine();creature.animate();folder=creature.export();cam=studio(creature)
 bpy.context.scene.render.filepath=str(folder/'Preview.png');bpy.ops.wm.save_as_mainfile(filepath=str(folder/(c['name']+'.blend')));bpy.ops.render.render(write_still=True)
 # A second pose demonstrates that the rig deforms, rather than only storing action labels.
 action,end,title=creature.actions[2];creature.arm.animation_data.action=action;bpy.context.scene.frame_set(15);bpy.context.scene.render.filepath=str(folder/'AttackPreview.png');bpy.ops.render.render(write_still=True)
 creature.arm.animation_data.action=creature.actions[0][0];bpy.context.scene.frame_set(1)
 bpy.ops.wm.save_as_mainfile(filepath=str(folder/(c['name']+'.blend')))
 deps=bpy.context.evaluated_depsgraph_get();evaluated=creature.meshobj.evaluated_get(deps)
 mesh=creature.meshobj.data;mesh.calc_loop_triangles()
 metadata=dict(name=c['name'],role=c['kind'],stage='rigged procedural prototype',units='metres in Blender; FBX carries unit conversion to centimetres',forward='-Y in Blender; FBX -Y forward / Z up',scale=c['scale'],vertices=len(mesh.vertices),triangles=len(mesh.loop_triangles),bones=len(creature.arm.data.bones),dimensions_metres=list(evaluated.dimensions),fps=FPS,animations=[dict(name=a.name,frames=[1,end],duration_seconds=(end-1)/FPS,loop=title in ['Idle','Run'],root_motion=False) for a,end,title in creature.actions],materials=[m.name for m in mesh.materials],limitations=['Prototype geometry contains intersecting separately authored surfaces; requires retopology/sculpt refinement for final closeups.','Procedural Blender material bump is not baked into FBX; base material colours are exported.','No UV texture bake, groom, LODs, collision/Physics Asset or Unreal animation blueprint yet.','Locomotion is an in-place authored cycle without foot IK; contact polish remains.','Unfold is a pose/scale reveal, not a complete small-to-large topology-changing transformation.','No dismemberment section setup yet.'])
 (folder/'asset.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
 print('CREATURE_COMPLETE',c['name'],metadata['triangles'],flush=True)
 return metadata

if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 parser=argparse.ArgumentParser();parser.add_argument('--only');opts=parser.parse_args(args)
 ROOT.mkdir(parents=True,exist_ok=True)
 for config in CONFIGS:
  if not opts.only or opts.only==config['name']:build(config)
