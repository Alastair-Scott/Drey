"""Natural cream coat, explicit strand colour shading and dark keratin claws."""
from pathlib import Path
import sys,random
import bpy,numpy as np
here=Path(__file__).resolve().parent

def refine_current_scene():
    rng=random.Random(44731)
    palette=['M_Groom_Chestnut','M_Groom_Copper','M_Groom_Underfur','M_Groom_Dark']
    colors=[(.10,.026,.008),(.18,.047,.013),(.57,.49,.37),(.035,.010,.004)]
    for name,color in zip(palette,colors):
     mat=bpy.data.materials[name];hair=mat.node_tree.nodes.get('Principled Hair BSDF');hair.inputs['Color'].default_value=(*color,1)
     attribute=mat.node_tree.nodes.new('ShaderNodeAttribute');attribute.attribute_name='groom_color';mat.node_tree.links.new(attribute.outputs['Color'],hair.inputs['Color'])
    base=bpy.data.objects['GROOM_Base_Body'].data;count=len(base.curves)
    positions=np.empty(len(base.points)*3,dtype=np.float32);base.attributes['position'].data.foreach_get('vector',positions)
    roots=positions.reshape(-1,5,3)[:,0,:]/1.30
    indices=np.empty(count,dtype=np.int32);base.attributes['material_index'].data.foreach_get('value',indices)
    def soft(value):return max(0,min(1,value))**2*(3-2*max(0,min(1,value)))
    for i,(x,y,z) in enumerate(roots):
        bib=soft((.05-abs(x))/.025)*soft((-.075-y)/.065)*soft((.215-z)/.045)
        belly=soft((.06-abs(x))/.03)*soft((.16-z)/.035)*soft((.13-y)/.055)
        muzzle=soft((-y-.23)/.025)*soft((.19-z)/.02)
        indices[i]=2 if rng.random()<max(bib,belly,muzzle) else rng.choices([0,1,3],[.58,.31,.11])[0]
    uv=np.empty(count*2,dtype=np.float32);base.attributes['surface_uv_coordinate'].data.foreach_get('vector',uv)
    lookup={tuple(np.round(p,6)):int(c) for p,c in zip(uv.reshape(-1,2),indices)}
    for obj in bpy.data.objects:
        if obj.type!='CURVES' or not obj.name.startswith('GROOM_'):continue
        data=obj.data;n=len(data.curves);idx=np.empty(n,dtype=np.int32);data.attributes['material_index'].data.foreach_get('value',idx)
        if obj.name.endswith('_Body'):
            u=np.empty(n*2,dtype=np.float32);data.attributes['surface_uv_coordinate'].data.foreach_get('vector',u)
            idx=np.array([lookup.get(tuple(np.round(p,6)),int(old)) for p,old in zip(u.reshape(-1,2),idx)],dtype=np.int32)
            for attribute in ['position','mutation_position']:
                if attribute not in data.attributes:continue
                p=np.empty(len(data.points)*3,dtype=np.float32);data.attributes[attribute].data.foreach_get('vector',p);p=p.reshape(-1,5,3)
                p=p[:,:1,:]+(p-p[:,:1,:])*.8
                data.attributes[attribute].data.foreach_set('vector',p.ravel())
        data.attributes['material_index'].data.foreach_set('value',idx);data.attributes['groom_group_id'].data.foreach_set('value',idx)
        data.attributes['groom_color'].data.foreach_set('vector',np.array([colors[i] for i in idx],dtype=np.float32).ravel())
    for state in ['Base','Mutant','Transform']:
        mesh=bpy.data.objects['SK_Nibbler_'+state]
        for p in mesh.data.polygons:
            if p.material_index==5 and max(mesh.data.vertices[i].co.z for i in p.vertices)<(.16 if state=='Mutant' else .08):p.material_index=2
        if state=='Base':
            mat=bpy.data.materials.new('M_Nibbler_BaseMouth');mat.use_nodes=True
            mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.28,.20,.12,1);mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.7
            mesh.data.materials[4]=mat
