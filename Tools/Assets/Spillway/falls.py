"""Map owner calls these hooks. This file never saves, imports or modifies existing actors."""
import unreal as ue

folder='/Game/Blackpine/Falls/'
anchor=ue.Vector(31500,-4200,0)
layers=['Weirs','Chutes','Lace','Boil','Spindrift','Droplets']
views=[
    ('FallsBridge',(312,-31.95,8.6),(315,-41,3)),
    ('FallsWest',(298,-34.1,7.25),(309,-41.3,4.6)),
    ('FallsPool',(318,-34.8,-.2),(314,-40.7,1.7)),
    ('FallsUnderBridge',(315,-20.5,-1.35),(315,-41,2.6)),
]


def dress(actors,spawn,asset):
    for i,name in enumerate(layers):
        a=spawn(ue.StaticMeshActor,'Spillway '+name,anchor)
        c=a.static_mesh_component
        c.set_static_mesh(asset(folder+'SM_'+name))
        c.set_collision_profile_name('NoCollision')
        c.set_cast_shadow(False)
        if i>=2:
            c.set_editor_property('translucency_sort_priority',i)
        if i>=4:
            c.set_editor_property('bounds_scale',1.7)
    actors.select_nothing()


def verify(all_actors,report):
    found={}
    for a in all_actors:
        label=a.get_actor_label()
        if label not in ['Spillway '+s for s in layers]:
            continue
        name=label.split()[-1]
        assert name not in found and (a.get_actor_location()-anchor).length()<.1,label
        c=a.static_mesh_component
        assert c.static_mesh.get_path_name().split('.')[0]==folder+'SM_'+name
        assert c.get_material(0).get_path_name().split('.')[0]==folder+'M_'+name
        assert c.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION and not c.cast_shadow
        found[name]=c.static_mesh.get_num_triangles(0)
    assert set(found)==set(layers),found
    report['falls']=found
