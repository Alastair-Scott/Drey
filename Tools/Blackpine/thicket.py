"""UE 5.9 phase 6. Static instance clusters in metres, terrain layers in world centimetres."""
from pathlib import Path
import json
import math
import unreal as ue

out=Path(__file__).resolve().parents[2]/'Saved/Blackpine/Phase6'
dest='/Game/Blackpine/Thicket'
pack='/Game/ThirdParty/PolyHaven/Forest/'
spruce='/Game/PN_interactiveSpruceForest/Meshes/'
local={'SnagB':'SM_SnagB','SnagC':'SM_SnagC','Fungi':'SM_HoneyCaps','Snag':'SM_Snag','Root':'SM_Buttress','Slash':'SM_BranchLitter'}
stands=json.loads((out/'stands.json').read_text())
level=wilds['level']
props=level['set_props']
assets=ue.EditorAssetLibrary
Graph=wilds['Graph']
V,C=ue.Vector,ue.LinearColor
views=[
    ('Hollow',(-2.6,-1.9,1.76),(14,-1.9,1.68)),
    ('Pods',(5,2,1.96),(-6,-1,1.75)),
    ('Fork',(6.4,-2.0,1.78),(15,-3,1.2)),
    ('Up',(16.13,-19.87,3.07),(22,-36,4.3)),
    ('Ridge',(35.62,-62.64,9.57),(63.29,-75.36,11.05)),
    ('Crest',(100,-103,18.2),(111,-116,18.8)),
    ('Down',(22.1,8.2,1.04),(37,15,-1.12)),
    ('Creek',(68.18,31.24,-2.57),(94.46,46.88,-5.59)),
    ('Bank',(102,49,-4.6),(112,55.8,-6)),
    ('Verge',(12.0,-4.1,1.23),(13,-5.5,.29)),
    ('Yard',(254,-43,8),(268,-56,12)),
]


def wheel_mask():
    path=dest+'/T_Wheelways'
    package=out.parents[2]/'Content/Blackpine/Thicket/T_Wheelways.uasset'
    source=out/'T_Wheelways.tga'
    if package.exists() and source.stat().st_mtime<package.stat().st_mtime:
        return
    job=ue.AssetImportTask()
    props(job,filename=str(source),destination_path=dest,automated=True,replace_existing=True)
    level['tools'].import_asset_tasks([job])
    tex=ue.load_asset(path)
    props(tex,srgb=False,virtual_texture_streaming=False,compression_settings=ue.TextureCompressionSettings.TC_MASKS)
    assert assets.save_loaded_asset(tex,only_if_is_dirty=False)


def trail(g,p,vertex,base,relief,roughness):
    # Overlay only the western tread. The mill and everything beyond keep their original shading.
    uv=g.code(-3020,2700,2,'Track atlas','return (P.xy+float2(3200,16400))/float2(32000,25600);',P=p)
    def layer(tex,kind,coords,x,y):
        obj=ue.load_asset(tex)
        assert obj,tex
        n=g.node('TextureSample',x,y,texture=obj,
                sampler_source=ue.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS,
                sampler_type=getattr(ue.MaterialSamplerType,'SAMPLERTYPE_'+kind))
        assert ue.MaterialEditingLibrary.connect_material_expressions(coords,'',n,'UVs')
        return n
    track=layer(dest+'/T_Wheelways','MASKS',uv,-2510,2700)
    def samples(key,width,y):
        coords=g.code(-3020,y,2,key,'return P.xy/'+str(width)+'.0;',P=p)
        return [layer(pack+'Textures/T_'+key+'_'+suffix,kind,coords,-2510,y+235*i)
                for i,(suffix,kind) in enumerate([('Color','COLOR'),('Normal','NORMAL'),('ARM','MASKS')])]
    mud,mn,ma=samples('Mud',235,3150)
    leaves,ln,la=samples('Litter',230,4040)
    mask=g.code(-1710,2390,3,'Compression, standing water and tread',
        """float rut=smoothstep(.085,.95,T.r);
        float churn=smoothstep(.14,.87,T.b+(A.r-.64)*.42+(B.g-.55)*.33);
        float pool=smoothstep(.38,.91,T.g+.85*(A.r-.79)+.46*(A.g-.82)+.32*N.y+.22*N.x);
        pool*=.67+.33*smoothstep(.38,.93,A.r+.36*N.x);
        return float3(rut,pool*churn,churn);""",T=track,A=ma,B=la,N=mn)
    weight=g.code(-1800,2900,1,'Stop before Spillway Mill',
        """float region=saturate((24900-P.x)/1300)*saturate((P.x+2300)/650);
        return region*smoothstep(.09,.54,M.r+.23*M.g);""",P=p,M=vertex)
    color=g.code(-440,1780,3,'Rain on leaf litter and packed earth',
        """float3 earth=lerp(B*float3(1.16,1.29,1.44),A*float3(1.36,1.65,1.80),T.b);
        float3 soil=lerp(earth,earth.rrr,.17)*(1-.45*T.r)*lerp(L.r,M.r,T.b);
        return lerp(C,lerp(soil,float3(.012,.019,.018),T.g),W);""",
        A=mud,B=leaves,T=mask,C=base,L=la,M=ma,W=weight)
    ripple=g.sample('T_Water_N',g.code(-1650,3600,2,'Light ripples','return P.xy/120.;',P=p),-1200,3500)
    n=g.code(-410,2270,3,'Rut lips and shallow rain ripples',
        """float3 n=normalize(Parameters.TangentToWorld[2]);
        float2 g=float2(ddx(T.r),ddy(T.r));
        float3 lip=normalize(ddx(P)+.00001)*g.x+normalize(ddy(P)+.00001)*g.y;
        float3 bumps=float3(lerp(L.xy,M.xy,T.b),0)*(.92-.31*T.r)+lip*.89;
        return normalize(lerp(N,n+lerp(bumps,float3(R.xy*.37,0),T.g),W));""",
        N=relief,P=p,T=mask,L=ln,M=mn,R=ripple,W=weight)
    r=g.code(-400,2780,1,'Wet specular response',
            'return lerp(R,lerp(clamp(lerp(L.g*.67,M.g*.56,T.b)-.18*T.r,.14,.59),.055,T.g),W);',
            R=roughness,L=la,M=ma,T=mask,W=weight)
    g.feed('EMISSIVE_COLOR',g.code(-400,3160,3,'Reflected cold sky through the canopy',
        """float3 r=reflect(-normalize(V),normalize(N));
        float sky=smoothstep(.11,.62,r.z+.22*sin(r.x*24)+.12*sin(r.y*46));
        return W*T.g*float3(.069,.124,.172)*(.09+sky*.91)*pow(1-saturate(dot(normalize(V),N)),2);""",
        V=g.node('CameraVectorWS',-1020,3080),T=mask,N=n,W=weight))
    return color,n,r


def forest_material():
    g=Graph('M_Rotwood',dest)
    props(g.m,used_with_nanite=True,used_with_instanced_static_meshes=True,two_sided=True)
    vertex=g.node('VertexColor',-1620,-110)
    p=g.node('WorldPosition',-1740,450)
    uv=g.code(-1440,430,2,'Bark',
        'return float2(P.x+.59*P.y,P.z+.31*P.y)/85.;',P=p)
    bark=g.sample('/Game/ThirdParty/PolyHaven/fir_tree_01/Textures/T_PH_fir_tree_01_bark_diff',uv,-1040,180)
    moss=g.sample('/Game/PN_interactiveSpruceForest/Textures/MasterTextures/CoverTextures/Moss_A',uv,-1040,610)
    g.feed('BASE_COLOR',g.code(-550,-270,3,'Moss and honey caps',
         """float3 tint=C*(.46+3.1*B.r);
         float k=.53*smoothstep(.077,.21,B.r)*saturate(1-3*C.r);
         return lerp(tint,M*.62,k);""",C=vertex,B=bark,M=moss))
    normal=ue.load_asset('/Game/ThirdParty/PolyHaven/fir_tree_01/Textures/T_PH_fir_tree_01_bark_nor_dx')
    ridges=g.node('TextureSample',-1050,950,texture=normal,sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    assert ue.MaterialEditingLibrary.connect_material_expressions(uv,'',ridges,'UVs')
    g.feed('NORMAL',ridges)
    g.feed('ROUGHNESS',g.code(-420,210,1,'Damp bark','return .41+min(.34,B.r*1.43);',B=bark))
    return g.save()


def mesh_path(kind):
    if kind in local:
        return dest+'/'+local[kind]
    if kind.startswith('Column'):
        return spruce+'half/low/spruce_half_0'+kind[-1]+'_low'
    if kind.startswith('Spruce'):
        return spruce+'full/low/spruce_full_0'+kind[-1]+'_low'
    return pack+'SM_'+(kind[:-1]+'_'+kind[-1] if kind!='Log' else 'Log_A')


def instance_layer(spawn,asset,kind,rows,metres=None):
    # One saved hierarchical component per mesh. All additions are visual, never nav obstacles.
    actor=spawn(ue.Actor,'Woodland '+kind,V(0,0,0))
    sub=ue.get_engine_subsystem(ue.SubobjectDataSubsystem)
    parent=sub.k2_gather_subobject_data_for_instance(actor)[0]
    params=ue.AddNewSubobjectParams()
    props(params,parent_handle=parent,new_class=ue.HierarchicalInstancedStaticMeshComponent.static_class())
    handle,error=sub.add_new_subobject(params=params)
    comp=actor.get_component_by_class(ue.HierarchicalInstancedStaticMeshComponent)
    assert comp,(kind,str(error))
    comp.set_collision_profile_name('NoCollision')
    comp.set_static_mesh(asset(mesh_path(kind)))
    group=kind.rstrip('123ABC')
    metres=metres or {'Grass':31,'Fern':43,'Shrub':58,'Log':73,'Column':99,'Spruce':88,
            'Fungi':25,'Slash':26,'Snag':77,'Root':46}[group]
    comp.set_cull_distances(metres*80,metres*100)
    comp.set_cast_shadow(group in ('Column','Spruce','Snag','Log'))
    transforms=[ue.Transform(V(x*100,y*100,z*100),ue.Rotator(pitch=p,yaw=a,roll=r),V(sx,sy,sz)) for x,y,z,a,p,r,sx,sy,sz in rows]
    comp.add_instances(transforms,False,True,False)
    assert comp.get_instance_count()==len(rows)
    ue.log(f'THICKET {kind} {len(rows)} end {metres} m')
    return comp


def dress(actors,spawn,asset):
    labels={a.get_actor_label():a for a in actors.get_all_level_actors()}
    wheel_mask()
    floor=wilds['geology']('ForestFloor',trail,dest)
    labels['Watershed'].static_mesh_component.set_material(0,floor)
    timber=forest_material()
    old=labels['HollowAndTrails'].static_mesh_component
    for name in [*local.values(),'SM_TrailFurniture']:
        package=out.parents[2]/'Content/Blackpine/Thicket'/(name+'.uasset')
        if not package.exists() or (out/(name+'.fbx')).stat().st_mtime>package.stat().st_mtime:
            mesh=level['import_mesh'](name,out,dest,True)
        else:
            mesh=asset(dest+'/'+name)
        mesh.set_material(0,old.get_material(0) if name=='SM_TrailFurniture' else timber)
        assert assets.save_loaded_asset(mesh,only_if_is_dirty=False)
    old.set_visibility(False)
    old.set_cast_shadow(False)
    furniture=spawn(ue.StaticMeshActor,'Trail furniture',V(0,0,0)).static_mesh_component
    furniture.set_static_mesh(asset(dest+'/SM_TrailFurniture'))
    furniture.set_collision_profile_name('NoCollision')
    for name,word,size,y,yaw in [('< RIDGE   /   CACHE','< RIDGE  /  CACHE',.346,-4.45,165),
                                ('CREEK   >','CREEK  >',.383,1.3,-162)]:
        sign=labels['Sign '+name]
        angle=math.radians(yaw)
        sign.set_actor_location(V(1400+18*math.cos(angle),y*100+18*math.sin(angle),170),False,True)
        face=sign.get_component_by_class(ue.TextRenderComponent)
        face.set_text(ue.Text(word))
        face.set_world_size(size*100)
    for key,rows in stands.items():
        instance_layer(spawn,asset,key,rows)
    atmosphere(spawn)



def atmosphere(spawn):
    # Short pools pick out leaf edges and broken reflections. No luminous points in the fog.
    for x,y,z,power,r in [
        (-10,-4,4,115,14),(-7,9,4,125,12),(3,-11,3,73,10),(10,10,3,68,11),
        (11.8,-2,3.5,27,8),(23,6,5,185,15),(15,-25,7,155,15),(30,-52,9,122,14),
        (52,-77,13,112,13),(82,-82,17,180,17),(108,-119,22,166,14),
        (148,-136,24,205,18),(189,-125,23,163,15),(224,-110,21,195,16),
        (237,-73,14,128,14),(43,16,2,147,14),(64,35,.5,109,14),(91,40,-1,134,17),
        (130,48,-1,130,14),(165,52,0,155,15),(205,41,.2,173,16),(232,16,5,136,13)]:
        light=spawn(ue.PointLight,'Leaf bounce',V(x*100,y*100,z*100))
        c=light.get_component_by_class(ue.PointLightComponent)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        props(c,intensity_units=ue.LightUnits.CANDELAS,source_radius=78,specular_scale=.58,
              volumetric_scattering_intensity=0.,max_draw_distance=5900,max_distance_fade_range=1400)
        c.set_light_color(C(1,.56,.26,1) if x==13 else C(.40,.67,1,1))
        c.set_intensity(power)
        c.set_attenuation_radius(r*100)
    for x,y,z,r in [(19,-13,-3,11),(-13,5,-4,12),(15,-42,1,12),(54,-79,7,10),(119,-119,14,14),
                    (207,-133,16,13),(45,23,-6,11),(90,52,-9,12),(179,44,-10,14),(226,18,-5,12)]:
        mist=spawn(ue.LocalFogVolume,'Forest drift',V(x*100,y*100,z*100))
        mist.set_actor_scale3d(V(r/5,r/5,r/5))
        props(mist.get_component_by_class(ue.LocalFogVolumeComponent),
              radial_fog_extinction=.42,height_fog_extinction=1.03,fog_start_distance=670.,
              fog_albedo=C(.19,.37,.50,1),fog_emissive=C(.005,.014,.023,1))


def verify(actors,report):
    import runpy
    labels={a.get_actor_label():a for a in actors}
    assert labels['Watershed'].static_mesh_component.get_material(0).get_name()=='M_Wheelways'
    if 'Slack cables' not in labels:
        assert not labels['HollowAndTrails'].static_mesh_component.get_editor_property('visible')
        assert labels['Trail furniture'].static_mesh_component.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION
        for name in ('Sign < RIDGE   /   CACHE','Sign CREEK   >'):
            assert abs(labels[name].get_actor_location().z-170)<.1
    measured={}
    for key,rows in stands.items():
        if key=='Spruce2' and 'BridgeWest' in labels:
            rows=[row for row in rows if abs(row[0]-245.8431)>.01 or abs(row[1]+51.0488)>.01]
        actor=labels['Woodland '+key]
        comp=actor.get_component_by_class(ue.HierarchicalInstancedStaticMeshComponent)
        assert comp.static_mesh.get_path_name().split('.')[0]==mesh_path(key)
        assert comp.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION
        assert comp.get_instance_count()==len(rows),key
        measured[key]=[]
        for i,row in enumerate(rows):
            t=comp.get_instance_transform(i,world_space=True)
            p=t.translation
            s=t.scale3d
            assert (p-V(*(v*100 for v in row[:3]))).length()<.1,(key,i,p,row)
            assert (s-V(*row[-3:])).length()<.003,(key,i,s,row)
            measured[key].append([p.x/100,p.y/100,p.z/100,*row[3:6],s.x,s.y,s.z])
    report['woodland']=runpy.run_path(str(Path(__file__).with_name('clear_forest.py')))['clear'](measured)
    report['woodland']['total']=sum(map(len,measured.values()))
