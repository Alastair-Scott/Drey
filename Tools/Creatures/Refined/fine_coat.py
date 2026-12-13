"""Separate fine underfur from sparse guard strands using stable strand identities."""
import bpy,numpy as np


def refine_fine_coat():
    scene=bpy.context.scene
    if scene.get('fine_coat_revision')==1:return
    for obj in bpy.data.objects:
        if obj.type!='CURVES' or not obj.name.startswith('GROOM_'):continue
        data=obj.data;n=len(data.curves);uv=np.empty(n*2,dtype=np.float32)
        data.attributes['surface_uv_coordinate'].data.foreach_get('vector',uv);uv=uv.reshape(n,2).astype(np.float64)
        identity=np.arange(n)*.173 if '_Ear_' in obj.name else np.round(uv[:,0],6)*2317+np.round(uv[:,1],6)*7919
        noise=np.sin(identity*9.917+37.17)*61731.371;noise-=np.floor(noise)
        guard=noise>.73;tail='_Tail' in obj.name;ear='_Ear_' in obj.name
        length=np.where(guard,1.10 if tail else 1.12,.86 if tail else .72).astype(np.float32)
        if ear:length=np.where(guard,1.0,.92).astype(np.float32)
        for name in ['position','mutation_position']:
            if name not in data.attributes:continue
            a=np.empty(n*15,dtype=np.float32);data.attributes[name].data.foreach_get('vector',a);a=a.reshape(n,5,3)
            root=a[:,:1,:].copy();a=root+(a-root)*length[:,None,None]
            data.attributes[name].data.foreach_set('vector',a.ravel())
        a=np.empty(n*5,dtype=np.float32);data.attributes['radius'].data.foreach_get('value',a)
        a=a.reshape(n,5)*np.where(guard,.55,.26)[:,None]
        data.attributes['radius'].data.foreach_set('value',a.ravel())
    scene['fine_coat_revision']=1
    print('FINE_UNDERFUR_AND_GUARD_HAIRS_APPLIED',flush=True)
