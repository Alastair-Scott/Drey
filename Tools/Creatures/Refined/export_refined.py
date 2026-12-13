"""Export skinned assets, animation, morphs and native strand caches for Unreal."""
from pathlib import Path
import json
import bpy
import build_nibbler as build
from groom_export import export_groom


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:obj.hide_set(False);obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]


def mesh_copy(source):
    obj=source.copy();obj.data=source.data.copy();bpy.context.collection.objects.link(obj)
    obj.name=source.name+'_Export'
    for modifier in list(obj.modifiers):
        if modifier.type!='ARMATURE':obj.modifiers.remove(modifier)
    select([obj])
    # Edit-mode deletion preserves every shape key and its vertex correspondence.
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='DESELECT');bpy.ops.object.mode_set(mode='OBJECT')
    for polygon in obj.data.polygons:polygon.select=polygon.material_index==1
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.delete(type='FACE');bpy.ops.object.mode_set(mode='OBJECT')
    return obj


def fbx(path,objects,animation=False):
    select(objects)
    bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'ARMATURE','MESH'},
        use_mesh_modifiers=False,add_leaf_bones=False,armature_nodetype='NULL',use_armature_deform_only=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Y',axis_up='Z',
        bake_anim=animation,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,
        bake_anim_simplify_factor=0,bake_anim_step=1,use_tspace=True,mesh_smooth_type='FACE',path_mode='RELATIVE')


def export_all(dest,skip_grooms=False,groom_parts=None):
    dest=Path(dest);folder=dest/'Exports';folder.mkdir(exist_ok=True)
    clips=json.loads((dest/'animation_manifest.json').read_text())
    manifest={'fps':24,'units':'metres','meshes':{},'grooms':{},'clips':clips,'transform_frames':[1,73]}
    scene=bpy.context.scene
    morphs=bpy.data.objects['SK_Nibbler_Transform'].data.shape_keys
    samples={'times':[(f-1)/24 for f in range(1,74)],'curves':{'Mutation':[],'Convulsion':[]}}
    for frame in range(1,74):
        scene.frame_set(frame)
        for name in samples['curves']:samples['curves'][name].append(float(morphs.key_blocks[name].value))
    (dest/'mutation_samples.json').write_text(json.dumps(samples,indent=2))
    for rig in [o for o in bpy.data.objects if o.type=='ARMATURE']:
        if rig.animation_data:rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis.identity()
    scene.frame_set(1)
    for state in ['Base','Mutant','Transform']:
        rig=bpy.data.objects['RIG_Nibbler_'+state]
        original=bpy.data.objects['SK_Nibbler_'+state]
        obj=mesh_copy(original)
        if obj.data.shape_keys:
            obj.data.shape_keys.animation_data_clear()
            for key in obj.data.shape_keys.key_blocks:key.value=0
        path=folder/('SK_Nibbler_'+state+'.fbx');fbx(path,[rig,obj])
        manifest['meshes'][state]={'fbx':path.name,'vertices':len(obj.data.vertices),'materials':[m.name if m else '' for m in obj.data.materials]}
        for clip in clips.get(state.lower(),[]):
            action=bpy.data.actions[clip['action']];rig.animation_data_create();rig.animation_data.action=action
            scene.frame_start=clip['start_frame'];scene.frame_end=clip['end_frame'];scene.frame_set(scene.frame_start)
            path=folder/('A_Nibbler_'+state+'_'+clip['name']+'.fbx');fbx(path,[rig],True);clip['fbx']=path.name
        if state=='Transform':
            scene.frame_start=1;scene.frame_end=73
            rig.animation_data_create();action=bpy.data.actions.new('A_Nibbler_TransformRoot');rig.animation_data.action=action
            for frame in [1,73]:rig.pose.bones['root'].keyframe_insert('location',frame=frame)
            obj.data.shape_keys.animation_data_create();obj.data.shape_keys.animation_data.action=bpy.data.actions['A_Nibbler_Transformation_Morphs']
            path=folder/'A_Nibbler_Transformation.fbx';fbx(path,[rig,obj],True)
        if rig.animation_data:rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis.identity()
        bpy.data.objects.remove(obj,do_unlink=True)
        scene.frame_set(1)
        manifest['grooms'][state]=[]
        for part in ['Body','Tail','Ear_L','Ear_R']:
            hair=bpy.data.objects['GROOM_'+state+'_'+part]
            path=folder/('GROOM_'+state+'_'+part+'.abc')
            select([hair]);bpy.context.view_layer.update()
            unchanged=skip_grooms or (groom_parts is not None and part not in groom_parts)
            if not (unchanged and path.exists()):export_groom(hair,path,1,73 if state=='Transform' else 1)
            manifest['grooms'][state].append({'part':part,'abc':path.name,'strands':hair['strand_count'],'points_per_strand':13 if part=='Tail' else 9})
            print('GROOM_EXPORTED',state,part,path.stat().st_size,flush=True)
    (dest/'export_manifest.json').write_text(json.dumps(manifest,indent=2))
    print('NIBBLER_EXPORT_COMPLETE',flush=True)
