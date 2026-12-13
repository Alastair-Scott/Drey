"""Surface and groom study on the rebuilt anatomy. Keeps the clay source intact."""
from pathlib import Path
import sys, math, random, json
import bpy, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));import build_anatomy as anatomy
sys.path.insert(0,str(HERE.parent/'Refined'))
import groom
ROOT=HERE.parents[2];DEST=ROOT/'Assets/Creatures/NibblerAnatomy';OUT=DEST/'Previews';TEXTURES=ROOT/'Assets/Creatures/NibblerV2/Textures'


def shader(name,color,roughness=.5):
    mat=anatomy.material(name,color,roughness);mat.diffuse_color=(*color,1);mat.use_fake_user=True
    return mat


def node(mat,kind,**values):
    n=mat.node_tree.nodes.new(kind)
    for key,value in values.items():n.inputs[key].default_value=value
    return n


def tissue_material():
    mat=shader('SOURCE_AnatomicalMuscle',(.16,.018,.025),.63);nodes=mat.node_tree.nodes;links=mat.node_tree.links;bs=nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.20;bs.inputs['Subsurface Weight'].default_value=.035;bs.inputs['Subsurface Radius'].default_value=(.6,.22,.15)
    coords=node(mat,'ShaderNodeTexCoord');attr=node(mat,'ShaderNodeAttribute');attr.attribute_name='MuscleFlow'
    tex=node(mat,'ShaderNodeTexImage');tex.image=bpy.data.images.load(str(TEXTURES/'T_Muscle_Source.png'));tex.projection='FLAT'
    links.new(attr.outputs['Vector'],tex.inputs['Vector'])
    tint=node(mat,'ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=(.72,.42,.46,1);links.new(tex.outputs['Color'],tint.inputs[1])
    coat=node(mat,'ShaderNodeAttribute');coat.attribute_name='SurvivingCoat'
    under=node(mat,'ShaderNodeTexImage');under.image=bpy.data.images.load(str(TEXTURES/'T_Undercoat_Source.png'));under.projection='BOX';under.projection_blend=.4
    cm=node(mat,'ShaderNodeVectorMath');cm.operation='SCALE';cm.inputs['Scale'].default_value=5;links.new(coords.outputs['Object'],cm.inputs[0]);links.new(cm.outputs[0],under.inputs['Vector'])
    mix=node(mat,'ShaderNodeMixRGB');links.new(coat.outputs['Fac'],mix.inputs[0]);links.new(tint.outputs[0],mix.inputs[1]);links.new(under.outputs['Color'],mix.inputs[2]);cream=node(mat,'ShaderNodeAttribute');cream.attribute_name='MuzzleCream';cmix=node(mat,'ShaderNodeMixRGB');cmix.inputs[2].default_value=(.29,.205,.125,1);links.new(cream.outputs['Fac'],cmix.inputs[0]);links.new(mix.outputs[0],cmix.inputs[1]);links.new(cmix.outputs[0],bs.inputs['Base Color'])
    bump=node(mat,'ShaderNodeBump',Strength=.27,Distance=.0012);links.new(tex.outputs['Color'],bump.inputs['Height'])
    fine=node(mat,'ShaderNodeTexNoise',Scale=640,Detail=3);links.new(coords.outputs['Object'],fine.inputs['Vector'])
    micro=node(mat,'ShaderNodeBump',Strength=.13,Distance=.00025);links.new(fine.outputs['Fac'],micro.inputs['Height']);links.new(bump.outputs['Normal'],micro.inputs['Normal']);links.new(micro.outputs[0],bs.inputs['Normal'])
    return mat


def keratin_material():
    mat=shader('SOURCE_LayeredKeratin',(.12,.025,.031),.67);links=mat.node_tree.links;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Coat Weight'].default_value=0;bs.inputs['Specular IOR Level'].default_value=.24
    tex=node(mat,'ShaderNodeTexImage');tex.image=bpy.data.images.load(str(TEXTURES/'T_Keratin_Source.png'));tex.projection='BOX';tex.projection_blend=.25
    coord=node(mat,'ShaderNodeTexCoord');scale=node(mat,'ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=5
    links.new(coord.outputs['Object'],scale.inputs[0]);links.new(scale.outputs[0],tex.inputs['Vector'])
    mix=node(mat,'ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(.70,.57,.58,1);links.new(tex.outputs['Color'],mix.inputs[1]);links.new(mix.outputs[0],bs.inputs['Base Color'])
    bump=node(mat,'ShaderNodeBump',Strength=.42,Distance=.0024);links.new(tex.outputs['Color'],bump.inputs['Height']);links.new(bump.outputs[0],bs.inputs['Normal'])
    return mat


def surface_bvh(obj):
    return BVHTree.FromPolygons([v.co for v in obj.data.vertices],[tuple(p.vertices) for p in obj.data.polygons])


def sculpt_relief(body):
    """Displace the existing surface by a few millimetres along anatomical fibre fields."""
    mesh=body.data;p=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',p);p=p.reshape(-1,3)
    n=np.empty_like(p);mesh.vertices.foreach_get('normal',n.ravel());disp=np.zeros(len(p));flow=np.column_stack([np.arctan2(p[:,2]-.53,p[:,0])/math.tau*7,p[:,1]*1.8,np.zeros(len(p))])
    head=p[:,1]<-.50;flow[head]=np.column_stack([p[:,0]*18,p[:,1]*2,np.zeros(len(p))])[head]
    # Low oblique abdominal relief is continuous with the thorax.
    flank=np.exp(-((p[:,1]-.05)/.27)**6)*np.exp(-((p[:,2]-.52)/.145)**6)*np.clip((np.abs(p[:,0])-.045)/.055,0,1)
    disp+=flank*(.003*np.sin(p[:,1]*39+p[:,2]*17)+.001*np.sin(p[:,1]*91-p[:,2]*25))
    chains=[]
    for sign in [-1,1]:
        chains.extend([((sign*.13,-.295,.54),(sign*.18,-.305,.285),.055),((sign*.18,-.305,.285),(sign*.185,-.41,.065),.034),
                       ((sign*.115,.33,.50),(sign*.19,.16,.275),.071),((sign*.19,.16,.275),(sign*.19,.43,.135),.036),
                       ((sign*.19,.43,.135),(sign*.18,.28,.03),.028)])
    best=np.full(len(p),1e3)
    for a,b,r in chains:
        a=np.array(a);axis=np.array(b)-a;length=np.linalg.norm(axis);d=axis/length;t=((p-a)@d)/length
        radial=p-a-np.clip(t,0,1)[:,None]*axis;dist=np.linalg.norm(radial,axis=1);u=np.cross(d,[1,0,0]);u/=np.linalg.norm(u);v=np.cross(d,u)
        theta=np.arctan2(radial@v,radial@u);mask=np.sin(np.clip(t,0,1)*math.pi)**2*np.exp(-((dist-r)/r)**4)
        disp+=mask*(.0028*np.cos(theta*3-t*2)+.0011*np.sin(theta*7+t*3.1))
        score=dist+np.maximum(-t,0)*length+np.maximum(t-1,0)*length
        selected=(score<best)&(score<r*1.7);best[selected]=score[selected]
        # Narrow transverse texture repetition, broad axial fibres.
        flow[selected]=np.column_stack([theta/math.tau*7,t*.9,np.zeros(len(p))])[selected]
    mesh.vertices.foreach_set('co',(p+n*disp[:,None]).ravel());mesh.update()
    attr=mesh.attributes.new('MuscleFlow','FLOAT_VECTOR','POINT');attr.data.foreach_set('vector',flow.astype(np.float32).ravel())
    coat=mesh.attributes.new('SurvivingCoat','FLOAT','POINT');coat.data.foreach_set('value',np.asarray([min(.94,fur_mask(v.co,v.normal)*1.2) for v in mesh.vertices],dtype=np.float32))
    cream=mesh.attributes.new('MuzzleCream','FLOAT','POINT');cream.data.foreach_set('value',np.asarray([smooth((-.84-v.co.y)/.05)*smooth((.71-v.co.z)/.025) if v.co.y<-.8 else 0 for v in mesh.vertices],dtype=np.float32))


def embedded_ribbon(name,controls,widths,height,mat,bvh=None,keel=.75):
    """A shallow closed plate: margins enter the skin, the central keel catches light."""
    centers=[anatomy.catmull(controls,j/40) for j in range(41)];vertices=[];faces=[];sides=12
    for j,center in enumerate(centers):
        t=j/40;w=anatomy.catmull([(x,0,0) for x in widths],t).x
        tangent=(centers[min(j+1,40)]-centers[max(0,j-1)]).normalized()
        if bvh:
            hit,normal,_,_=bvh.find_nearest(center)
            if hit is not None:center=hit
            else:normal=V((0,0,1))
        else:normal=V((1 if center.x>0 else -1,0,.3)).normalized()
        normal=(normal-tangent*normal.dot(tangent)).normalized();across=tangent.cross(normal).normalized()
        for k in range(sides):
            angle=math.tau*k/sides;x=math.cos(angle);z=math.sin(angle)
            thickness=(height*(max(0,z)**keel)-.002*max(0,-z))*max(.25,math.sin(math.pi*t)**.5)
            flute=1+.12*math.cos(x*math.pi*5+t*2.4)+.05*math.sin(t*79+x*11)
            lateral=w*x*(1-.045*abs(x)**5*math.sin(t*37+1.4)**8)
            base=center+across*lateral
            if bvh:
                hit,_,_,_=bvh.find_nearest(base)
                if hit is not None:base=hit
            vertices.append(base+normal*thickness*flute)
    for j in range(40):
        for k in range(sides):
            i=j*sides+k;q=j*sides+(k+1)%sides;faces.append((i,q,q+sides,i+sides))
    faces.extend([tuple(reversed(range(sides))),tuple(40*sides+k for k in range(sides))])
    return anatomy.mesh_object(name,vertices,faces,mat,False)


def armour(body,keratin,bone):
    bvh=surface_bvh(body)
    # Reference's ribs sweep from the dorsal thorax down and slightly forward into the sternum.
    for sign in [-1,1]:
        for i in range(7):
            y=-.205+i*.057
            centers=[(sign*.030,y,.698-i*.010),(sign*.104,y-.004,.649-i*.010),(sign*.135,y-.015,.551-i*.008),(sign*.108,y-.040,.448+i*.003),(sign*.045,y-.064,.407+i*.006)]
            embedded_ribbon('Embedded costal ridge',centers,[.002,.008,.010,.007,.001],.008,keratin,bvh)
        # Thin scapular shields follow the shoulder rather than covering it with a circular cuff.
        embedded_ribbon('Scapular blade',[(sign*.065,-.12,.682),(sign*.119,-.19,.635),(sign*.153,-.255,.566),(sign*.151,-.30,.499)],[.002,.023,.030,.002],.013,keratin,bvh)
        # Zygomatic ridge climbs into the orbital rim, leaving the jaw silhouette intact.
        embedded_ribbon('Zygomatic arch',[(sign*.047,-.855,.655),(sign*.079,-.779,.671),(sign*.093,-.706,.674),(sign*.083,-.631,.643)],[.002,.007,.009,.001],.004,keratin,bvh)
        embedded_ribbon('Orbital brow',[(sign*.055,-.811,.716),(sign*.080,-.759,.728),(sign*.086,-.701,.732),(sign*.067,-.654,.742)],[.001,.010,.013,.001],.010,keratin,bvh)
        for i in range(3):
            x=sign*(.009+i*.021)
            for layer in range(3):
                y=-.909+layer*.074+i*.016
                embedded_ribbon('Overlapping frontal scale',[(x*.65,y,.73),(x*.90,y+.035,.76),(x,y+.072,.79),(x*.95,y+.104,.80)],[.001,.013,.016,.0007],.008+layer*.002,keratin,bvh)
        # Surface plates follow the scythe curve. The actual blade retains the clay study's outline.
        for obj in [o for o in bpy.data.objects if o.name.startswith('Scythe') and o.type=='MESH']:
            if obj.location.x!=0:pass
        for i in range(3):
            y=-.505-i*.046;z=.433-i*.042
            embedded_ribbon('Scythe proximal lamina',[(sign*.34,y+.017,z+.012),(sign*.374,y-.023,z-.003),(sign*.376,y-.060,z-.030)],[.001,.037-i*.003,.001],.013,keratin,None)
    # Low swept dorsal plates, largest at the shoulders and tapering toward the pelvis.
    for i in range(10):
        y=-.42+i*.085
        hit,n,_,_=bvh.find_nearest(V((0,y,.76)))
        if hit is None:continue
        z=hit.z
        anatomy.sweep('Dorsal keratin hook',[(0,y,z-.007),(0,y+.023,z+.017),(0,y+.064,z+.035),(0,y+.100,z+.026)],[(.022,.010),(.025,.011),(.012,.005),(.0005,.0005)],keratin,False,rings=24,sides=16)


def face_and_paws(body,keratin,bone):
    bvh=surface_bvh(body);wet=shader('SOURCE_OralTissue',(.105,.008,.018),.30);nose=shader('SOURCE_NoseLeather',(.055,.018,.014),.53)
    pupil=shader('M_Pupil',(.001,.0008,.0006),.12);iris=shader('SOURCE_Iris',(.15,.075,.020),.28)
    # Assign the inside of the real cavity its own material, retaining one continuous mesh.
    body.data.materials.append(wet);oral_index=len(body.data.materials)-1
    for p in body.data.polygons:
        c=p.center;n=p.normal
        if -.938<c.y<-.691 and .495<c.z<.665:
            if (n.z>.22 and c.z<.61) or (n.z<-.22 and c.z>.60) or (n.y<-.45 and c.y>-.74):p.material_index=oral_index
    # Place a low tongue onto the actual oral floor, anchored at its rear.
    anatomy.sweep('Tongue',[(0,-.735,.588),(0,-.785,.557),(0,-.830,.531),(0,-.862,.515)],[(.018,.007),(.024,.007),(.021,.006),(.010,.003)],wet,False,rings=32,sides=24)
    for obj in list(bpy.data.objects):
        if obj.name.startswith('Eye') and obj.type=='MESH':
            obj.data.materials.clear();obj.data.materials.append(pupil)
        if obj.name.startswith(('Maxillary tooth','Lower tooth')):
            obj.data.materials.clear();obj.data.materials.append(bone)
        if obj.name.startswith('Scythe'):
            obj.data.materials.clear();obj.data.materials.append(keratin)
    for sign in [-1,1]:
        # Iris faces laterally and slightly forwards, enclosed by a continuous lid rim.
        center=V((sign*.077,-.736,.700));out=V((sign*.91,-.40,.04)).normalized()
        eyeball=anatomy.ellipsoid('Amber iris',center+out*.014,(.009,.009,.009),iris,False)
        anatomy.ellipsoid('Black pupil',center+out*.020,(.006,.006,.006),pupil,False)
        rim=[]
        for j in range(49):
            a=math.tau*j/48;rim.append((sign*(.086+.004*math.cos(a)),-.736+.023*math.cos(a),.700+.015*math.sin(a)))
        anatomy.sweep('Eyelid rim',rim,[(.002,.002)]*len(rim),nose,False,rings=64,sides=10)
        # Additional shorter side teeth sit in the floor and roof, not below the skin.
        for i,y in enumerate([-.852,-.820,-.788]):
            floor=bvh.ray_cast(V((sign*.026,y,.610)),V((0,0,-1)),.18)[0]
            if floor:
                h=.014-i*.002
                anatomy.sweep('Mandibular side tooth',[floor-V((0,0,.002)),floor+V((sign*.001,-.002,h*.6)),floor+V((0,-.005,h))],[(.004,.005),(.003,.003),(.0005,.0005)],bone,False,rings=12,sides=12)
        for chain,count,x,y in [('Front',4,sign*.185,-.465),('Hind',5,sign*.18,.263)]:
            for i in range(count):
                offset=(i-(count-1)/2)*.013;front=y-(.035 if chain=='Front' else .045)
                start=V((x+offset*1.12,front-.032,.018))
                anatomy.sweep('Curved claw',[start,start+V((offset*.05,-.013,.007)),start+V((offset*.08,-.025,-.001)),start+V((offset*.10,-.029,-.010))],[(.005,.005),(.0045,.005),(.0025,.003),(.0005,.0005)],keratin,False,rings=16,sides=12)
    # Small, soft triangular nose with two real nostril depressions.
    nasal=anatomy.ellipsoid('Nose pad',(0,-.950,.657),(.022,.012,.014),nose,False)
    for v in nasal.data.vertices:
        if v.co.z<0:v.co.x*=.65
    for sign in [-1,1]:
        cutter=anatomy.ellipsoid('Nostril cutter',(sign*.011,-.959,.658),(.004,.005,.003),nose,False);anatomy.cut(nasal,cutter,'Nostril')
    return wet,nose


def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)


def fur_mask(p,n):
    from mathutils.noise import noise
    x,y,z=p
    if z<.055 or y>.48:return 0
    variation=noise(V((x*40,y*40,z*40)))*.026+noise(V((x*109,y*109,z*109)))*.008
    z+=variation
    if y<-.67:
        return smooth((z-.642)/.032)*(.40+.60*smooth((-.80-y)/.07))
    neck=smooth((z-.672)/.052)*smooth((-.38-y)/.18)
    back=smooth((z-.584)/.055)*smooth((.16-abs(x))/.06)
    hip=smooth((y-.17)/.07)*smooth((.49-y)/.05)*smooth((z-.438)/.080)
    ground=.05 if z>.27 else .025
    return max(ground,neck,back,hip)


def fur_palette():
    palette=[groom.hair_material('GROOM_Cinnamon',(.075,.015,.003)),groom.hair_material('GROOM_Copper',(.14,.036,.006)),groom.hair_material('GROOM_Chestnut',(.030,.006,.002)),groom.hair_material('GROOM_MuzzleCream',(.30,.22,.135))]
    for mat in palette:
        hair=mat.node_tree.nodes.get('Principled Hair BSDF');hair.inputs['Roughness'].default_value=.62;hair.inputs['Radial Roughness'].default_value=.65
        attr=mat.node_tree.nodes.new('ShaderNodeAttribute');attr.attribute_name='groom_color';mat.node_tree.links.new(attr.outputs['Color'],hair.inputs['Color'])
    return palette


def body_fur(body,palette):
    rng=random.Random(821394);mesh=body.data;mesh.calc_loop_triangles();tris=mesh.loop_triangles
    areas=np.cumsum([t.area for t in tris]);paths=[];colors=[];root_uv=[]
    for _ in range(650000):
        tri=tris[min(int(np.searchsorted(areas,rng.random()*areas[-1])),len(tris)-1)]
        r=math.sqrt(rng.random());s=rng.random();b=[1-r,r*(1-s),r*s];p=sum((mesh.vertices[i].co*f for i,f in zip(tri.vertices,b)),V((0,0,0)));n=tri.normal.normalized()
        if rng.random()>fur_mask(p,n):continue
        # Ears are groomed independently, and oral normals must never emit fur.
        if p.z>.77 or (p.y<-.69 and p.z<.65):continue
        if p.y<-.69 and n.y>.7:continue
        tangent=V((0,1,.20));tangent=(tangent-n*tangent.dot(n)).normalized()
        if tangent.length<.1:tangent=V((1,0,0))
        side=tangent.cross(n);length=rng.uniform(.017,.039)
        if p.y<-.67:length=rng.uniform(.004,.009)
        elif p.y<-.40:length*=.65
        if rng.random()<.035:length*=1.8
        wobble=rng.uniform(-1,1);path=[]
        for t in [0,.25,.5,.75,1]:
            path.append(p+n*(.0002+length*(.22*t+.34*t*t))+tangent*length*.80*t+side*(math.sin(t*6+wobble)*length*.055*t))
        cream=p.y<-.847 and p.z<.711;colors.append(3 if cream else rng.choices([0,1,2],[.5,.32,.18])[0]);paths.append(path);root_uv.append((rng.random(),rng.random()))
    obj=groom.make_curves('GROOM_Mutant_Body',paths,root_uv,palette,colors);obj['study']='New anatomy, static groom; binding follows in rig pass.'
    radius=np.tile(np.array([.000045,.000038,.000027,.000014,.0000015],dtype=np.float32),len(paths)).reshape(-1,5)
    radius*=np.asarray([1.4 if i%8==0 else .75 for i in range(len(paths))],dtype=np.float32)[:,None];obj.data.attributes['radius'].data.foreach_set('value',radius.ravel())
    return obj


def tail_fur(palette):
    rng=random.Random(124795);controls=[(0,.425,.47),(0,.58,.52),(0,.73,.72),(0,.83,.96),(0,.99,1.20),(0,1.20,1.31),(0,1.40,1.22),(0,1.48,1.04),(0,1.44,.88)]
    radii=[.037,.034,.03,.027,.024,.021,.017,.008,.001];paths=[];colors=[];uv=[]
    for _ in range(115000):
        t=rng.uniform(.025,1.0);p=anatomy.catmull(controls,t);d=(anatomy.catmull(controls,min(1,t+.002))-anatomy.catmull(controls,max(0,t-.002))).normalized();u=V((1,0,0));v=d.cross(u).normalized();a=rng.random()*math.tau;n=(u*math.cos(a)+v*math.sin(a)).normalized();rad=anatomy.catmull([(x,0,0) for x in radii],t).x
        root=p+n*rad;envelope=max(.32,math.sin(math.pi*t)**.30)
        clump=.78+.22*math.sin(a*13+t*42)+.12*math.sin(a*29-t*37)
        length=rng.uniform(.085,.165)*envelope*clump
        guard=rng.random()<.14
        if guard:length*=1.25
        if t<.14:length*=.45+t*3.5
        direction=(n*.82+d*.72+V((0,0,-.16))).normalized();side=direction.cross(n);wave=math.sin(a*13+t*43)*2+math.sin(a*7-t*39);path=[]
        for q in [0,.25,.5,.75,1]:
            path.append(root+direction*length*q+d*length*.22*q*q+V((0,0,-length*.22*q*q))+side*length*.095*math.sin(q*9+wave)*q)
        paths.append(path);colors.append(rng.choices([0,1,2],[.50,.35,.15])[0]);uv.append((a/math.tau,t))
    obj=groom.make_curves('GROOM_Mutant_Tail',paths,uv,palette,colors)
    radius=np.tile(np.array([.000055,.000047,.000034,.000018,.0000015],dtype=np.float32),len(paths));obj.data.attributes['radius'].data.foreach_set('value',radius)
    return obj


def ear_fur(palette):
    rng=random.Random(75284);objects=[]
    for sign,side in [(1,'L'),(-1,'R')]:
        paths=[];uv=[];colors=[]
        for _ in range(5600):
            t=rng.random();p=anatomy.catmull([(sign*.057,-.60,.724),(sign*.070,-.588,.790),(sign*.079,-.564,.850),(sign*.083,-.535,.908)],t)
            w=anatomy.catmull([(.024,.016,0),(.037,.014,0),(.027,.009,0),(.0008,.001,0)],t);a=rng.random()*math.tau;u=V((.75,sign*.66,0));v=V((-sign*.66,.75,0));p+=u*w.x*math.cos(a)+v*w.y*math.sin(a)
            length=rng.uniform(.008,.018)+.043*t*t;direction=V((sign*.08,.35,1)).normalized();normal=(u*math.cos(a)+v*math.sin(a)).normalized()
            paths.append([p+direction*length*q+normal*length*.24*q*q for q in [0,.25,.5,.75,1]]);colors.append(rng.choice([0,0,1,2]));uv.append((a/math.tau,t))
        obj=groom.make_curves('GROOM_Mutant_Ear_'+side,paths,uv,palette,colors);objects.append(obj)
    return objects


def whiskers(palette):
    rng=random.Random(393);paths=[];uv=[];colors=[]
    for sign in [-1,1]:
        for i in range(19):
            root=V((sign*rng.uniform(.023,.040),rng.uniform(-.922,-.862),rng.uniform(.660,.681)));length=rng.uniform(.055,.115);d=V((sign*.90,-.22,rng.uniform(-.20,.30))).normalized()
            paths.append([root+d*length*t+V((0,length*.3*t*t,-length*.15*t*t)) for t in [0,.25,.5,.75,1]]);uv.append((0,0));colors.append(3)
    return groom.make_curves('GROOM_Mutant_Whiskers',paths,uv,palette,colors)


def render():
    camera=bpy.context.scene.camera;scene=bpy.context.scene;scene.cycles.samples=144;scene.render.resolution_x=1800;scene.render.resolution_y=1350
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='HIP';prefs.get_devices()
    for device in prefs.devices:device.use='7900 XTX' in device.name
    scene.cycles.device='GPU'
    shots=[('sculpt-threequarter',(4,-3,1.65),(0,.20,.70),2.75),('sculpt-side',(4,.25,.80),(0,.25,.72),2.95),('sculpt-head',(2,-3,1.10),(0,-.73,.70),.86),('sculpt-front',(0,-4,.72),(0,0,.72),2.15)]
    for label,location,target,scale in shots:
        camera.location=location;camera.data.ortho_scale=scale;anatomy.aim(camera,target);scene.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True);print('SCULPT_RENDERED',label,flush=True)
    camera.location=(4,-3,1.65);camera.data.ortho_scale=2.75;anatomy.aim(camera,(0,.20,.70));scene.cycles.device='CPU'


def build():
    bpy.ops.wm.open_mainfile(filepath=str(DEST/'NibblerAnatomy.blend'));body=bpy.data.objects['Nibbler_Mutant_Continuous_Anatomy'];envelope=bpy.data.objects['Tail_Fur_Envelope_GUIDE'];envelope.hide_render=True;envelope.hide_set(True)
    # Bake the tiny clay floor offset into all geometry before constructing aligned detail.
    for obj in list(bpy.data.objects):
        if obj.type=='MESH' and not obj.name.startswith('STUDIO_'):
            bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    body.data.materials.clear();tissue=tissue_material();body.data.materials.append(tissue)
    sculpt_relief(body);keratin=keratin_material();bone=shader('SOURCE_OldIvory',(.38,.255,.145),.42)
    armour(body,keratin,bone);face_and_paws(body,keratin,bone)
    palette=fur_palette();hairs=[body_fur(body,palette),tail_fur(palette),*ear_fur(palette),whiskers(palette)]
    for obj in bpy.data.objects:
        if obj.name.startswith('STUDIO_') or obj.type not in {'MESH','CURVES'}:continue
        if obj.type=='MESH':
            for vert in obj.data.vertices:
                world=obj.matrix_world@vert.co
                if world.y<-.60:world.y=-.60+(world.y+.60)*.86;vert.co=obj.matrix_world.inverted()@world
        else:
            a=np.empty(len(obj.data.points)*3,dtype=np.float32);obj.data.attributes['position'].data.foreach_get('vector',a);a=a.reshape(-1,3);mask=a[:,1]<-.60;a[mask,1]=-.60+(a[mask,1]+.60)*.86;obj.data.attributes['position'].data.foreach_set('vector',a.ravel())
    report={'stage':'surface and fur study; static only; not yet integrated into rigged UE asset','body_vertices':len(body.data.vertices),'grooms':{o.name:len(o.data.curves) for o in hairs},'references':['04-mutated.png','06-mutated-turnaround.png']}
    (DEST/'sculpt_manifest.json').write_text(json.dumps(report,indent=2));print('SCULPT_BUILT',json.dumps(report),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'NibblerSculpt.blend'));render();bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'NibblerSculpt.blend'))

if __name__=='__main__':build()
