"""Build and review Nibbler V2. Original prototype files are never overwritten.

Blender --background --python-exit-code 1 --python build_nibbler.py -- --stage model
Stages: model, bake, animate, render, export, all.
"""
from pathlib import Path
import argparse
import json
import math
import sys
import bpy
from mathutils import Vector as V

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import geometry as geo
import details
import materials as mats
import groom

ROOT=HERE.parents[2]
DEST=ROOT/'Assets/Creatures/NibblerV2'
SOURCE=DEST/'NibblerV2.blend'
PREVIEWS=DEST/'Previews'
TEXTURES=DEST/'Textures'
BASE_SCALE=1.30


def look_at(obj, point):
    obj.rotation_euler=(V(point)-obj.location).to_track_quat('-Z','Y').to_euler()


def body_material_mix(base_maps=None, mutant_maps=None, name='M_Nibbler_MutationSkin'):
    material=bpy.data.materials.get(name)
    if material is None:material=mats.plain_material(name,(.15,.04,.015),.55)
    else:
        material.animation_data_clear();material.node_tree.nodes.clear()
        shader=material.node_tree.nodes.new('ShaderNodeBsdfPrincipled');output=material.node_tree.nodes.new('ShaderNodeOutputMaterial')
        material.node_tree.links.new(shader.outputs[0],output.inputs['Surface'])
    nodes,links=material.node_tree.nodes,material.node_tree.links
    shader=nodes.get('Principled BSDF')
    factor=nodes.new('ShaderNodeValue');factor.name='Mutation';factor.outputs[0].default_value=0
    for channel,target in [('BaseColor','Base Color'),('Roughness','Roughness'),('Normal','Normal')]:
        mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';links.new(factor.outputs[0],mix.inputs[0])
        if base_maps:
            for index,mapping in [(1,base_maps),(2,mutant_maps)]:
                texture=nodes.new('ShaderNodeTexImage');texture.image=bpy.data.images.load(str(mapping[channel]),check_existing=True)
                if texture.image.source=='FILE':texture.image.reload()
                if channel!='BaseColor':texture.image.colorspace_settings.name='Non-Color'
                links.new(texture.outputs['Color'],mix.inputs[index])
        else:
            if channel=='BaseColor':mix.inputs[1].default_value=(.15,.055,.022,1);mix.inputs[2].default_value=(.12,.012,.019,1)
            elif channel=='Roughness':mix.inputs[1].default_value=(.8,.8,.8,1);mix.inputs[2].default_value=(.43,.43,.43,1)
            else:mix.inputs[1].default_value=(.5,.5,1,1);mix.inputs[2].default_value=(.5,.5,1,1)
        if channel=='Normal':
            normal=nodes.new('ShaderNodeNormalMap');links.new(mix.outputs[0],normal.inputs['Color']);links.new(normal.outputs['Normal'],shader.inputs[target])
        else:links.new(mix.outputs[0],shader.inputs[target])
    return material


def bind_mutation_material(material, mesh):
    socket=material.node_tree.nodes['Mutation'].outputs[0]
    curve=socket.driver_add('default_value');driver=curve.driver
    variable=driver.variables.new();variable.name='mutation';variable.type='SINGLE_PROP'
    variable.targets[0].id_type='KEY';variable.targets[0].id=mesh.data.shape_keys
    variable.targets[0].data_path='key_blocks["Mutation"].value'
    driver.expression='mutation'


def studio():
    scene=bpy.context.scene
    scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
    scene.cycles.transparent_max_bounces=32
    scene.render.threads_mode='FIXED';scene.render.threads=12
    scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.world=bpy.data.worlds.new('Studio charcoal');scene.world.use_nodes=True
    world=scene.world.node_tree.nodes['Background'];world.inputs['Color'].default_value=(.025,.032,.04,1);world.inputs['Strength'].default_value=.3
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=-.65
    ground=mats.plain_material('M_StudioGround',(.012,.015,.018),.72)
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0));obj=bpy.context.object;obj.name='STUDIO_Ground';obj.data.materials.append(ground)
    for name,position,energy,size,color in [
        ('Key',(2.8,-3.5,4.5),650,3.5,(1,.92,.84)),
        ('Fill',(-3,-2,2),500,4,(.72,.82,1)),
        ('Rim',(1,3,3.5),700,2.5,(.80,.87,1)),
        ('Face',(-.5,-4,1.5),170,2,(1,.94,.82)),
    ]:
        data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.shape='DISK';data.size=size;data.color=color
        obj=bpy.data.objects.new('STUDIO_'+name,data);scene.collection.objects.link(obj);obj.location=position;look_at(obj,(0,0,.45))
    data=bpy.data.cameras.new('Review lens');camera=bpy.data.objects.new('STUDIO_Camera',data);scene.collection.objects.link(camera)
    data.type='ORTHO';scene.camera=camera


def select_state(state, frame=None):
    if 'STUDIO_Ground' in bpy.data.objects:bpy.data.objects['STUDIO_Ground'].hide_render=False
    for kind in ['Base','Mutant','Transform']:
        obj=bpy.data.objects['SK_Nibbler_'+kind];obj.hide_render=kind.lower()!=state;obj.hide_set(kind.lower()!=state)
    for obj in bpy.data.objects:
        if obj.name.startswith('GROOM_') and not obj.name.startswith('GROOM_Surface_'):
            show=obj.name.startswith('GROOM_'+state.title()+'_');obj.hide_render=not show;obj.hide_set(not show)
        if obj.name.startswith(('SOURCE_','GROOM_Surface_')):obj.hide_render=True;obj.hide_set(True)
    if frame is not None:bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    return bpy.data.objects['SK_Nibbler_'+state.title()]


def frame_camera(obj, view='threequarter'):
    camera=bpy.context.scene.camera
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    corners=[evaluated.matrix_world@V(p) for p in evaluated.bound_box]
    # Strand tips extend beyond the skeletal mesh, especially the tail plume.
    import numpy as np
    for groom_obj in bpy.data.objects:
        if groom_obj.type!='CURVES' or groom_obj.hide_render:continue
        groom_eval=groom_obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        a=np.empty(len(groom_eval.data.points)*3,dtype=np.float32)
        groom_eval.data.attributes['position'].data.foreach_get('vector',a)
        a=a.reshape(-1,3);matrix=np.asarray(groom_eval.matrix_world)
        a=a@matrix[:3,:3].T+matrix[:3,3]
        corners.extend([V(a.min(axis=0)),V(a.max(axis=0))])
    minimum=V(tuple(min(p[i] for p in corners) for i in range(3)));maximum=V(tuple(max(p[i] for p in corners) for i in range(3)))
    center=(minimum+maximum)*.5;extent=maximum-minimum
    direction=V((3.5,-2.6,.7)) if view=='threequarter' else V((3,0,.5)) if view=='side' else V((0,-3,.6))
    if view=='face':
        center=V((0,-.32,.25)) if 'Base' in obj.name else V((0,-.70,.47));camera.data.ortho_scale=.30 if 'Base' in obj.name else .55
        direction=V((2,-3,.7))
    else:camera.data.ortho_scale=max(extent.y,extent.z,extent.x)*1.18
    camera.location=center+direction*max(1,extent.length);look_at(camera,center)


def create_model():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1;scene.render.fps=24
    scene['reference_pack']='Assets/ConceptReferences/SquirrelMutationStudy'
    scene['design']='Cat-sized red squirrel; cream underside; same identity throughout mutation; burgundy keratin; paired shoulder scythes.'
    base_definition=geo.skeleton_definition('base');mutant_definition=geo.skeleton_definition('mutant')
    base_rig=geo.make_rig('Nibbler_Base',base_definition);base_rig.select_set(False)
    mutant_rig=geo.make_rig('Nibbler_Mutant',mutant_definition);mutant_rig.select_set(False)
    transforms=geo.mutation_matrices(base_rig,mutant_rig);geo.transforms_global=transforms
    body_base=mats.shader_material('SOURCE_BaseHide',(.14,.05,.018),.85,'hide')
    body_mutant=mats.shader_material('SOURCE_MutantMuscle',(.145,.016,.023),.44,'flesh')
    body_mix=body_material_mix()
    fur=mats.fur_material(TEXTURES/'T_Squirrel_FurAtlas.png')
    chitin=mats.shader_material('M_Nibbler_Keratin',(.025,.004,.008),.50,'chitin')
    edge=mats.shader_material('M_Nibbler_CollagenEdge',(.15,.055,.045),.52,'horn')
    flesh=mats.shader_material('M_Nibbler_WetTissue',(.13,.009,.018),.28,'flesh')
    horn=mats.shader_material('M_Nibbler_Enamel',(.36,.26,.13),.31,'horn')
    ear=mats.shader_material('M_Nibbler_EarAndPads',(.15,.065,.045),.67,'ear')
    dark=mats.shader_material('M_Nibbler_NoseAndLids',(.021,.012,.009),.4,'hide')
    eye=mats.plain_material('M_Nibbler_ObsidianCornea',(.0014,.001,.0007),.065)
    iris=mats.shader_material('M_Nibbler_AmberIris',(.065,.026,.006),.23,'horn')
    lip=mats.plain_material('M_Nibbler_OralCavity',(.012,.0007,.0015),.38)
    tail_hide=mats.shader_material('M_Nibbler_TailUndercoat',(.10,.025,.008),.9,'hide')
    material_list=[body_mix,fur,chitin,edge,flesh,horn,ear,dark,eye,iris,lip,tail_hide]
    core=geo.continuous_body(base_rig,body_base);core.name='SOURCE_ContinuousAnatomy'
    pair=geo.MeshPair(material_list)
    base_vertices,mutant_vertices,core_weights=geo.add_core(pair,core,transforms,body_mix)
    print('ADDING_FUR',flush=True)
    geo.add_fur(pair,core,mutant_vertices,core_weights,fur,count=14000)
    details.tail_geometry(pair,base_definition,transforms,tail_hide,fur)
    details.pinnae(pair,base_definition,transforms,ear,fur)
    details.facial_detail(pair,transforms,(dark,eye,iris,ear,horn,flesh,lip,fur))
    details.digits(pair,base_definition,transforms,ear,chitin)
    core_faces=[tuple(poly.vertices) for poly in core.data.polygons]
    details.mutant_details(pair,base_definition,mutant_definition,mutant_vertices,core_faces,transforms,chitin,edge,flesh,horn)
    details.reference_refinements(pair,base_definition,mutant_vertices,core_faces,chitin,edge,flesh)
    from armour_details import layered_armour
    layered_armour(pair,base_definition,mutant_definition,chitin,edge)
    details.muscle_fibres(pair,base_definition,mutant_definition,mutant_vertices,core_faces,transforms,flesh,edge)
    base_mesh=pair.mesh('SK_Nibbler_Base','base',base_rig);base_mesh.data.materials[0]=body_base
    mutant_mesh=pair.mesh('SK_Nibbler_Mutant','mutant',mutant_rig);mutant_mesh.data.materials[0]=body_mutant;mutant_mesh.data.materials[11]=flesh
    # Resolve the base form to the cat-sized proportions in the supplied study.
    for obj in [core,base_mesh]:
        for vertex in obj.data.vertices:vertex.co*=BASE_SCALE
    bpy.context.view_layer.objects.active=base_rig;bpy.ops.object.select_all(action='DESELECT');base_rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    for bone in base_rig.data.edit_bones:bone.head*=BASE_SCALE;bone.tail*=BASE_SCALE
    bpy.ops.object.mode_set(mode='OBJECT')
    transform_definition={'root':((0,0,0),(0,0,.05),None)}
    transform_rig=geo.make_rig('Nibbler_Transform',transform_definition);transform_rig.data.bones['root'].use_deform=True
    transition=pair.mesh('SK_Nibbler_Transform','transition')
    if len(transition.data.vertices)!=len(pair.base):raise RuntimeError('Transition correspondence was lost')
    for vertex in transition.data.vertices:vertex.co*=BASE_SCALE
    transition.vertex_groups.clear();group=transition.vertex_groups.new(name='root');group.add(list(range(len(transition.data.vertices))),1,'REPLACE')
    armature=transition.modifiers.new('Transform root','ARMATURE');armature.object=transform_rig;transition.parent=transform_rig
    transition.shape_key_add(name='Basis');mutation=transition.shape_key_add(name='Mutation')
    convulsion=transition.shape_key_add(name='Convulsion')
    for index,(point,target) in enumerate(zip(pair.base,pair.mutant)):
        mutation.data[index].co=target
        amount=.0035*math.sin(point.y*43+point.z*29)
        convulsion.data[index].co=V(point)*BASE_SCALE+V((amount*math.sin(point.y*23),0,amount*.7))
    from spread_folded_detail import spread_folded_detail
    spread_folded_detail(transition,base_rig,mutant_rig)
    bind_mutation_material(body_mix,transition)
    for frame,value in [(1,0),(13,0),(21,.08),(33,.28),(45,.64),(57,.88),(73,1)]:
        mutation.value=value;mutation.keyframe_insert('value',frame=frame)
    for frame,value in [(1,0),(13,.1),(19,1),(24,0),(31,.9),(36,.15),(43,1),(49,0),(59,.3),(73,0)]:
        convulsion.value=value;convulsion.keyframe_insert('value',frame=frame)
    transition.data.shape_keys.animation_data.action.name='A_Nibbler_Transformation_Morphs'
    # A source-only copy retains the continuous anatomical mesh and its shared UVs.
    core.shape_key_add(name='Basis');key=core.shape_key_add(name='MutantAnatomy')
    for vertex,target in zip(key.data,mutant_vertices):vertex.co=target
    core['mutant_material']=body_mutant.name
    from bind_fibres import bind_fibres
    bind_fibres(core,mutant_mesh)
    core.hide_render=True;core.hide_set(True)
    for obj in [base_mesh,mutant_mesh,transition]:
        obj['source_reference']='Assets/ConceptReferences/SquirrelMutationStudy'
        obj['forward_axis']='-Y forward, Z up; metres'
    groom.build_grooms(core,mutant_vertices,core_weights,base_definition,transforms,base_rig,mutant_rig,transition,BASE_SCALE)
    groom.ear_grooms(base_definition,transforms,base_rig,mutant_rig,transition,BASE_SCALE)
    from refine_coat import refine_current_scene
    refine_current_scene()
    from refine_anatomy import refine_anatomy
    refine_anatomy()
    from surface_pass import refine_surfaces
    refine_surfaces()
    from organic_pass import refine_organic
    refine_organic()
    from head_pass import refine_head
    refine_head()
    from face_pass import refine_face
    refine_face()
    from fine_coat import refine_fine_coat
    refine_fine_coat()
    apply_authored_textures()
    studio();select_state('base',1);frame_camera(base_mesh)
    scene.frame_start=1;scene.frame_end=73
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
    print('REFINED_GEOMETRY_SAVED',str(SOURCE),len(pair.base),flush=True)



def apply_authored_textures():
    for material in bpy.data.materials:
        if material.name.startswith(('SOURCE_','M_Nibbler_')):material.use_fake_user=True
    for name,file,scale,belly in [
        ('SOURCE_BaseHide','T_Undercoat_Source.png',12,True),
        ('SOURCE_MutantMuscle','T_Muscle_Source.png',6,False),
        ('M_Nibbler_TailUndercoat','T_Undercoat_Source.png',10,False),
        ('M_Nibbler_WetTissue','T_Muscle_Source.png',6,False),
        ('M_Nibbler_Keratin','T_Keratin_Source.png',5,False),
    ]:
        if name in bpy.data.materials:mats.apply_surface_texture(bpy.data.materials[name],TEXTURES/file,scale,belly)
    for name in ['SOURCE_MutantMuscle','M_Nibbler_WetTissue']:mats.organic_tissue(bpy.data.materials[name])
    mats.surviving_mutant_coat(bpy.data.materials['SOURCE_MutantMuscle'],TEXTURES/'T_Undercoat_Source.png')


def bake_materials():
    scene=bpy.context.scene
    for obj in scene.objects:
        if obj.type=='MESH':obj.hide_render=True;obj.hide_set(True)
    core=bpy.data.objects['SOURCE_ContinuousAnatomy']
    # Bake a clean, unskinned surface. A hidden groom scalp dependency can otherwise
    # leave Cycles with an empty evaluated source and silently produce blank maps.
    def bake_body(state,material,prefix):
        key=core.data.shape_keys.key_blocks['Basis' if state=='base' else 'MutantAnatomy']
        mesh=bpy.data.meshes.new('BAKE_CleanBody')
        mesh.from_pydata([p.co for p in key.data],[],[tuple(p.vertices) for p in core.data.polygons]);mesh.update()
        uv=mesh.uv_layers.new(name='UVMap')
        for i,p in enumerate(core.data.uv_layers.active.data):uv.data[i].uv=p.uv
        for poly in mesh.polygons:poly.use_smooth=True
        obj=bpy.data.objects.new('BAKE_CleanBody',mesh);scene.collection.objects.link(obj);mesh.materials.append(material)
        result=mats.bake_maps(obj,material,TEXTURES,prefix,4096)
        bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
        return result
    base_mat=bpy.data.materials['SOURCE_BaseHide']
    base_maps=bake_body('base',base_mat,'T_Nibbler_BaseBody')
    mutant_mat=bpy.data.materials['SOURCE_MutantMuscle']
    mutant_maps=bake_body('mutant',mutant_mat,'T_Nibbler_MutantBody')
    base_baked=mats.baked_material('M_Nibbler_BaseBody',base_maps,.015)
    mutant_baked=mats.baked_material('M_Nibbler_MutantBody',mutant_maps,.045)
    bpy.data.objects['SK_Nibbler_Base'].data.materials[0]=base_baked
    bpy.data.objects['SK_Nibbler_Mutant'].data.materials[0]=mutant_baked
    mix=body_material_mix(base_maps,mutant_maps,'M_Nibbler_MutationSkin_Baked')
    transition=bpy.data.objects['SK_Nibbler_Transform'];transition.data.materials[0]=mix;bind_mutation_material(mix,transition)
    output={'M_Nibbler_BaseBody':base_maps,'M_Nibbler_MutantBody':mutant_maps}
    # Shared keratin, tooth and tissue maps use continuous tile UVs on detailed geometry.
    for name in ['M_Nibbler_Keratin','M_Nibbler_CollagenEdge','M_Nibbler_WetTissue','M_Nibbler_Enamel','M_Nibbler_EarAndPads','M_Nibbler_NoseAndLids']:
        original=bpy.data.materials[name]
        bpy.ops.mesh.primitive_plane_add(size=1);plane=bpy.context.object;plane.name='BAKE_'+name;plane.data.materials.append(original)
        maps=mats.bake_maps(plane,original,TEXTURES,'T_'+name[2:],2048)
        replacement=mats.baked_material(name+'_PBR',maps,.045 if 'Tissue' in name else 0)
        for obj in scene.objects:
            if obj.type=='MESH' and obj!=plane:
                for slot in obj.material_slots:
                    if slot.material==original:slot.material=replacement
        output[replacement.name]=maps
        bpy.data.objects.remove(plane,do_unlink=True)
    (DEST/'material_maps.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    scene.cycles.samples=48;scene.cycles.use_denoising=True
    select_state('base',1);frame_camera(bpy.data.objects['SK_Nibbler_Base'])
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))


def animate():
    import animate as animation
    result={}
    for state in ['base','mutant']:
        rig=bpy.data.objects['RIG_Nibbler_'+state.title()]
        clips=animation.animate_rig(rig,state)
        rig.animation_data.action=clips[0]['action']
        result[state]=[{k:(v.name if k=='action' else v) for k,v in clip.items()} for clip in clips]
    (DEST/'animation_manifest.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    select_state('base',1)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))


def configure_review_device():
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='HIP';prefs.get_devices()
        discrete=[d for d in prefs.devices if '7900 XTX' in d.name]
        for device in prefs.devices:device.use=device in discrete
        bpy.context.scene.cycles.device='GPU' if discrete else 'CPU'
    except Exception:bpy.context.scene.cycles.device='CPU'


def render_previews():
    configure_review_device()
    scene=bpy.context.scene;scene.render.image_settings.media_type='IMAGE';scene.render.image_settings.file_format='PNG'
    scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.cycles.samples=48
    for state,frame in [('base',1),('transform',38),('mutant',1)]:
        obj=select_state(state,frame)
        for view in ['threequarter','side','face']:
            frame_camera(obj,view)
            scene.render.filepath=str(PREVIEWS/(state+'-'+view+'.png'));bpy.ops.render.render(write_still=True)
            print('REVIEW_RENDERED',state,view,flush=True)
    select_state('base',1);frame_camera(bpy.data.objects['SK_Nibbler_Base'])
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))


def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    parser=argparse.ArgumentParser();parser.add_argument('--stage',default='model',choices=['model','bake','animate','render','export','all'])
    options=parser.parse_args(args)
    DEST.mkdir(parents=True,exist_ok=True);PREVIEWS.mkdir(exist_ok=True);TEXTURES.mkdir(exist_ok=True)
    if options.stage in {'model','all'}:create_model()
    else:bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    if options.stage in {'bake','all'}:bake_materials()
    if options.stage in {'animate','all'}:animate()
    if options.stage in {'render','all'}:render_previews()
    if options.stage in {'export','all'}:
        import export_refined
        export_refined.export_all(DEST)


if __name__=='__main__':main()
