"""Headless Cycles comparisons. Only the rendered frames are written, never the source scenes."""
from pathlib import Path
import json,struct,sys,bpy
import numpy as np
from mathutils import Vector

base=Path('Assets/Creatures/Rigged').resolve()
dest=base/'Quality'
centres={'nibbler_base':(.37,.407,.35),'nibbler_mutated':(.36,.365,.37),
         'springheel':(.365,.205,.35),'bulwark':(.37,.333,.40),
         'gallnut':(.36,.438,.41),'matriarch':(.32,.387,.42)}

def load(path):
    data=path.read_bytes()
    end=20+struct.unpack_from('<I',data,12)[0]
    g=json.loads(data[20:end])
    prim=g['meshes'][0]['primitives'][0]
    def attr(key,cols):
        a=g['accessors'][prim['indices'] if key=='indices' else prim['attributes'][key]]
        v=g['bufferViews'][a['bufferView']]
        return np.frombuffer(data,{5125:'<u4',5123:'<u2',5126:'<f4'}[a['componentType']],a['count']*cols,end+8+v['byteOffset']).reshape(-1,cols)
    def blender(values):
        return values[:,[0,2,1]]*np.array([1,-1,1],np.float32)
    geo=bpy.data.meshes.new('Review')
    faces=attr('indices',1).reshape(-1,3)
    geo.from_pydata(blender(attr('POSITION',3)).tolist(),[],faces.tolist())
    geo.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    tex=attr('TEXCOORD_0',2)[faces]
    tex[:,:,1]=1-tex[:,:,1]
    geo.uv_layers.new(name='UVMap').data.foreach_set('uv',tex.ravel())
    geo.normals_split_custom_set_from_vertices(blender(attr('NORMAL',3)).tolist())
    geo.update()
    return geo

for name in sys.argv[sys.argv.index('--')+1:] or centres:
    bpy.ops.wm.open_mainfile(filepath=str(base/name/(name+'.blend')))
    scene=bpy.context.scene
    skin=bpy.data.objects['SK_'+name]
    mat=skin.data.materials[0]
    skin.modifiers.clear()
    skin.parent=None
    length=json.loads((base/name/'report.json').read_text())['sizeMetres'][1]
    camera=scene.camera
    scene.render.threads=4
    scene.render.resolution_x=560
    scene.render.resolution_y=476
    scene.cycles.samples=6
    scene.render.use_persistent_data=True
    f,h,width=centres[name]
    q=Vector((1,-.75,.115)).to_track_quat('Z','Y')
    camera.location=length*(Vector((.025,-f,h))+q@Vector((0,0,2)))
    camera.rotation_euler=q.to_euler()
    camera.data.ortho_scale=width*length
    for level in ['current','close','standard','far']:
        file=dest/name/(level+'.glb')
        if level=='current':
            file=base/('FirstTurn' if name.startswith('nibbler') else 'HeavyRuntime')/(name+'_motion.glb')
        skin.data=load(file)
        skin.data.materials.append(mat)
        if level=='far':
            camera.data.ortho_scale=1.16*length
            q=Vector((1,-.18,.08)).to_track_quat('Z','Y')
            camera.location=length*(Vector((0,0,.30))+q@Vector((0,0,2)))
            camera.rotation_euler=q.to_euler()
            scene.render.resolution_x=300
            scene.render.resolution_y=220
        scene.render.filepath=str(dest/name/(level+'.png'))
        bpy.ops.render.render(write_still=True)
