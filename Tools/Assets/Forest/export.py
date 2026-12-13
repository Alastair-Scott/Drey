"""Blender 5.2. Export single-section UE meshes and a studio contact sheet for silhouette checks."""
from pathlib import Path
import bpy, json, sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grass import tuft
from mathutils import Vector, Quaternion
import numpy as np

root=Path(__file__).resolve().parents[3]
stage=root/'Saved/PackImport/Forest'
(stage/'fbx').mkdir(exist_ok=True)
catalog=json.loads((root/'Assets/ThirdParty/PolyHaven/Forest/source.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=8
scene.cycles.use_denoising=True
scene.render.resolution_x=1200
scene.render.resolution_y=900
scene.world=bpy.data.worlds.new('Studio')
scene.world.color=(.18,.20,.225)
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
def surface(group):
    mat=bpy.data.materials.new(group)
    if not mat.node_tree:
        mat.use_nodes=True
    graph=mat.node_tree
    shader=graph.nodes.get('Principled BSDF')
    for role,port in [('Color','Base Color'),('Alpha','Alpha')]:
        if role not in catalog[group]['files']:
            continue
        filename=catalog[group]['files'][role]['url'].split('/')[-1]
        tex=graph.nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(stage/'raw'/group/filename))
        if role=='Alpha':
            tex.image.colorspace_settings.name='Non-Color'
        graph.links.new(tex.outputs['Color'],shader.inputs[port])
    shader.inputs['Roughness'].default_value=.75
    return mat

materials={}
far_models={}
meshes={}
items=[]
scales={'Fern':[(.98,1.10),(1.04,1.17)],'Shrub':[(.90,.69),(1,.75)],
        'Log':[(1,1)]}
data=json.loads((stage/'geometry.json').read_text())
data.update(SM_Grass_A=tuft(0),SM_Grass_B=tuft(1),SM_Grass_A_Far=tuft(0,True),SM_Grass_B_Far=tuft(1,True))
for name in sorted(data):
    far=name.endswith('_Far')
    base=name.removesuffix('_Far')
    m=data[name]
    group=m['species']
    if group not in materials:
        materials[group]=surface(group)
    vertices=np.array(m['verts'])
    faces=np.array(m['faces'])
    uv=vertices[:,-2:]
    if group=='Grass':
        p=vertices[:,:3]
        # Bias normals up and outwards so a clump reads as one soft volume.
        normals=p.copy()
        normals[:,2]=.18
    else:
        width,height=scales[group][int(base.endswith('_B'))]
        x,y,z,w=m.get('rotation',[0,0,0,1])
        rot=Quaternion((w,x,y,z)).to_matrix()
        transform=np.diag([width,width,height])@np.array([[1,0,0],[0,0,-1],[0,1,0]])@np.asarray(rot)
        p=vertices[:,:3]@transform.T
        normals=vertices[:,3:6]@np.linalg.inv(transform)
        if group=='Log':
            if not far:
                log_pivot=(p.min(0)+p.max(0))*.5
                log_pivot[2]=p[:,2].min()
            p-=log_pivot
        if group=='Shrub':
            # Add a lower, offset spray to give the sapling volume when viewed end-on.
            r=np.asarray(Quaternion((0,0,1),2.37 if base.endswith('_A') else -1.98).to_matrix())
            faces=np.vstack([faces,faces+len(p)])
            p=np.vstack([p,.79*p@r.T+[.046,-.037,-.009]])
            normals=np.vstack([normals,normals@r.T])
            uv=np.vstack([uv,uv])
    normals/=np.linalg.norm(normals,axis=1,keepdims=True)
    assert np.all(np.isfinite(normals))
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(p.tolist(),[],faces.tolist())
    geo.uv_layers.new(name='UVMap').data.foreach_set('uv',uv[faces].astype('f').ravel())
    geo.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    geo.normals_split_custom_set_from_vertices(normals.tolist())
    geo.materials.append(materials[group])
    geo.update()
    obj=bpy.data.objects.new(name,geo)
    scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(stage/'fbx'/(name+'.fbx')),use_selection=True,object_types={'MESH'},
        bake_anim=False,use_tspace=True,mesh_smooth_type='FACE',use_mesh_modifiers=False,
        add_leaf_bones=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True)
    if far:
        far_models[base]=obj
        meshes[base]['far']=len(faces)
        obj.hide_render=True
        continue
    meshes[name]=dict(group=group,node=m['source'],cm=(np.ptp(p,axis=0)*100).round(3).tolist(),
        z_min=round(float(p[:,2].min()*100),3),source_triangles=m['original'],triangles=len(faces))
    print(name,meshes[name],flush=True)
    items.append(obj)
(stage/'meshes.json').write_text(json.dumps(meshes,indent=2))
bpy.ops.object.camera_add()
camera=scene.camera=bpy.context.object
camera.data.type='ORTHO'
camera.data.ortho_scale=5.7
q=Vector((.12,-1,.49)).to_track_quat('Z','Y')
camera.rotation_euler=q.to_euler()
camera.location=q@Vector((0,0,10))
for obj,(u,v,s) in zip(sorted(items,key=lambda o: ['Fern','Grass','Shrub','Log'].index(o.data.materials[0].name)),[(-1.35,1.29,2.1),(1.35,1.29,2.1),(-2,0,1.7),(-.7,0,1.7),(.66,0,1.14),(2,0,1.14),(0,-1.33,1.6)]):
    obj.scale=(s,s,s)
    obj.location=q@Vector((u,v,0))-sum((Vector(p) for p in obj.bound_box),Vector())*s/8
for pos,energy in [((-3,-4,7),850),((3,4,6),1050)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    light=bpy.context.object
    light.rotation_euler=Vector(pos).to_track_quat('Z','Y').to_euler()
    light.data.energy=energy
    light.data.size=5
scene.render.filepath=str(stage/'review.png')
bpy.ops.render.render(write_still=True)

for obj in items:
    other=far_models[obj.name]
    other.hide_render=False
    other.matrix_world=obj.matrix_world
    obj.hide_render=True
scene.render.filepath=str(stage/'review_far.png')
bpy.ops.render.render(write_still=True)
