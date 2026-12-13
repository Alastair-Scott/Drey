"""Install and check the powered crossing in the existing forest level."""
from pathlib import Path
import json
import unreal as ue

source = Path(__file__).resolve().parents[2]/'Saved/Blackpine/Spillway'
data = json.loads((source/'assembly.json').read_text())
dest = '/Game/Blackpine/Spillway'
views = [
    ('RelayA',(258,-45,8.2),(249,-51,8.3)),
    ('RelayB',(281,-31,8.2),(291,-24,8.3)),
    ('AtA',(244.4,-50.4,7.76),(249,-50.4,7.76)),
    ('AtB',(286.4,-23.4,7.76),(291,-23.4,7.76)),
    ('Down',(288,-28,8.1),(315,-28,7)),
    ('East',(342,-28,8.1),(315,-28,7)),
    ('Raised',(280,-25,8.1),(298,-28,12.8)),
    ('Side',(303,-6,12),(315,-28,12)),
]


def at(x,y,z):
    return ue.Vector(x*100,y*100,z*100)


def clear_camera(actors):
    # One cosmetic spruce was directly inside the shoulder camera at the new west cabinet.
    layer,=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='Woodland Spruce2']
    comp=layer.get_component_by_class(ue.HierarchicalInstancedStaticMeshComponent)
    rows=[comp.get_instance_transform(i,world_space=True) for i in range(comp.get_instance_count())]
    keep=[t for t in rows if (t.translation-at(245.8431,-51.0488,5.4615)).length()>1]
    if len(keep)!=len(rows):
        # HISM removal can swap the last element. Preserve the authored order for validation.
        assert len(keep)==len(rows)-1
        layer.modify()
        comp.modify()
        comp.clear_instances()
        comp.add_instances(keep,False,True,False)
        ue.log('Spillway cleared one spruce at relay A')


def dress(actors,spawn,asset,level):
    clear_camera(actors)
    existing=actors.get_all_level_actors()
    labels={a.get_actor_label():a for a in existing}
    steel=labels['SpillwayMill'].static_mesh_component.get_material(0)
    signals=labels['Beacons'].static_mesh_component.get_material(0)
    def mesh(name,material,collision):
        obj=level['import_mesh']('SM_'+name,source,dest,visual=not collision)
        obj.set_material(0,material)
        assert ue.EditorAssetLibrary.save_loaded_asset(obj,only_if_is_dirty=False)
        return obj

    mill=labels['SpillwayMill'].static_mesh_component
    mill.set_static_mesh(mesh('BasculeMill',steel,True))
    mill.set_material(0,steel)
    labels['Beacons'].static_mesh_component.set_static_mesh(mesh('BasculeSignals',signals,False))
    proxy=spawn(ue.StaticMeshActor,'Bridge collision',at(0,0,0))
    c=proxy.static_mesh_component
    c.set_static_mesh(mesh('BridgeCollision',steel,True))
    c.set_visibility(False)
    c.set_cast_shadow(False)
    proxy.set_actor_hidden_in_game(True)
    for name,xyz in data['hinges'].items():
        actor=spawn(ue.StaticMeshActor,name,at(*xyz))
        actor.tags=list(actor.tags)+['Blackpine.'+name]
        c=actor.static_mesh_component
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_collision_profile_name('NoCollision')
        c.set_static_mesh(mesh(name,steel,False))
    gear=sorted((a for a in existing if a.get_actor_label().startswith('Switchgear')),
                key=lambda a:a.get_actor_location().x)
    assert len(gear)==2
    for letter,(x,y),panel in zip('AB',data['cabinets'],gear):
        key='Relay_'+letter
        labels['BP_'+key].set_actor_location(at(*data['markers'][key]),False,True)
        labels['Sign '+letter].set_actor_location(at(x-.70,y,7.38),False,True)
        origin,extent=panel.get_actor_bounds(False)
        panel.set_actor_location(panel.get_actor_location()+at(x,y+1,6)-origin+ue.Vector(0,0,extent.z),False,True)
        for side in [-1,1]:
            board=spawn(ue.TextRenderActor,'Relay '+letter+(' west' if side<0 else ' east'),
                        at(x+side*.125,y,10),180 if side<0 else 0)
            text=board.get_component_by_class(ue.TextRenderComponent)
            text.set_horizontal_alignment(ue.HorizTextAligment.EHTA_CENTER)
            text.set_vertical_alignment(ue.VerticalTextAligment.EVRTA_TEXT_CENTER)
            text.set_text(ue.Text(letter))
            text.set_world_size(131)
            text.set_collision_profile_name('NoCollision')
    for n,(x,y,z,color,_,_) in enumerate(data['lights'],6):
        a=labels[f'Lamp_{n:02}']
        a.set_actor_location(at(x,y,z),False,True)
        c=a.get_component_by_class(ue.PointLightComponent)
        hue=(1,.015,.003,1) if color[1]<.1 else (1,.235,.038,1)
        c.set_light_color(ue.LinearColor(*hue))
        c.set_intensity(104 if n<8 else 180 if n<16 else 142)
        c.set_attenuation_radius(980 if n<8 else 1550)
        c.set_editor_property('volumetric_scattering_intensity',.14)


def pose(actors,pitch):
    for name,d in [('BridgeWest',1),('BridgeEast',-1)]:
        leaf,=[a for a in actors.get_all_level_actors() if a.actor_has_tag('Blackpine.'+name)]
        if pitch:
            assert abs(leaf.get_actor_rotation().pitch)<.01, name+' not saved down'
        leaf.set_actor_rotation(ue.Rotator(pitch=pitch*d),False)


def verify(all_actors,path,report):
    labels={a.get_actor_label():a for a in all_actors}
    for name,xyz in data['hinges'].items():
        actor,=[a for a in all_actors if a.actor_has_tag('Blackpine.'+name)]
        assert actor.get_actor_label()==name
        assert (actor.get_actor_location()-at(*xyz)).length()<.1
        assert (actor.get_actor_scale3d()-ue.Vector(1,1,1)).length()<.001
        r=actor.get_actor_rotation()
        assert abs(r.yaw)+abs(r.pitch)+abs(r.roll)<.01
        c=actor.static_mesh_component
        assert c.get_editor_property('mobility')==ue.ComponentMobility.MOVABLE
        assert c.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION
        bounds=c.static_mesh.get_bounds()
        d=1 if name=='BridgeWest' else -1
        assert abs(bounds.origin.x-d*950)<2 and abs(bounds.box_extent.x-950)<2, str(bounds)
    proxy=labels['Bridge collision'].static_mesh_component
    assert not proxy.get_editor_property('visible')
    assert proxy.get_collision_enabled()!=ue.CollisionEnabled.NO_COLLISION
    for n,p in enumerate(data['lights'],6):
        assert (labels[f'Lamp_{n:02}'].get_actor_location()-at(*p[:3])).length()<1
    for letter,(x,y) in zip('AB',data['cabinets']):
        assert (labels['Sign '+letter].get_actor_location()-at(x-.7,y,7.38)).length()<1
    a,b=[(x-2,y,6) for x,y in data['cabinets']]
    path('A to B',a,b)
    path('B to A',b,a)
    path('B onto bridge',b,(315,-28,6))
    path('Across leaves',(293,-28,6),(338,-28,6))
    assert 45<=report['paths']['A to B']<=55
    assert 45<=report['paths']['B to A']<=55
    report['bridge']=data['hinges']
