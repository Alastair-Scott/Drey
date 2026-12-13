"""Build the Nibbler anatomy study. Continuous forms first; no fur or surface ornament."""
from pathlib import Path
import math, json
import bpy, bmesh
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[3]
DEST=ROOT/'Assets/Creatures/NibblerAnatomy'
OUT=DEST/'Previews'
REF=ROOT/'Assets/ConceptReferences/SquirrelMutationStudy'
PARTS=[]


def material(name,color,roughness=.8):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(*color,1)
    bsdf.inputs['Roughness'].default_value=roughness
    bsdf.inputs['Specular IOR Level'].default_value=.25
    return mat


def mesh_object(name,vertices,faces,mat,body=True):
    data=bpy.data.meshes.new(name);data.from_pydata(vertices,[],faces);data.update()
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
    for p in data.polygons:p.use_smooth=True
    if body:PARTS.append(obj)
    return obj


def ellipsoid(name,center,radii,mat,body=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=center)
    obj=bpy.context.object;obj.name=name;obj.scale=radii
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:p.use_smooth=True
    if body:PARTS.append(obj)
    return obj


def catmull(values,t):
    f=t*(len(values)-1);i=min(int(f),len(values)-2);u=f-i
    a,b,c,d=[V(values[max(0,min(len(values)-1,k))]) for k in [i-1,i,i+1,i+2]]
    return .5*(2*b+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u)


def sweep(name,controls,radii,mat,body=True,rings=32,sides=28,width_axis=(1,0,0)):
    points=[catmull(controls,j/rings) for j in range(rings+1)]
    sizes=[catmull([(x,y,0) for x,y in radii],j/rings) for j in range(rings+1)]
    vertices=[];faces=[]
    for j,(p,r) in enumerate(zip(points,sizes)):
        tangent=(points[min(j+1,rings)]-points[max(0,j-1)]).normalized()
        u=V(width_axis);u=(u-tangent*u.dot(tangent)).normalized()
        if u.length<.01:u=tangent.cross(V((0,0,1))).normalized()
        v=tangent.cross(u).normalized()
        for k in range(sides):
            a=math.tau*k/sides
            vertices.append(p+u*max(.0005,r.x)*math.cos(a)+v*max(.0005,r.y)*math.sin(a))
    for j in range(rings):
        for k in range(sides):
            i=j*sides+k;n=j*sides+(k+1)%sides
            faces.append((i,n,n+sides,i+sides))
    faces.extend([tuple(reversed(range(sides))),tuple(rings*sides+k for k in range(sides))])
    return mesh_object(name,vertices,faces,mat,body)


def head_envelope(mat):
    """Loft a tapered muzzle and rising chin without a separate cheek wall."""
    # Y, half width, dorsal height, ventral height, rearward shift at the chin.
    sections=[(-.955,.004,.661,.505,.035),(-.925,.025,.683,.480,.030),
              (-.875,.043,.701,.477,.015),(-.815,.059,.728,.489,.005),
              (-.748,.081,.757,.520,0),(-.680,.094,.768,.551,0),
              (-.602,.083,.747,.565,0),(-.518,.065,.710,.555,0),
              (-.455,.061,.677,.533,0)]
    vertices=[];faces=[];rings=80;sides=64
    for j in range(rings+1):
        a=catmull([(y,w,top) for y,w,top,bottom,shift in sections],j/rings)
        b=catmull([(bottom,shift,0) for y,w,top,bottom,shift in sections],j/rings)
        center=(a.z+b.x)*.5;rz=(a.z-b.x)*.5
        for k in range(sides):
            angle=math.tau*k/sides;v=math.sin(angle)
            # The lower muzzle retreats slightly, giving an overbite rather than a flat nose plane.
            vertices.append((a.y*math.cos(angle),a.x+b.y*max(0,-v),center+rz*v))
    for j in range(rings):
        for k in range(sides):
            i=j*sides+k;n=j*sides+(k+1)%sides;faces.append((i,n,n+sides,i+sides))
    faces.extend([tuple(reversed(range(sides))),tuple(rings*sides+k for k in range(sides))])
    return mesh_object('Tapered skull and integrated mandible',vertices,faces,mat)


def remove_voxel_specks(obj):
    """Record and remove only sub-millimetre remesh debris, preserving meaningful anatomy."""
    bm=bmesh.new();bm.from_mesh(obj.data);remaining=set(bm.verts);removed=[]
    while remaining:
        stack=[remaining.pop()];component=[]
        while stack:
            v=stack.pop();component.append(v)
            for e in v.link_edges:
                n=e.other_vert(v)
                if n in remaining:remaining.remove(n);stack.append(n)
        if len(component)<32:
            lo=[min(v.co[i] for v in component) for i in range(3)]
            hi=[max(v.co[i] for v in component) for i in range(3)]
            extent=max(b-a for a,b in zip(lo,hi))
            if extent<.003:
                removed.append({'vertices':len(component),'bounds_min':lo,'bounds_max':hi})
                bmesh.ops.delete(bm,geom=component,context='VERTS')
    bm.to_mesh(obj.data);bm.free()
    obj['remesh_debris_removed']=json.dumps(removed)
    return removed


def unite_body(mat):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in PARTS:obj.select_set(True)
    bpy.context.view_layer.objects.active=PARTS[0];bpy.ops.object.join()
    obj=bpy.context.object;obj.name='Nibbler_Mutant_Continuous_Anatomy'
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    mod=obj.modifiers.new('Fuse anatomical masses','REMESH');mod.mode='VOXEL';mod.voxel_size=.003
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mod=obj.modifiers.new('Blend anatomical transitions','SMOOTH');mod.factor=.48;mod.iterations=6
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:p.use_smooth=True
    return obj


def cut(obj,cutter,name):
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new(name,'BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear()
    scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.render.fps=24
    clay=material('Clay',(.19,.20,.21));dark=material('Clay eye',(.025,.025,.025))
    enamel=material('Clay teeth',(.27,.27,.26));guide=material('Tail fur envelope guide',(.115,.125,.135))
    # A deep thorax, tucked waist and compact pelvis define the reference's silhouette.
    torso=[(0,-.59,.635),(0,-.46,.605),(0,-.28,.545),(0,-.08,.525),(0,.12,.51),(0,.29,.50),(0,.43,.485),(0,.49,.47)]
    sizes=[(.043,.050),(.090,.122),(.141,.177),(.123,.155),(.083,.090),(.110,.125),(.091,.105),(.041,.060)]
    sweep('Thorax waist and pelvis',torso,sizes,clay,rings=64,sides=48)
    # One full head envelope contains the oral cavity, chin and cheek walls.
    head_envelope(clay)
    ellipsoid('Nasal tip',(0,-.942,.657),(.024,.017,.016),clay)
    for sign in [-1,1]:
        # Long forelegs carry the thorax; knees and hocks articulate the hind limbs.
        sweep('Foreleg',[(sign*.085,-.285,.580),(sign*.125,-.295,.535),(sign*.165,-.29,.435),(sign*.18,-.305,.285),(sign*.185,-.355,.16),(sign*.185,-.41,.065),(sign*.185,-.45,.033)],
              [(.045,.052),(.056,.069),(.046,.057),(.043,.045),(.029,.031),(.023,.025),(.027,.026)],clay,rings=42)
        sweep('Scapular transition',[(sign*.060,-.12,.62),(sign*.112,-.22,.590),(sign*.135,-.295,.535)],[(.025,.030),(.045,.075),(.049,.066)],clay,rings=28)
        sweep('Hind thigh',[(sign*.020,.325,.515),(sign*.100,.335,.50),(sign*.16,.29,.40),(sign*.19,.16,.275)],[(.045,.055),(.066,.080),(.066,.078),(.048,.052)],clay,rings=28)
        sweep('Hind shin',[(sign*.19,.16,.275),(sign*.195,.30,.22),(sign*.19,.43,.135)],[(.045,.049),(.034,.037),(.024,.025)],clay,rings=24)
        sweep('Metatarsus',[(sign*.19,.43,.135),(sign*.185,.37,.070),(sign*.18,.28,.030)],[(.023,.025),(.022,.024),(.030,.029)],clay,rings=20)
        ellipsoid('Knee union',(sign*.19,.16,.275),(.050,.050,.047),clay)
        ellipsoid('Hock union',(sign*.19,.43,.135),(.028,.030,.031),clay)
        for chain,count,x,y in [('Front',4,sign*.185,-.465),('Hind',5,sign*.18,.263)]:
            ellipsoid(chain+' palm',(x,y,.026),(.032 if chain=='Front' else .038,.047 if chain=='Front' else .059,.020),clay)
            for i in range(count):
                offset=(i-(count-1)/2)*.013;front=y-(.035 if chain=='Front' else .045)
                sweep('Digit',[(x+offset*.7,front+.012,.027),(x+offset,front-.012,.021),(x+offset*1.12,front-.038,.015)],[(.009,.009),(.007,.007),(.004,.004)],clay,rings=10,sides=12)
        # Extra arms begin at the lateral shoulder and bend forward below the back line.
        sweep('Auxiliary arm',[(sign*.145,-.265,.535),(sign*.23,-.285,.46),(sign*.295,-.32,.415),(sign*.33,-.44,.43),(sign*.34,-.51,.425)],
              [(.039,.043),(.033,.036),(.027,.03),(.029,.03),(.032,.026)],clay,rings=36)
        sweep('Pinna',[(sign*.057,-.60,.724),(sign*.070,-.588,.790),(sign*.079,-.564,.850),(sign*.083,-.535,.908)],[(.024,.016),(.037,.014),(.027,.009),(.0008,.001)],clay,rings=32,sides=32,width_axis=(.75,sign*.66,0))
    tail=[(0,.425,.47),(0,.58,.52),(0,.73,.72),(0,.83,.96),(0,.99,1.20),(0,1.20,1.31),(0,1.40,1.22),(0,1.48,1.04),(0,1.44,.88)]
    sweep('Tail core',tail,[(.037,.037),(.034,.034),(.03,.03),(.027,.027),(.024,.024),(.021,.021),(.017,.017),(.008,.008),(.001,.001)],clay,rings=72)
    body=unite_body(clay)
    # The opening is cut into the existing solid head, with its rear wall and jaw retained.
    mouth=sweep('Tapered oral cavity',[(0,-1.01,.577),(0,-.936,.577),(0,-.875,.583),(0,-.815,.601),(0,-.752,.619),(0,-.705,.630),(0,-.661,.637)],[(.10,.072),(.10,.072),(.102,.072),(.100,.058),(.091,.034),(.063,.016),(.006,.004)],clay,False,rings=72,sides=48)
    cut(body,mouth,'Enclosed oral cavity')
    for sign in [-1,1]:
        eye_cut=ellipsoid('Orbital cutter',(sign*.085,-.736,.702),(.023,.027,.018),clay,False)
        cut(body,eye_cut,'Orbital recess')
        ellipsoid('Eye',(sign*.077,-.736,.700),(.017,.021,.014),dark,False)
        # Teeth have roots inside the jaw volume.
        for inner in [False,True]:
            x=sign*(.009 if inner else .024)
            sweep('Maxillary tooth',[(x,-.918,.655),(x,-.923,.620),(x*.9,-.918,.586 if inner else .570)],[(.007,.007),(.006,.005),(.0015,.0015)],enamel,False,rings=16,sides=16)
        sweep('Lower tooth',[(sign*.018,-.880,.495),(sign*.019,-.901,.515),(sign*.016,-.909,.536)],[(.007,.007),(.005,.004),(.0008,.0008)],enamel,False,rings=14,sides=16)
        # Broad, curved blades are solid silhouettes; surface armour comes later.
        sweep('Scythe',[(sign*.34,-.50,.428),(sign*.37,-.59,.352),(sign*.365,-.69,.23),(sign*.32,-.75,.105)],[(.035,.012),(.055,.011),(.033,.006),(.001,.001)],clay,False,rings=40,sides=24)
    envelope=sweep('Tail_Fur_Envelope_GUIDE',tail,[(.042,.045),(.060,.08),(.090,.125),(.105,.140),(.11,.15),(.105,.145),(.085,.12),(.028,.035),(.001,.001)],guide,False,rings=80,sides=40)
    envelope['purpose']='Silhouette guide only. Not fur geometry or an exported gameplay mesh.'
    offset=.001-min(v.co.z for v in body.data.vertices)
    for obj in list(bpy.context.scene.objects):obj.location.z+=offset
    remove_voxel_specks(body)
    body['anatomy_revision']=7
    body['reference']='04-mutated.png and 06-mutated-turnaround.png'
    body['design']='Deep chest, tucked waist; one full skull-cheek-chin envelope with a carved oral cavity; tail arches rearward.'
    for name in ['04-mutated.png','06-mutated-turnaround.png']:
        image=bpy.data.images.load(str(REF/name));image.use_fake_user=True
    return body,envelope


def inspect(body):
    mesh=body.data;bm=bmesh.new();bm.from_mesh(mesh)
    boundary=sum(e.is_boundary for e in bm.edges);nonmanifold=sum(not e.is_manifold for e in bm.edges)
    remaining=set(bm.verts);counts=[]
    while remaining:
        stack=[remaining.pop()];count=0
        while stack:
            v=stack.pop();count+=1
            for e in v.link_edges:
                n=e.other_vert(v)
                if n in remaining:remaining.remove(n);stack.append(n)
        counts.append(count)
    bm.free()
    points=[body.matrix_world@v.co for v in mesh.vertices]
    bvh=BVHTree.FromPolygons(points,[tuple(p.vertices) for p in mesh.polygons])
    dz=body.location.z
    def ray(z):
        hit=bvh.ray_cast(V((0,-1.15,z+dz)),V((0,1,0)),2)
        return list(hit[0]) if hit[0] is not None else None
    gape=ray(.615);roof=ray(.665);jaw=ray(.495)
    report={'vertices':len(mesh.vertices),'faces':len(mesh.polygons),'components':sorted(counts,reverse=True),'boundary_edges':boundary,'nonmanifold_edges':nonmanifold,
            'mouth_center_ray':gape,'upper_skull_ray':roof,'mandible_ray':jaw,'removed_voxel_specks':json.loads(body['remesh_debris_removed']),'stage':'anatomy study; shape and proportions still under review'}
    report['structural_checks_pass']=len(counts)==1 and nonmanifold==0 and gape is not None and gape[1]>-.75 and roof is not None and jaw is not None
    (DEST/'anatomy_validation.json').write_text(json.dumps(report,indent=2))
    print('ANATOMY_STRUCTURE',json.dumps(report),flush=True)


def aim(obj,target):obj.rotation_euler=(V(target)-obj.location).to_track_quat('-Z','Y').to_euler()


def studio():
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=64;scene.cycles.use_denoising=True
    scene.render.resolution_x=1400;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=-.4
    scene.world=bpy.data.worlds.new('Neutral studio');scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.055,.055,.055,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.45
    floor=material('Studio floor',(.035,.035,.035),.9)
    bpy.ops.mesh.primitive_plane_add(size=200);bpy.context.object.name='STUDIO_Ground';bpy.context.object.data.materials.append(floor)
    for name,location,power,size in [('Key',(3,-4,4),650,4),('Fill',(-3,-2,2),400,4),('Rim',(1,3,3),550,3)]:
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size
        obj=bpy.data.objects.new('STUDIO_'+name,data);scene.collection.objects.link(obj);obj.location=location;aim(obj,(0,0,.6))
    data=bpy.data.cameras.new('Anatomy review');data.type='ORTHO'
    camera=bpy.data.objects.new('STUDIO_Camera',data);scene.collection.objects.link(camera);scene.camera=camera
    return camera


def render(camera,envelope):
    scene=bpy.context.scene
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='HIP';prefs.get_devices();devices=[d for d in prefs.devices if '7900 XTX' in d.name]
        for d in prefs.devices:d.use=d in devices
        scene.cycles.device='GPU' if devices else 'CPU'
    except Exception:scene.cycles.device='CPU'
    shots=[('side',(4,.25,.82),(0,.25,.72),2.95,True),('threequarter',(4,-3,1.7),(0,.20,.69),2.70,True),
           ('front',(0,-4,.72),(0,-.04,.72),2.15,True),('body-side',(4,-.10,.62),(0,-.10,.41),1.70,False),
           ('head-side',(3,-.74,.68),(0,-.74,.68),.78,False),('head-threequarter',(2,-3,1.1),(0,-.74,.68),.80,False)]
    for label,location,target,size,show_tail in shots:
        envelope.hide_render=not show_tail;camera.location=location;camera.data.ortho_scale=size;aim(camera,target)
        scene.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
        print('ANATOMY_RENDERED',label,flush=True)
    envelope.hide_render=False
    camera.location=(4,-3,1.7);camera.data.ortho_scale=2.70;aim(camera,(0,.20,.69))
    scene.cycles.device='CPU'


if __name__=='__main__':
    DEST.mkdir(parents=True,exist_ok=True);OUT.mkdir(exist_ok=True)
    body,envelope=build();bpy.context.view_layer.update();inspect(body);camera=studio()
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'NibblerAnatomy.blend'))
    render(camera,envelope)
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'NibblerAnatomy.blend'))
