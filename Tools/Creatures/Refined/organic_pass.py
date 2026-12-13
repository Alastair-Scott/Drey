"""Lower the paired scythes and sculpt anatomical muscle relief without losing morph correspondence."""
import math
import bpy,numpy as np
from mathutils import Vector as V,Matrix
import geometry as geo


def tissue(points):
    p=np.asarray(points,dtype=np.float32).copy();offset=np.zeros_like(p)
    definition=geo.skeleton_definition('mutant')
    for side in ['L','R']:
        for chain in ['front','hind']:
            for part in ['upper','lower']:
                name=f'{chain}_{part}.{side}';head,tail,_=definition[name]
                h=np.array(head);axis=np.array(tail)-h;length=np.linalg.norm(axis);direction=axis/length
                t=((p-h)@direction)/length
                center=h+np.clip(t,0,1)[:,None]*axis
                radial=p-center;distance=np.linalg.norm(radial,axis=1);normal=radial/np.maximum(distance[:,None],1e-7)
                tangent=np.cross(direction,np.array([1,0,0]));tangent/=np.linalg.norm(tangent);cross=np.cross(direction,tangent)
                angle=np.arctan2(normal@cross,normal@tangent)
                envelope=np.sin(np.clip(t,0,1)*math.pi)**2*np.exp(-((distance-.045)/.045)**4)
                envelope*=np.clip((p[:,2]-.11)/.10,0,1)
                bundles=.0038*np.cos(angle*3+t*3.2)+.0013*np.sin(angle*9+t*5+np.sin(t*13))
                offset+=normal*(envelope*bundles)[:,None]
    # Broad oblique flank relief follows the chest instead of a uniform smooth cylinder.
    radial=np.column_stack([p[:,0],np.zeros(len(p)),(p[:,2]-.52)*.72]);radius=np.linalg.norm(radial,axis=1)
    normal=radial/np.maximum(radius[:,None],1e-7);angle=np.arctan2(radial[:,2],np.abs(radial[:,0])+1e-7)
    mask=np.clip((p[:,1]+.40)/.13,0,1)*np.clip((.43-p[:,1])/.13,0,1)*np.clip((p[:,2]-.37)/.08,0,1)
    mask*=np.exp(-((radius-.125)/.10)**4)
    relief=.003*np.sin(p[:,1]*25+angle*3)+.0015*np.sin(p[:,1]*61-angle*7)
    offset+=normal*(mask*relief)[:,None]
    return p+offset


def read_coords(vertices):
    a=np.empty(len(vertices)*3,dtype=np.float32);vertices.foreach_get('co',a);return a.reshape(-1,3)


def refine_organic():
    scene=bpy.context.scene
    if scene.get('organic_pass_revision')==1:return
    mutant=bpy.data.objects['SK_Nibbler_Mutant'];transition=bpy.data.objects['SK_Nibbler_Transform']
    assert len(mutant.data.vertices)==len(transition.data.vertices)
    rig=bpy.data.objects['RIG_Nibbler_Mutant'];rig.animation_data_clear()
    for bone in rig.pose.bones:bone.matrix_basis.identity()
    old={b.name:(b.matrix_local.copy(),b.length) for b in rig.data.bones if b.name.startswith('aux_')}
    bpy.ops.object.select_all(action='DESELECT');rig.hide_set(False);rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for sign,side in [(1,'L'),(-1,'R')]:
        points=[(sign*.13,-.26,.54),(sign*.35,-.29,.48),(sign*.43,-.55,.40),(sign*.33,-.92,.03)]
        for i,part in enumerate(['upper','lower','blade']):
            bone=rig.data.edit_bones[f'aux_{part}.{side}'];bone.head=points[i];bone.tail=points[i+1]
    bpy.ops.object.mode_set(mode='OBJECT')
    maps={name:rig.data.bones[name].matrix_local@Matrix.Diagonal((1,rig.data.bones[name].length/length,1,1))@matrix.inverted() for name,(matrix,length) in old.items()}
    main=read_coords(mutant.data.vertices);moved=main.copy()
    names={g.index:g.name for g in mutant.vertex_groups}
    for v in mutant.data.vertices:
        if any(names[g.group] in maps for g in v.groups):
            moved[v.index]=sum(((maps[names[g.group]]@v.co if names[g.group] in maps else v.co)*g.weight for g in v.groups),V((0,0,0)))
    mask=np.zeros(len(main),dtype=bool)
    for poly in mutant.data.polygons:
        if poly.material_index in {0,3,4}:mask[list(poly.vertices)]=True
    # Extra limbs retain their own shaped keratin and joint tissue.
    for v in mutant.data.vertices:
        if any(names[g.group].startswith('aux_') for g in v.groups):mask[v.index]=False
    moved[mask]=tissue(moved[mask]);mutant.data.vertices.foreach_set('co',moved.ravel());mutant.data.update()
    transition.data.shape_keys.key_blocks['Mutation'].data.foreach_set('co',moved.ravel())
    core=bpy.data.objects['SOURCE_ContinuousAnatomy'];target=core.data.shape_keys.key_blocks['MutantAnatomy'].data
    target.foreach_set('co',tissue(read_coords(target)).ravel())
    scalp=bpy.data.objects['GROOM_Surface_Mutant_Body'];a=tissue(read_coords(scalp.data.vertices));scalp.data.vertices.foreach_set('co',a.ravel());scalp.data.attributes['rest_position'].data.foreach_set('vector',a.ravel());scalp.data.update()
    for name,attribute in [('GROOM_Mutant_Body','position'),('GROOM_Transform_Body','mutation_position')]:
        curves=bpy.data.objects[name].data;data=curves.attributes[attribute].data
        a=np.empty(len(data)*3,dtype=np.float32);data.foreach_get('vector',a);data.foreach_set('vector',tissue(a.reshape(-1,3)).ravel())
    from bind_fibres import bind_fibres
    bind_fibres(core,mutant)
    scene['organic_pass_revision']=1
    print('ORGANIC_SCULPT_AND_LOWER_SCYTHES_APPLIED',flush=True)
