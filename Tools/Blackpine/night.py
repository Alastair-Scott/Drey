"""Moonlit Blackpine. Cosmetic overrides on the verified Phase 2 map only."""
import math
import random
import unreal as ue

v = ue.Vector
C = ue.LinearColor
assets = ue.EditorAssetLibrary
mat = ue.MaterialEditingLibrary
dest = '/Game/Blackpine/Materials/Night'
views = [
    ('Hollow',(-2.6,-1.9,1.76),(14,-1.9,1.76)),
    ('Ridge',(35.62,-62.64,9.57),(63.29,-75.36,11.5)),
    ('Creek',(68.18,31.24,-2.57),(94.46,46.88,-5.1)),
    ('Mill',(254,-43,8),(279,-51,11)),
    ('Bridge',(283,-29,7.8),(306,-28,8)),
    ('Archive',(522,-162,37.9),(539,-164,38.2)),
    ('Exit',(545,-162,38),(550,-151,38.8)),
    ('Freight',(620,34,9.5),(625,65,9.5)),
    ('Breach',(620,65,9),(620,99,10)),
]


def at(x,y,z):
    return v(100*x,100*y,100*z)


def props(obj,**values):
    for k,value in values.items():
        obj.set_editor_property(k,value)
    return obj


def wet(asset,name,source,scale,gain,metallic,rough,relief,*,folder=dest,mesh_uv=False):
    m = (assets.load_asset(folder+'/'+name) if assets.does_asset_exist(folder+'/'+name) else
         ue.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,ue.Material,ue.MaterialFactoryNew()))
    mat.delete_all_material_expressions(m)
    props(m,two_sided=True)

    def node(kind,x,y,**settings):
        return props(mat.create_material_expression(m,getattr(ue,'MaterialExpression'+kind),x,y),**settings)

    def link(a,b,key,out=''):
        assert mat.connect_material_expressions(a,out,b,key), key

    def feed(a,key):
        assert mat.connect_material_property(a,'',getattr(ue.MaterialProperty,'MP_'+key)),key

    if mesh_uv:
        # Moving recovery hardware uses authored local UVs in metres.
        uv = node('Multiply',-1500,0,const_b=100/scale)
        link(node('TextureCoordinate',-1750,0),uv,'A')
    else:
        # These FBXs have vertex tint but no useful tiling UVs. Select the dominant world plane.
        pos = node('WorldPosition',-1750,0)
        uv = node('Custom',-1500,0,description='World projection (cm)',
                  output_type=ue.CustomMaterialOutputType.CMOT_FLOAT2,
                  inputs=[props(ue.CustomInput(),input_name='P')],
                  code='float3 n=abs(cross(ddx(P),ddy(P))); return (n.z>=max(n.x,n.y)?P.xy:(n.x>n.y?P.yz:P.xz)) / '+str(float(scale))+';')
        link(pos,uv,'P')
    def sample(path,coords,y,normal=False):
        tex = asset(path)
        kind = 'NORMAL' if normal else ('COLOR' if tex.get_editor_property('srgb') else 'LINEAR_COLOR')
        if tex.get_editor_property('virtual_texture_streaming'):
            kind = 'VIRTUAL_'+kind
        sam = node('TextureSample',-950,y,texture=tex,sampler_type=getattr(ue.MaterialSamplerType,'SAMPLERTYPE_'+kind))
        link(coords,sam,'UVs')
        return sam
    surf = '/Game/DerelictCorridor/Assets/Fab/Megascans/Surfaces/'+source+'/T_'+source
    base = sample(surf+'_B',uv,-320)
    normal = sample(surf+'_N',uv,550,True)
    large = node('Multiply',-1200,70,const_b=.287)
    link(uv,large,'A')
    noise = sample('/Game/SciFI_Lite_Assets/Textures/T_DirtGrungeMask_01',large,30)
    if name=='M_RainGround':
        moss = sample('/Game/PN_interactiveSpruceForest/Textures/MasterTextures/CoverTextures/Moss_A',uv,-700)
        soil = node('LinearInterpolate',-730,-510,const_alpha=.36)
        link(base,soil,'A')
        link(moss,soil,'B')
        base = soil
    color = node('Multiply',-610,-320,const_b=gain)
    link(base,color,'A')
    tint = node('Multiply',-350,-320)
    link(color,tint,'A')
    link(node('VertexColor',-620,-500),tint,'B')
    feed(tint,'BASE_COLOR')
    patch = node('Multiply',-680,80,const_b=rough)
    link(noise,patch,'A','R')
    r = node('Add',-310,60,const_b=.105)
    link(patch,r,'A')
    feed(r,'ROUGHNESS')
    feed(node('Constant',-320,300,r=metallic),'METALLIC')
    blend = node('LinearInterpolate',-330,565,const_alpha=relief)
    link(node('Constant3Vector',-660,480,constant=C(0,0,1,1)),blend,'A')
    link(normal,blend,'B')
    feed(blend,'NORMAL')
    mat.recompile_material(m)
    assert assets.save_loaded_asset(m,only_if_is_dirty=False)
    return m


def dress(actors,spawn,detail,scene,asset,plan):
    existing = actors.get_all_level_actors()
    labels = {a.get_actor_label():a for a in existing}
    post = labels['Exposure']
    settings = post.get_editor_property('settings')
    props(settings,auto_exposure_bias=-.75,override_vignette_intensity=True,vignette_intensity=.53,
          override_bloom_intensity=True,bloom_intensity=.55)
    props(post,settings=settings)
    key = labels['First light'].get_component_by_class(ue.DirectionalLightComponent)
    key.set_light_color(C(.27,.59,1,1))
    key.set_intensity(.45)
    labels['First light'].set_actor_rotation(ue.Rotator(pitch=-32,yaw=-144),False)
    labels['Cloud fill'].get_component_by_class(ue.SkyLightComponent).set_intensity(.9)
    fog = labels['Inversion'].get_component_by_class(ue.ExponentialHeightFogComponent)
    props(fog,fog_density=.25,fog_height_falloff=.32,start_distance=1100,
          fog_inscattering_luminance=C(.018,.047,.078,1),enable_volumetric_fog=True,
          volumetric_fog_distance=8500,volumetric_fog_extinction_scale=.68)
    ice = C(.28,.63,1,1)
    amber = C(1,.185,.029,1)
    red = C(1,.012,.003,1)

    def illuminate(actor,hue,cd,metres,size=15):
        c = actor.get_component_by_class(ue.PointLightComponent)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        props(c,intensity_units=ue.LightUnits.CANDELAS,source_radius=size,volumetric_scattering_intensity=.36)
        c.set_light_color(hue)
        c.set_attenuation_radius(metres*100)
        c.set_intensity(cd)

    def light(x,y,z,hue,cd,radius,size=15):
        illuminate(spawn(ue.PointLight,'Work light',at(x,y,z)),hue,cd,radius,size)

    for a in existing:
        name = a.get_actor_label()
        if isinstance(a,ue.LocalFogVolume):
            props(a.get_component_by_class(ue.LocalFogVolumeComponent),fog_albedo=C(.15,.31,.44,1))
        if not isinstance(a,ue.PointLight):
            continue
        if name.startswith('Lamp_'):
            i = int(name.split('_')[1])
            if i<6: illuminate(a,amber if i!=4 else ice,15 if i!=4 else 40,8)
            elif i<8: illuminate(a,amber,56,7)
            elif i<18: illuminate(a,red if i%4==0 else amber,65 if i%2 else 36,11)
            elif i<22: illuminate(a,red if i==20 else amber,210,14,28)
            elif i<32: illuminate(a,ice,13 if i%3 else 4,8)
            elif i<34: illuminate(a,ice,48,8)
            elif i==34: illuminate(a,red,75,9)
            elif i<37: illuminate(a,amber,185,13)
            elif i<45: illuminate(a,ice if i%4 else amber,240 if i%2==0 else 25,23,40)
            else: illuminate(a,red,270,15,35)
        elif name.startswith('Trail break'): illuminate(a,ice,46,7)
        elif name.startswith('Emergency wash'): illuminate(a,red,110 if a.get_actor_location().x<56000 else 230,11,23)

    for x,y,z,hue,power,r in [
        (8,6,3,ice,22,9),(256,-49,9,red,230,13),(262,-41,9,amber,160,14),
        (282,-54,10,red,340,17),(292,-48,10,amber,285,15),(269,-32,8,red,135,11),
        (518,-165,38,amber,72,8),(530,-165,37.5,red,72,9),(546,-159,38,amber,62,9),
        (610,49,9,amber,185,16),(637,64,9.7,red,270,15),(602,65,10,amber,235,18),
        (630,83,9.6,red,320,17),(610,86,10,amber,320,18),(620,94,14,ice,350,19),
        (625,72,12,ice,62,15)]:
        light(x,y,z,hue,power,r,25)

    for x,y,z,r in [(25,-36,1,20),(65,42,-9,21),(260,-63,4,23),(285,-55,5,18),
                    (306,-35,0,17),(607,90,5,20),(637,87,6,14),(618,103,6,25)]:
        bank = spawn(ue.LocalFogVolume,'Low drift',at(x,y,z))
        bank.set_actor_scale3d(v(r/5,r/5,r/5))
        props(bank.get_component_by_class(ue.LocalFogVolumeComponent),radial_fog_extinction=.29,
              height_fog_extinction=.9,fog_albedo=C(.2,.34,.47,1))

    # Replace the nearest remaining silhouette trees at the mill, pad and middle of both trails.
    count = 0
    for i,(x,y,z,s,yaw) in enumerate(scene['trees']):
        tree = labels[f'Fir_{i:04}']
        c = tree.static_mesh_component
        if c.static_mesh.get_name() != 'SM_BlackFir':
            continue
        if min(math.hypot(x-a,y-b) for a,b in [(270,-44),(620,65),(155,-125),(158,56),(533,-162)])>68:
            continue
        if count>=320:
            break
        # Retain the existing collision. The overlaid foliage is cosmetic.
        c.set_visibility(False)
        new = spawn(ue.StaticMeshActor,'Rain spruce',at(x,y,z-.85),yaw)
        new.static_mesh_component.set_static_mesh(asset('/Game/PN_interactiveSpruceForest/Meshes/full/low/spruce_full_0'+str(1+i%2)+'_low'))
        new.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        new.set_actor_scale3d(v(s,s,s)*1.4)
        count += 1
    ue.log('Night spruce '+str(count))
    earth = wet(asset,'M_RainGround','Ind_Unf_Floor_Concrete_Dirty_02',285,3.8,.015,.44,.82)
    plate = wet(asset,'M_RainDeck','Ind_Floor_Concrete_16',365,4.5,.27,.30,.6)
    steel = wet(asset,'M_RainSteel','Ind_Sheet_Metal_Corroded_27',245,4.4,.34,.32,.63)
    for name,material in [('Valley',earth),('Outcrops',earth),('HollowAndTrails',steel),
                          ('SpillwayMill',steel),('Station09',plate),('FreightPad',plate),('River',plate)]:
        labels[name].static_mesh_component.set_material(0,material)


def verify(actors,report):
    labels = {a.get_actor_label():a for a in actors}
    report['wet'] = {name:labels[name].static_mesh_component.get_material(0).get_name()
                     for name in ('Valley','SpillwayMill','Station09','FreightPad')}
    assert all(name.startswith('M_Rain') for name in report['wet'].values())
    report['bias'] = labels['Exposure'].get_editor_property('settings').get_editor_property('auto_exposure_bias')
    assert report['bias']==-.75
