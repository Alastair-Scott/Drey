"""Render matched original and grey Cycles frames. No .blend writes."""
import bpy, sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from palette import forms, coat, chroma, gold, epsilon, luma

def recolour(mat,form):
    red,matte,strength,response=coat[form]
    tree=mat.node_tree
    shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    source=shader.inputs['Base Color'].links[0].from_socket
    orm=shader.inputs['Roughness'].links[0].from_socket
    def node(kind,*inputs,**kwargs):
        n=tree.nodes.new('ShaderNode'+kind)
        for key,value in kwargs.items():
            setattr(n,key,value)
        for i,v in enumerate(inputs):
            if isinstance(v,bpy.types.NodeSocket):
                tree.links.new(v,n.inputs[i])
            else:
                n.inputs[i].default_value=v
        return n
    def math(op,*args):
        return node('Math',*args,operation=op).outputs[0]
    def smooth(value,limits):
        return node('MapRange',value,*limits,0.,1.,interpolation_type='SMOOTHSTEP').outputs[0]
    rgb=node('SeparateColor',source)
    r,g,b=[math('SQRT',o) for o in rgb.outputs[:3]]
    delta=math('SUBTRACT',r,b)
    hue=math('DIVIDE',math('SUBTRACT',g,b),math('MAXIMUM',delta,epsilon))
    sat=math('DIVIDE',delta,math('MAXIMUM',r,epsilon))
    mask=math('MULTIPLY',smooth(hue,red),math('SUBTRACT',1.,smooth(hue,gold)))
    mask=math('MULTIPLY',mask,smooth(sat,chroma))
    mask=math('MULTIPLY',mask,smooth(orm,matte))
    mask=math('MULTIPLY',mask,strength)
    y=node('VectorMath',source,luma,operation='DOT_PRODUCT').outputs['Value']
    grey=node('VectorMath',y,response,operation='MULTIPLY').outputs[0]
    result=node('MixRGB',mask,source,grey)
    tree.links.new(result.outputs[0],shader.inputs['Base Color'])

root=Path('Assets/Creatures/Rigged').resolve()
dest=root/'Coats'/'Review'
dest.mkdir(parents=True,exist_ok=True)
shots={'Mutant':('Attack',34),'Springheel':('Vault',83),'Bulwark':('Pursuit',37),'Gallnut':('PouchHeave',112)}
for form in sys.argv[sys.argv.index('--')+1:] or forms:
    name=forms[form]
    clip,tick=shots[form]
    bpy.ops.wm.open_mainfile(filepath=str(root/name/(name+'.blend')))
    scene=bpy.context.scene
    scene.render.threads=4
    scene.render.resolution_x=810
    scene.render.resolution_y=540
    scene.cycles.samples=5
    scene.render.fps=100
    scene.frame_set(0)
    existing=set(scene.objects)
    mat=bpy.data.objects['SK_'+name].data.materials[0]
    bpy.ops.import_scene.gltf(filepath=str(root/'Quality'/name/'close.glb'),bone_heuristic='BLENDER')
    skin,=[o for o in scene.objects if o.type=='MESH' and o not in existing and o.find_armature()]
    skin.data.materials[0]=mat
    for original in existing:
        if original.type=='MESH':
            original.hide_render=True
    rig=skin.find_armature()
    rig.animation_data.use_nla=False
    act,=[a for a in bpy.data.actions if a.name.startswith(clip)]
    rig.animation_data.action=act
    scene.frame_set(tick)
    obj=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    rot=Vector((1,-.35,.08)).to_track_quat('Z','Y')
    bbox=[rot.inverted()@(obj.matrix_world@Vector(p)) for p in obj.bound_box]
    mid=rot@(sum(bbox,Vector())/8)
    scene.camera.location=mid+rot@Vector((0,0,18))
    scene.camera.rotation_euler=rot.to_euler()
    scene.camera.data.ortho_scale=1.06*max((max(col)-min(col))*scale for col,scale in zip(zip(*bbox),[1,1.5]))
    for version in ['Original','Grey']:
        scene.render.filepath=str(dest/(form+version+'.png'))
        if version=='Grey':
            recolour(mat,form)
        elif Path(scene.render.filepath).exists():
            continue
        bpy.ops.render.render(write_still=True)
