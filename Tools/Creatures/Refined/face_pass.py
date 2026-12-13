"""Seat normal-form eyes within the skull and keep the unmutated mouth closed."""
import bpy,math
from mathutils import Vector as V


def refine_face():
    scene=bpy.context.scene
    if scene.get('face_pass_revision')==1:return
    scale=1.30
    for form in ['Base','Transform']:
        obj=bpy.data.objects['SK_Nibbler_'+form];mesh=obj.data
        eye_ids={i for p in mesh.polygons if p.material_index in {7,8,9} for i in p.vertices}
        teeth={i for p in mesh.polygons if p.material_index==5 for i in p.vertices}
        surfaces=[mesh.vertices] if form=='Base' else [mesh.shape_keys.key_blocks['Basis'].data,mesh.shape_keys.key_blocks['Convulsion'].data]
        for vertices in surfaces:
            for i in eye_ids:
                p=vertices[i].co
                side=1 if p.x>0 else -1;center=V((side*.031,-.212,.2145))*scale
                if (p-center).length<.020:
                    p=center+(p-center)*.95;p.x-=side*.0017*scale;p.y+=.0005*scale
                    vertices[i].co=p
                elif p.y<-.325 and abs(p.x)<.018 and .220<p.z<.252:
                    relative=max(-1,min(1,(p.z-.181*scale)/(.0055*scale)))
                    p.x*=.85+.15*relative;p.z=.181*scale+(p.z-.181*scale)*.87
            center=V((0,-.242,.177))*scale
            for i in teeth:vertices[i].co=center+(vertices[i].co-center)*.055
        if form=='Transform':
            for vertex,basis in zip(mesh.vertices,mesh.shape_keys.key_blocks['Basis'].data):vertex.co=basis.co
        mesh.update()
    scene['face_pass_revision']=1
    print('SEATED_EYES_CLOSED_NORMAL_MOUTH',flush=True)
