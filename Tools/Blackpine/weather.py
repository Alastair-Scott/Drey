"""Phase 9. Retain original collision, replace visible blockout firs and inject moving fog density."""
from pathlib import Path
import random
import unreal as ue

out=Path(__file__).resolve().parents[2]/'Saved/Blackpine/Phase9'
dest='/Game/Blackpine/Weather'
V,C=ue.Vector,ue.LinearColor
lib=ue.MaterialEditingLibrary
assets=ue.EditorAssetLibrary
proxy_tag='Blackpine.CanopyProxy'
kinds=['Spruce1','Spruce2','Spruce3','Column1','Column2']
views=[
    ('Tailrace',(307,-26,7.7),(316,-42,4.2)),
    ('Crown',(17,4,1.75),(27,18,15)),
    ('Pines',(90,-92,16),(89,-103,31)),
    ('AboveCreek',(235,14.5,2.8),(241.5,20.2,18)),
    ('Summit',(214,-118,19.9),(224.6,-123.1,33)),
    ('Hollow',(-2.6,-1.9,1.76),(14,-1.9,1.68)),
    ('Ridge',(35.62,-62.64,9.57),(63.29,-75.36,11.05)),
    ('Creek',(68.18,31.24,-2.57),(94.46,46.88,-5.59)),
    ('DriftA',(107,49.2,-4.4),(114,55.9,-4.85)),
    ('DriftB',(107,49.2,-4.4),(114,55.9,-4.85)),
    ('LowA',(375,-54,11.5),(389,-77,14.3)),
    ('LowB',(375,-54,11.5),(389,-77,14.3)),
    ('Cache',(153,-131,21.7),(173,-128,22.5)),
    ('Mill',(229.51,-87.72,13.6),(243,-80,9.5)),
    ('Climb',(379,-56,12.4),(390,-78,16.3)),
    ('Station',(494,-151,36),(521,-162,39)),
    ('Freight',(620,64,8.8),(622,104,20))]

# Centre, full dimensions in metres and yaw. Thin streamers lie across the shoulders.
# Higher patches break up the shafts behind both subjects and the southern treeline.
banks=[
    (12,4,1.35,21,12,3.1,21),(23,-9,6.7,27,17,15,-30),
    (25,21,4.4,23,18,11,15),(29,-44,6.8,27,14,4,-70),
    (47,-71.7,10.4,20,9,3.2,-24),(67,-80,16.9,23,15,12,-13),
    (93,-97,17.2,27,11,6,-37),(142,-131,21,24,11,3.6,-18),
    (166,-126,22.5,24,14,6,22),(205,-120,23,30,16,12,48),
    (234,-82,12.3,26,14,7,65),(41,22,-.4,26,11,4,22),
    (71,37,-2.4,18,9,3,42),(100,52,-1.8,24,16,10,20),
    (113,54.4,-4.65,23,11,4.3,8),(135,56,-4.7,29,10,4,-6),
    (171,46,-4.2,30,10,4,-8),(201,42,-3,25,14,5,-25),
    (237,17,5,24,15,7,-51),(258,-61,9,25,13,7,15),
    (275,-24,7.4,30,14,4,-25),(312,-31,1,33,12,8,2),
    (357,-40,9,24,16,8,-50),(387,-76,15,23,14,7,-45),
    (421,-115,24,32,17,8,-44),(469,-142,32,25,16,7,19),
    (510,-174,39,30,16,8,-18),(566,-127,36,26,15,7,50),
    (582,-77,29,28,16,9,67),(609,-21,14,24,18,6,69),
    (623,29,8,28,16,4,66),(604,58,9,28,15,6,-21),
    (619,93,10,38,17,7,4),(640,78,12,24,17,12,61)]


def fog_material(wilds):
    g=wilds['Graph']('M_RollingMist',dest)
    wilds['props'](g.m,blend_mode=ue.BlendMode.BLEND_ADDITIVE,
                   material_domain=ue.MaterialDomain.MD_VOLUME)
    world=g.node('WorldPosition',-1450,-80)
    space=ue.MaterialPositionTransformSource
    local=g.node('TransformPosition',-1150,-270,transform_source_type=space.TRANSFORMPOSSOURCE_WORLD,
                 transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
    assert lib.connect_material_expressions(world,'',local,'')
    density=g.code(-620,20,1,'Wind shear and curling streamers',"""
        float3 q = L * .02;
        float rim = saturate(1-dot(q,q));
        float3 p = P * .01;
        float2 v = float2(p.x + .46*p.y, p.y - .46*p.x);
        v -= float2(.83,.23)*T;
        float z = p.z + .55*sin(.39*v.y + .18*T) + .32*sin(.8*v.x - .24*T);
        float2 curl = sin(v.yx*float2(.54,.39) + float2(.4,-.28)*T + z*.62);
        v += float2(1.15,-1.65)*curl;
        float band = sin(.67*v.y + .41*v.x + 1.64*z + .27*T);
        float billow = sin(.56*v.x-.32*v.y+.91*z-.11*T);
        float wisp = sin(1.45*v.y + .81*v.x + 3.68*z + 1.88*billow);
        float d = smoothstep(-.50,1.53,band*.79 + billow + .34*wisp);
        return rim*rim*(.0012+.218*d*d);""",
        L=local,P=world,T=g.node('Time',-1110,230))
    g.feed('SUBSURFACE_COLOR',density)
    g.feed('BASE_COLOR',g.node('Constant3Vector',-550,-340,constant=C(.57,.71,.83,1)))
    g.feed('EMISSIVE_COLOR',g.code(-260,230,3,'Cool ambient skylight','return D*float3(.034,.078,.136);',D=density))
    return g.save()


def wet_materials(comp):
    # Retain the authored masks, normals, Pivot Painter wind and distance impostors.
    for i in range(comp.get_num_materials()):
        parent=comp.get_material(i)
        name=parent.get_name()
        if 'imposter' in name.lower():
            continue
        path=dest+'/MI_Rain_'+name
        mi=assets.load_asset(path) if assets.does_asset_exist(path) else assets.duplicate_asset(parent.get_path_name().split('.')[0],path)
        assert mi,path
        keys={str(key) for key in lib.get_scalar_parameter_names(mi)}
        values={}
        for key in ['Bark Roughness','Branch Roughness','Leaf Roughness','Moss Roughness']:
            if key in keys:
                value=lib.get_material_instance_scalar_parameter_value(parent,key)
                values[key]=round(value*.74,4)
                lib.set_material_instance_scalar_parameter_value(mi,key,values[key])
        ue.log(f'WEATHER wet {name} {values}')
        assert values,name
        lib.update_material_instance(mi)
        assert assets.save_loaded_asset(mi,only_if_is_dirty=False)
        comp.set_material(i,mi)


def forest(actors,spawn,asset,thicket):
    rows={k:[] for k in kinds}
    rng=random.Random(796)
    for a in sorted(actors,key=lambda a:a.get_actor_label()):
        if not isinstance(a,ue.StaticMeshActor):
            continue
        c=a.static_mesh_component
        if not c.static_mesh or c.static_mesh.get_name()!='SM_BlackFir':
            continue
        if not c.get_editor_property('visible') and not a.actor_has_tag(proxy_tag):
            continue
        if not a.actor_has_tag(proxy_tag):
            a.tags=list(a.tags)+[proxy_tag]
        # Retain this exact component's collision, transform and navigation contribution.
        c.set_visibility(False)
        c.set_cast_shadow(False)
        a.set_actor_hidden_in_game(True)
        p=a.get_actor_location()
        s=a.get_actor_scale3d().z
        key=rng.choice(kinds+['Column1','Column2'])
        h=min(1.96,max(.94,s*rng.uniform(1.15,1.57))) if key.startswith('Column') else min(2.07,max(.92,s*rng.uniform(1.42,1.85)))
        w=min(h*rng.uniform(.76,1.03),1.68)
        rows[key].append((p.x/100,p.y/100,p.z/100-.58,a.get_actor_rotation().yaw,
                          rng.uniform(-3,3),rng.uniform(-3,3),w,w,h))

    def tree_layer(cls,name,p):
        return spawn(cls,name.replace('Woodland ','Wet stand '),p)
    for key,trees in rows.items():
        comp=thicket['instance_layer'](tree_layer,asset,key,trees,metres=156)
        wet_materials(comp)
        comp.set_editor_property('world_position_offset_disable_distance',4600)
        ue.log(f'WEATHER {key} LODs {comp.static_mesh.get_num_lods()}')



def channel(existing,spawn,asset,level):
    labels={a.get_actor_label():a for a in existing}
    def install(name,material):
        path=dest+'/'+name
        package=out.parents[2]/'Content/Blackpine/Weather'/(name+'.uasset')
        if package.exists() and package.stat().st_mtime>(out/(name+'.fbx')).stat().st_mtime:
            return asset(path)
        mesh=level['import_mesh'](name,out,dest,True)
        mesh.set_material(0,material)
        assert assets.save_loaded_asset(mesh,only_if_is_dirty=False)
        return mesh
    mill=labels['SpillwayMill'].static_mesh_component
    steel=mill.get_material(0)
    mill.set_visibility(False)
    mill.set_cast_shadow(False)
    body=spawn(ue.StaticMeshActor,'Open headworks',V(0,0,0)).static_mesh_component
    body.set_collision_profile_name('NoCollision')
    body.set_static_mesh(install('SM_Headworks',steel))
    runs=labels['Runs'].static_mesh_component
    water=runs.get_material(0)
    runs.set_static_mesh(install('SM_Runs',water))
    runs.set_material(0,water)
    runs.set_collision_profile_name('NoCollision')


def dress(actors,spawn,asset,wilds,thicket,preview):
    existing=actors.get_all_level_actors()
    mist=fog_material(wilds)
    forest(existing,spawn,asset,thicket)
    for i,(x,y,z,dx,dy,dz,yaw) in enumerate(banks):
        a=spawn(ue.StaticMeshActor,f'Wind eddy {i:02}',V(100*x,100*y,100*z),yaw)
        c=a.static_mesh_component
        c.set_collision_profile_name('NoCollision')
        c.set_cast_shadow(False)
        wilds['props'](c,disallow_nanite=True,affect_distance_field_lighting=False,
                       visible_in_ray_tracing=False)
        c.set_static_mesh(asset('/Engine/BasicShapes/Cube'))
        c.set_material(0,mist)
        a.set_actor_scale3d(V(dx,dy,dz))
    if not preview:
        channel(existing,spawn,asset,wilds['level'])


def verify(actors,report,preview):
    labels={a.get_actor_label():a for a in actors}
    proxies=0
    for actor in actors:
        for c in actor.get_components_by_class(ue.StaticMeshComponent):
            if c.static_mesh and c.static_mesh.get_name()=='SM_BlackFir':
                assert not c.get_editor_property('visible'),actor.get_actor_label()
                if actor.actor_has_tag(proxy_tag):
                    assert c.get_collision_enabled()!=ue.CollisionEnabled.NO_COLLISION
                    proxies+=1
    layers={}
    for kind in kinds:
        c=labels['Wet stand '+kind].get_component_by_class(ue.HierarchicalInstancedStaticMeshComponent)
        assert c.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION
        assert c.static_mesh.get_num_lods()>=2
        assert all(c.get_material(i).get_name().startswith('MI_Rain_') or 'imposter' in c.get_material(i).get_name().lower()
                   for i in range(c.get_num_materials()))
        layers[kind]=dict(count=c.get_instance_count(),lods=c.static_mesh.get_num_lods())
    assert proxies==sum(row['count'] for row in layers.values())==458
    for i in range(len(banks)):
        c=labels[f'Wind eddy {i:02}'].static_mesh_component
        assert c.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION
        m=c.get_material(0)
        assert m.get_editor_property('material_domain')==ue.MaterialDomain.MD_VOLUME
        assert m.get_name()=='M_RollingMist' and m.get_editor_property('blend_mode')==ue.BlendMode.BLEND_ADDITIVE
    if not preview:
        assert labels['Open headworks'].static_mesh_component.static_mesh.get_name()=='SM_Headworks'
        assert labels['Runs'].static_mesh_component.static_mesh.get_path_name().startswith(dest+'/SM_Runs.')
    report['weather']=dict(replaced=proxies,layers=layers,eddies=len(banks),visibleBlockoutFirs=0)
