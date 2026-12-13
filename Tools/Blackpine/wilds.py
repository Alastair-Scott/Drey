"""Apply the visual watershed over the existing collision and navigation."""
from pathlib import Path
import json
import runpy
import unreal as ue

out = Path(__file__).resolve().parents[2]/'Saved/Blackpine/Phase5'
dest = '/Game/Blackpine/Wilds'
manifest = json.loads((out/'wilds.json').read_text())
level = runpy.run_path(str(Path(__file__).with_name('level.py')))
props = level['set_props']
assets = ue.EditorAssetLibrary
mat = ue.MaterialEditingLibrary
C = ue.LinearColor
V = ue.Vector
views = [
    ('Run',(70,33,-2.8),(81,43,-4.7)),
    ('Bank',(102,49,-4.6),(112,55.8,-6)),
    ('BankLater',(102,49,-4.6),(112,55.8,-6)),
    ('Creek',(68.18,31.24,-2.57),(94.46,46.88,-5.1)),
    ('Ridge',(35.62,-62.64,9.57),(63.29,-75.36,11.5)),
    ('Spillway',(312,-31.9,8.9),(315,-43,3)),
    ('Climb',(379,-56,12.4),(390,-78,16.3)),
    ('Hollow',(-2.6,-1.9,1.76),(14,-1.9,1.76)),
    ('Lower',(181,44.3,-3.6),(196,47,-5.1)),
]


class Graph:
    def __init__(self,name,folder=dest):
        path=folder+'/'+name
        self.m = (ue.load_asset(path) if assets.does_asset_exist(path) else
                  level['tools'].create_asset(name,folder,ue.Material,ue.MaterialFactoryNew()))
        mat.delete_all_material_expressions(self.m)

    def node(self,kind,x,y,**options):
        n=mat.create_material_expression(self.m,getattr(ue,'MaterialExpression'+kind),x,y)
        props(n,**options)
        return n

    def code(self,x,y,size,label,code,**inputs):
        pins=[]
        for key in inputs:
            pin=ue.CustomInput()
            props(pin,input_name=key)
            pins.append(pin)
        n=self.node('Custom',x,y,description=label,code=code,inputs=pins,
                    output_type=getattr(ue.CustomMaterialOutputType,'CMOT_FLOAT'+str(size)))
        for key,value in inputs.items():
            assert mat.connect_material_expressions(value,'',n,key),key
        return n

    def sample(self,tex,uv,x,y):
        path=tex if tex.startswith('/') else dest+'/'+tex
        t=ue.load_asset(path)
        assert t,path
        kind='NORMAL' if tex.endswith('_N') else 'COLOR'
        if t.get_editor_property('virtual_texture_streaming'):
            kind='VIRTUAL_'+kind
        n=self.node('TextureSample',x,y,texture=t,sampler_type=getattr(ue.MaterialSamplerType,'SAMPLERTYPE_'+kind))
        assert mat.connect_material_expressions(uv,'',n,'UVs')
        return n

    def feed(self,key,value):
        assert mat.connect_material_property(value,'',getattr(ue.MaterialProperty,'MP_'+key)),key

    def save(self):
        errors=mat.recompile_material(self.m)
        assert not errors,list(errors)
        assert assets.save_loaded_asset(self.m,only_if_is_dirty=False)
        return self.m


def water():
    g=Graph('M_BlackpineCurrent')
    props(g.m,two_sided=True)
    uv=g.node('TextureCoordinate',-2050,-320)
    t=g.node('Time',-2050,-25)
    mask=g.node('VertexColor',-2050,245)
    # The two feeders descend to the pool at x=130. The gate curtains and tailrace run south.
    a=g.code(-1700,-420,2,'Long current','return UV*float2(2.7,5.1)+float2((1-2*M.g)*T*.17,T*.021);',UV=uv,M=mask,T=t)
    b=g.code(-1700,-75,2,'Cross chop','return UV*float2(7.2,13.8)+float2((1-2*M.g)*T*.34,-T*.054);',UV=uv,M=mask,T=t)
    n=g.sample('T_Water_N',a,-1240,-430)
    m=g.sample('T_Water_N',b,-1240,-5)
    ripple=g.code(-875,-300,3,'Ripples','return normalize(float3(A.xy*.88+B.xy*.62,1));',A=n,B=m)
    foam=g.code(-875,50,1,'Broken whitewater',
                'return smoothstep(.30,.65,.55*M.r+.56*M.b+abs(A.x-B.y)*.98+abs(A.y+B.x)*.56);',A=n,B=m,M=mask)
    g.feed('NORMAL',ripple)
    g.feed('ROUGHNESS',g.code(-450,236,1,'Foam diffusion','return .055+.27*F;',F=foam))
    g.feed('BASE_COLOR',g.code(-450,-480,3,'Deep channel','return lerp(float3(.009,.049,.054),float3(.31,.46,.48),F);',F=foam))
    g.feed('SPECULAR',g.node('Constant',-370,85,r=.61))
    g.feed('WORLD_POSITION_OFFSET',g.code(-580,620,3,'Surface displacement (cm)',
           'float u=UV.x*8+(1-2*M.g)*T; return float3(0,0,1.12*sin(u*5.7+sin(UV.y*32))+.64*sin(u*10.33+UV.y*35));',UV=uv,M=mask,T=t))
    g.feed('EMISSIVE_COLOR',g.code(-415,-170,3,'Cold sky on crests',
        """float3 v=normalize(V);
        float h=saturate(1-abs(v.z+dot(v.xy,N.xy)));
        float sky=.012+.29*pow(h,5)+.25*max(0.,N.y);
        sky+=1.7*pow(saturate(h+N.x*.32),18)*smoothstep(.046,.21,abs(N.y));
        return float3(.25,.46,.61)*sky+F*float3(.24,.34,.4);""",
        V=g.node('CameraVectorWS',-930,380),N=ripple,F=foam))
    return g.save()


def geology(mode,overlay=None,folder=dest):
    g=Graph('M_Wheelways' if overlay else 'M_'+mode,folder)
    props(g.m,tangent_space_normal=False,used_with_nanite=True)
    p=g.node('WorldPosition',-2450,-150)
    mask=g.node('VertexColor',-2450,150)
    normal=g.code(-2140,450,3,'Smooth terrain normal','return normalize(Parameters.TangentToWorld[2]);')
    # Triplanar basalt on overhangs and cliffs. Keep aggregate small enough to read under a torch.
    parts=[]
    for i,axis in enumerate(('yz','xz','xy')):
        uv=g.code(-2010,-1500+550*i,2,axis,'return P.'+axis+'/345.;',P=p)
        parts.append((g.sample('T_Rock_Basalt_D',uv,-1600,-1530+550*i),
                      g.sample('T_Rock_Basalt_N',uv,-1600,-1260+550*i)))
    w=g.code(-1560,350,3,'Projection blend','float3 k=pow(abs(N),4);return k/max(.0001,k.x+k.y+k.z);',N=normal)
    rock=g.code(-1180,-1120,3,'Strata','return X*W.x+Y*W.y+Z*W.z;',X=parts[0][0],Y=parts[1][0],Z=parts[2][0],W=w)
    relief=g.code(-1180,-730,3,'World slopes',
            'return float3(0,X.xy)*W.x+float3(Y.x,0,Y.y)*W.y+float3(Z.xy,0)*W.z;',
            X=parts[0][1],Y=parts[1][1],Z=parts[2][1],W=w)
    uv=g.code(-2020,800,2,'Verge texture','return P.xy/165.;',P=p)
    moss=g.sample('/Game/PN_interactiveSpruceForest/Textures/MasterTextures/CoverTextures/Moss_A',uv,-1580,720)
    macro=g.code(-2000,1450,2,'Weathering','return (P.xy+P.z*float2(.4,.91))/1020.;',P=p)
    veins=g.sample('T_Rock_Slate_D',macro,-1590,1320)
    if mode=='ForestFloor':
        uv2=g.code(-2000,1920,2,'Aggregate','return P.xy/238.;',P=p)
        gravel=g.sample('T_Ground_Gravel_D',uv2,-1580,1830)
        stones=g.sample('T_Ground_Gravel_N',uv2,-1580,2120)
        color=g.code(-750,-960,3,'Gravel, humus and crags',
            """float3 base=G*float3(.89,.77,.65)*M.r+L*float3(.62,.66,.58)*M.g+R*float3(.74,.85,.98)*M.b;
            return base*(.43+min(V.r*3.,1.08));""",M=mask,G=gravel,L=moss,R=rock,V=veins)
        n=g.code(-600,-360,3,'Ground relief',
            'return normalize(N+lerp(float3(G.xy,0)*.84,R*.83,saturate(1-M.r)));',
            N=normal,G=stones,R=relief,M=mask)
        r=g.code(-520,270,1,'Broken wet patches',
            'return clamp(.18+.34*M.g+.14*M.b+.37*V.r+.22*G.r,.14,.75);',M=mask,V=veins,G=gravel)
    else:
        color=g.code(-735,-1100,3,'Basalt and moss caps',
            """float cap=smoothstep(.44,.92,N.z)*(.18+V.g)*.74;
            return lerp(R*float3(.82,.94,1.06),L*.64,cap)*(.59+V.r*2.1)*(.52+.62*M.r);""",
            R=rock,L=moss,N=normal,V=veins,M=mask)
        n=g.code(-610,-465,3,'Chipped stone','return normalize(N+R*.98);',N=normal,R=relief)
        r=g.code(-570,235,1,'Wet rock','return clamp(.23+.35*V.r+.21*R.r,.2,.69);',V=veins,R=rock)
    if overlay:
        color,n,r = overlay(g,p,mask,color,n,r)
    g.feed('BASE_COLOR',color)
    g.feed('NORMAL',n)
    g.feed('ROUGHNESS',r)
    return g.save()


def dress(actors,spawn,asset):
    labels={a.get_actor_label():a for a in actors.get_all_level_actors()}
    mats=[geology('ForestFloor'),water(),geology('Schist')]
    for name,material in zip(manifest['names'],mats):
        path=dest+'/'+name
        package=out.parents[2]/'Content/Blackpine/Wilds'/(name+'.uasset')
        if not package.exists() or (out/(name+'.fbx')).stat().st_mtime>package.stat().st_mtime:
            mesh=level['import_mesh'](name,out,dest,True)
        else:
            mesh=ue.load_asset(path)
        mesh.set_material(0,material)
        assert assets.save_loaded_asset(mesh,only_if_is_dirty=False)
        a=spawn(ue.StaticMeshActor,name[3:],V(0,0,0))
        c=a.static_mesh_component
        c.set_static_mesh(mesh)
        c.set_collision_profile_name('NoCollision')
        if name=='SM_Runs':
            c.set_cast_shadow(False)
    # Old snow ellipsoids intersect the new waterline and read as floating discs.
    for a in actors.get_all_level_actors():
        if a.get_actor_label().startswith('Thaw'):
            a.static_mesh_component.set_visibility(False)
            a.static_mesh_component.set_cast_shadow(False)
    for name in ('Valley','Outcrops','River'):
        c=labels[name].static_mesh_component
        c.set_visibility(False)
        c.set_cast_shadow(False)
    # The copied starter mesh receives a local material, with no dependency on a separate project.
    mesh=asset(dest+'/SM_Rock')
    mesh.set_material(0,mats[2])
    assert assets.save_loaded_asset(mesh,only_if_is_dirty=False)
    bounds=mesh.get_bounds()
    ue.log('Blackpine stone '+str(bounds))
    radius=max(bounds.box_extent.x,bounds.box_extent.y)
    for x,y,z,r,yaw in manifest['rocks']:
        p=V(x*100,y*100,z*100)
        a=spawn(ue.StaticMeshActor,'Bank stone',p,yaw)
        c=a.static_mesh_component
        c.set_static_mesh(mesh)
        c.set_collision_profile_name('NoCollision')
        a.set_actor_scale3d(V(1,1,.85)*float(100*r/radius))
        origin,extent=a.get_actor_bounds(False)
        a.set_actor_location(p+(p-origin),False,True)
        props(c,ld_max_draw_distance=5500 if r<.8 else 11500)
    # Keep canopy and player exposure untouched. A few shielded pools catch moving facets.
    for x,y,z,cd,r in [(49,26,1,65,12),(77,41,-.6,130,15),(107,55,-2,110,17),
                       (142,56,-1,145,18),(181,51,-1,125,16),(213,39,.5,90,14),
                       (316,-37,3,265,22),(43,-72,14,110,16),(386,-62,19,125,18)]:
        c=spawn(ue.PointLight,'Cold glint',V(100*x,100*y,100*z)).get_component_by_class(ue.PointLightComponent)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        props(c,intensity_units=ue.LightUnits.CANDELAS,source_radius=85,volumetric_scattering_intensity=0.)
        c.set_light_color(C(.35,.59,.86,1))
        c.set_intensity(cd)
        c.set_attenuation_radius(r*100)


def verify(actors,report,floor='M_ForestFloor'):
    labels={a.get_actor_label():a for a in actors}
    for name in ('Valley','Outcrops','River'):
        assert not labels[name].static_mesh_component.get_editor_property('visible')
    visual={}
    for key,material in zip(manifest['names'],[floor,'M_BlackpineCurrent','M_Schist']):
        c=labels[key[3:]].static_mesh_component
        assert c.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION, (key,c.get_collision_profile_name())
        if key!='SM_Runs':
            assert c.get_material(0).get_editor_property('used_with_nanite')
        assert c.get_material(0).get_name()==material and c.static_mesh.get_name()==key
        visual[key]=material
    stones=[a.static_mesh_component for a in actors if a.get_actor_label().startswith('Bank stone')]
    assert all(c.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION for c in stones)
    count=len(stones)
    assert count==len(manifest['rocks'])
    report['wilds']={'visual':visual,'bankStones':count,'wakes':manifest['wakes']}
