"""Reference-driven shape fields and coherent strand breakup, applied once per build."""
import math
import bpy
import numpy as np
from mathutils import Vector as V

REVISION=3


def shape(point,form):
    p=point.copy();scale=1.30 if form=='Base' else 1.0
    q=p/scale
    if form=='Base':
        t=max(0,min(1,(-q.y-.218)/.060));t=t*t*(3-2*t)
        q.y+=.016*t
        cheek=math.exp(-((q.y+.235)/.024)**2-((q.z-.181)/.026)**2)
        q.x*=1+.16*cheek
        q.z+=.0025*cheek
    else:
        t=max(0,min(1,(-q.y-.695)/.20));t=t*t*(3-2*t)
        q.y+=.041*t
        cheek=math.exp(-((q.y+.725)/.07)**2-((q.z-.51)/.07)**2)
        q.x*=1+.10*cheek
    return q*scale


def refine_surfaces():
    scene=bpy.context.scene
    if scene.get('surface_pass_revision',0)>=REVISION:return
    if scene.get('surface_pass_revision',0):raise RuntimeError('Rebuild source before applying a newer sculpt pass')
    for obj in bpy.data.objects:
        if obj.type!='MESH' or not obj.name.startswith(('SK_Nibbler_','SOURCE_Continuous','GROOM_Surface_')):continue
        form='Mutant' if 'Mutant' in obj.name else 'Base'
        if obj.data.shape_keys:
            for key in obj.data.shape_keys.key_blocks:
                target_form='Mutant' if key.name in {'Mutation','MutantAnatomy'} else 'Base'
                for vertex in key.data:vertex.co=shape(vertex.co,target_form)
            for vertex,key in zip(obj.data.vertices,obj.data.shape_keys.key_blocks['Basis'].data):vertex.co=key.co
        else:
            for vertex in obj.data.vertices:vertex.co=shape(vertex.co,form)
        if 'rest_position' in obj.data.attributes:
            obj.data.attributes['rest_position'].data.foreach_set('vector',np.array([v.co for v in obj.data.vertices],dtype=np.float32).ravel())
        obj.data.update()
    for obj in bpy.data.objects:
        if obj.type!='CURVES' or not obj.name.startswith('GROOM_'):continue
        data=obj.data;n=len(data.curves);form='Mutant' if obj.name.startswith('GROOM_Mutant') else 'Base'
        is_tail='_Tail' in obj.name;is_ear='_Ear_' in obj.name
        uv=np.empty(n*2,dtype=np.float32);data.attributes['surface_uv_coordinate'].data.foreach_get('vector',uv)
        uv=uv.reshape(n,2).astype(np.float64)
        identity=np.arange(n,dtype=np.float64)*.173 if is_ear else np.round(uv[:,0],6)*2317+np.round(uv[:,1],6)*7919
        def random_field(salt):
            raw=np.sin(identity*12.9898+salt*78.233)*43758.5453
            return raw-np.floor(raw)
        variation=(.72+.50*random_field(1)).astype(np.float32)
        fly=random_field(2)<(.045 if is_tail else .022)
        variation[fly]*=1.45
        for name,target_form in [('position',form),('mutation_position','Mutant')]:
            if name not in data.attributes:continue
            a=np.empty(n*15,dtype=np.float32);data.attributes[name].data.foreach_get('vector',a);a=a.reshape(n,5,3)
            # Apply the same field to grooms/scalps/mesh so the mutation remains attached.
            if not (is_tail or is_ear):
                a=np.array([[shape(V(point),target_form) for point in path] for path in a],dtype=np.float32)
            root=a[:,:1,:].copy();delta=a-root;length=np.linalg.norm(delta[:,-1,:],axis=1)
            d=delta[:,-1,:]/np.maximum(length[:,None],1e-8)
            side=np.cross(d,np.array([0,0,1],dtype=np.float32));side/=np.maximum(np.linalg.norm(side,axis=1)[:,None],1e-7)
            other=np.cross(d,side)
            r=root[:,0,:]/(1.3 if target_form=='Base' else 3.0)
            phase=np.sin(r[:,0]*157+r[:,2]*93)*1.6+np.cos(r[:,1]*147-r[:,2]*63)*1.2
            for j,t in enumerate([0,.25,.5,.75,1]):
                wave=(np.sin(phase+t*5.2)-np.sin(phase))*.10*t
                bend=np.sin(phase*.7)*.20*t*t
                delta[:,j,:]+=side*(wave*length)[:,None]+other*(bend*length)[:,None]
            a=root+delta*variation[:,None,None]
            data.attributes[name].data.foreach_set('vector',a.ravel())
        colors=np.empty(n*3,dtype=np.float32);data.attributes['groom_color'].data.foreach_get('vector',colors);colors=colors.reshape(n,3)
        strength=.73+.47*random_field(3)
        colors*=strength[:,None]
        data.attributes['groom_color'].data.foreach_set('vector',colors.ravel())
        widths=np.empty(n*5,dtype=np.float32);data.attributes['radius'].data.foreach_get('value',widths)
        widths=widths.reshape(n,5)*(.42+.24*random_field(4))[:,None]
        widths[fly]*=.65
        data.attributes['radius'].data.foreach_set('value',widths.ravel())
    # Keep skin away from the white-plastic response of the initial material.
    for name in ['M_Groom_Chestnut','M_Groom_Copper','M_Groom_Underfur','M_Groom_Dark']:
        hair=bpy.data.materials[name].node_tree.nodes.get('Principled Hair BSDF')
        hair.inputs['Roughness'].default_value=.50;hair.inputs['Radial Roughness'].default_value=.57
        tree=bpy.data.materials[name].node_tree
        info=tree.nodes.new('ShaderNodeHairInfo');ramp=tree.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color=(.60,.60,.60,1);ramp.color_ramp.elements[1].color=(1.05,1.05,1.05,1)
        tree.links.new(info.outputs['Intercept'],ramp.inputs[0])
        color=hair.inputs['Color'].links[0].from_socket
        mix=tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
        tree.links.new(color,mix.inputs[1]);tree.links.new(ramp.outputs[0],mix.inputs[2]);tree.links.new(mix.outputs[0],hair.inputs['Color'])
    scene['surface_pass_revision']=REVISION
    print('REFERENCE_SURFACE_PASS',REVISION,flush=True)
