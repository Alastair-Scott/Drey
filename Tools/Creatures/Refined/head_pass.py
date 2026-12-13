"""Taper red-squirrel pinnae and restore dark claws while preserving ear-groom morphs."""
import bpy,numpy as np
from mathutils import Vector as V


def refine_head():
    scene=bpy.context.scene
    if scene.get('head_pass_revision')==1:return
    heights={};centers={}
    for form in ['Base','Mutant']:
        obj=bpy.data.objects['SK_Nibbler_'+form];rig=bpy.data.objects['RIG_Nibbler_'+form]
        for side in ['L','R']:
            name='ear.'+side;center=rig.data.bones[name].head_local.copy();centers[(form,side)]=center
            group=obj.vertex_groups[name].index
            ids=[v.index for v in obj.data.vertices if any(g.group==group and g.weight>.5 for g in v.groups)]
            heights[(form,side)]=max(obj.data.vertices[i].co.z-center.z for i in ids)
    def ear(point,form):
        side='L' if point.x>=0 else 'R';c=centers[(form,side)];h=heights[(form,side)]
        p=point.copy();t=max(0,min(1,(p.z-c.z)/h))
        p.x=c.x+(p.x-c.x)*(.77-.22*t*t)
        p.z=c.z+(p.z-c.z)*1.30
        return p
    mutant=bpy.data.objects['SK_Nibbler_Mutant']
    dark_claws=set()
    group_names={g.index:g.name for g in mutant.vertex_groups}
    for poly in mutant.data.polygons:
        if poly.material_index==2 and all(any('paw.' in group_names[g.group] and g.weight>.5 for g in mutant.data.vertices[i].groups) for i in poly.vertices):dark_claws.update(poly.vertices)
    for form in ['Base','Mutant','Transform']:
        obj=bpy.data.objects['SK_Nibbler_'+form];mesh=obj.data
        ear_ids={i for p in mesh.polygons if p.material_index==6 for i in p.vertices}
        if form=='Transform':
            surfaces=[('Base',mesh.shape_keys.key_blocks['Basis'].data),('Mutant',mesh.shape_keys.key_blocks['Mutation'].data),('Base',mesh.shape_keys.key_blocks['Convulsion'].data)]
        else:surfaces=[(form,mesh.vertices)]
        for target,vertices in surfaces:
            for i in ear_ids:
                p=vertices[i].co;c=centers[(target,'L' if p.x>=0 else 'R')]
                if p.z>c.z-.005 and abs(p.y-c.y)<(.07 if target=='Base' else .18):vertices[i].co=ear(p,target)
        if form=='Transform':
            for v,basis in zip(mesh.vertices,mesh.shape_keys.key_blocks['Basis'].data):v.co=basis.co
        for poly in mesh.polygons:
            if poly.material_index!=2:continue
            if form!='Base':claw=all(i in dark_claws for i in poly.vertices)
            else:
                names={g.index:g.name for g in obj.vertex_groups}
                claw=all(any('paw.' in names[g.group] and g.weight>.5 for g in mesh.vertices[i].groups) for i in poly.vertices)
            if claw:poly.material_index=7
        mesh.update()
    for obj in bpy.data.objects:
        if obj.type!='CURVES' or '_Ear_' not in obj.name:continue
        form='Mutant' if obj.name.startswith('GROOM_Mutant') else 'Base'
        for attr,target in [('position',form),('mutation_position','Mutant')]:
            if attr not in obj.data.attributes:continue
            data=obj.data.attributes[attr].data;a=np.empty(len(data)*3,dtype=np.float32);data.foreach_get('vector',a)
            a=np.array([ear(V(p),target) for p in a.reshape(-1,3)],dtype=np.float32);data.foreach_set('vector',a.ravel())
    material=bpy.data.materials['M_Nibbler_EarAndPads'];nodes=material.node_tree.nodes;links=material.node_tree.links
    if not nodes.get('PinnaPigment'):
        shader=nodes.get('Principled BSDF');coords=nodes.new('ShaderNodeTexCoord');separate=nodes.new('ShaderNodeSeparateXYZ');links.new(coords.outputs['UV'],separate.inputs[0])
        ramp=nodes.new('ShaderNodeValToRGB');ramp.name='PinnaPigment'
        ramp.color_ramp.elements[0].position=.35;ramp.color_ramp.elements[0].color=(.095,.034,.019,1)
        ramp.color_ramp.elements[1].position=.94;ramp.color_ramp.elements[1].color=(.024,.009,.004,1)
        links.new(separate.outputs['Y'],ramp.inputs[0]);links.new(ramp.outputs[0],shader.inputs['Base Color'])
        for link in list(shader.inputs['Roughness'].links):links.remove(link)
        shader.inputs['Roughness'].default_value=.79;shader.inputs['Subsurface Weight'].default_value=.02
    for form in ['Base','Mutant','Transform']:bpy.data.objects['SK_Nibbler_'+form].data.materials[6]=material
    scene['head_pass_revision']=1
    print('TAPERED_PINNAE_DARK_CLAWS_APPLIED',flush=True)
