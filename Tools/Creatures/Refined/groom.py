"""Native Blender strand grooms with surface binding and a morph-driven transition."""
import math
import random
from bisect import bisect_left
import bpy
import numpy as np
from mathutils import Vector as V, Matrix
import details
import geometry as geo


def hair_material(name,color):
    material=bpy.data.materials.new(name);material.use_nodes=True
    nodes=material.node_tree.nodes;links=material.node_tree.links
    nodes.clear();output=nodes.new('ShaderNodeOutputMaterial');hair=nodes.new('ShaderNodeBsdfHairPrincipled')
    hair.parametrization='COLOR';hair.inputs['Color'].default_value=(*color,1)
    hair.inputs['Roughness'].default_value=.43;hair.inputs['Radial Roughness'].default_value=.48
    hair.inputs['Random Roughness'].default_value=.18
    links.new(hair.outputs[0],output.inputs['Surface'])
    return material


def geometry_group(name):
    group=bpy.data.node_groups.new(name,'GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    source=group.nodes.new('NodeGroupInput');output=group.nodes.new('NodeGroupOutput')
    return group,source,output


def make_curves(name,paths,root_uvs,palette,indices,surface=None,targets=None,owner=None):
    data=bpy.data.hair_curves.new(name);data.add_curves([5]*len(paths));data.set_types(type='CATMULL_ROM',indices=list(range(len(paths))))
    points=np.asarray(paths,dtype=np.float32).reshape(-1,3)
    data.attributes['position'].data.foreach_set('vector',points.ravel())
    radius=data.attributes.new('radius','FLOAT','POINT')
    widths=np.tile(np.array([.000115,.000095,.000065,.000035,.000004],dtype=np.float32),len(paths))
    radius.data.foreach_set('value',widths)
    colors=data.attributes.new('material_index','INT','CURVE');colors.data.foreach_set('value',np.asarray(indices,dtype=np.int32))
    uv=data.attributes.new('surface_uv_coordinate','FLOAT2','CURVE');uv.data.foreach_set('vector',np.asarray(root_uvs,dtype=np.float32).ravel())
    # Unreal's Alembic importer can preserve these per-curve root UVs.
    root=data.attributes.new('groom_root_uv','FLOAT_VECTOR','CURVE')
    root.data.foreach_set('vector',np.asarray([(u,v,0) for u,v in root_uvs],dtype=np.float32).ravel())
    groups=data.attributes.new('groom_group_id','INT','CURVE');groups.data.foreach_set('value',np.asarray(indices,dtype=np.int32))
    color=data.attributes.new('groom_color','FLOAT_VECTOR','CURVE')
    palette_colors=[material.node_tree.nodes.get('Principled Hair BSDF').inputs['Color'].default_value[:3] for material in palette]
    color.data.foreach_set('vector',np.asarray([palette_colors[i] for i in indices],dtype=np.float32).ravel())
    for material in palette:data.materials.append(material)
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj)
    group,source,output=geometry_group(name+'_SurfaceBinding')
    if surface is not None:
        data.surface=surface;data.surface_uv_map='UVMap'
        deform=group.nodes.new('GeometryNodeDeformCurvesOnSurface')
        group.links.new(source.outputs['Geometry'],deform.inputs['Curves']);group.links.new(deform.outputs['Curves'],output.inputs['Geometry'])
    elif targets is not None:
        attr=data.attributes.new('mutation_position','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',np.asarray(targets,dtype=np.float32).reshape(-1,3).ravel())
        position=group.nodes.new('GeometryNodeInputPosition')
        target=group.nodes.new('GeometryNodeInputNamedAttribute');target.data_type='FLOAT_VECTOR';target.inputs['Name'].default_value='mutation_position'
        subtract=group.nodes.new('ShaderNodeVectorMath');subtract.operation='SUBTRACT'
        scale=group.nodes.new('ShaderNodeVectorMath');scale.operation='SCALE'
        add=group.nodes.new('ShaderNodeVectorMath');add.operation='ADD'
        set_position=group.nodes.new('GeometryNodeSetPosition')
        group.links.new(target.outputs['Attribute'],subtract.inputs[0]);group.links.new(position.outputs['Position'],subtract.inputs[1])
        group.links.new(subtract.outputs['Vector'],scale.inputs[0])
        factor=group.nodes.new('ShaderNodeValue');factor.name='Mutation'
        driver=factor.outputs[0].driver_add('default_value').driver;variable=driver.variables.new();variable.name='mutation'
        variable.targets[0].id_type='KEY';variable.targets[0].id=owner.data.shape_keys;variable.targets[0].data_path='key_blocks["Mutation"].value';driver.expression='mutation'
        group.links.new(factor.outputs[0],scale.inputs['Scale']);group.links.new(position.outputs['Position'],add.inputs[0]);group.links.new(scale.outputs['Vector'],add.inputs[1])
        group.links.new(source.outputs['Geometry'],set_position.inputs['Geometry']);group.links.new(add.outputs['Vector'],set_position.inputs['Position'])
        group.links.new(set_position.outputs['Geometry'],output.inputs['Geometry'])
    if surface is None and targets is None:group.links.new(source.outputs['Geometry'],output.inputs['Geometry'])
    modifier=obj.modifiers.new('Strand surface deformation','NODES');modifier.node_group=group
    obj['strand_count']=len(paths)
    return obj


def body_surface(name,core,target,weights,rig,base_scale,state):
    mesh=bpy.data.meshes.new(name)
    points=[v.co for v in core.data.vertices] if state=='base' else target
    mesh.from_pydata(points,[],[tuple(p.vertices) for p in core.data.polygons]);mesh.update()
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name='UVMap')
    for index,item in enumerate(core.data.uv_layers.active.data):uv.data[index].uv=item.uv
    groups={}
    for i,w in enumerate(weights):
        for bone,value in w.items():
            if bone not in groups:groups[bone]=obj.vertex_groups.new(name=bone)
            groups[bone].add([i],value,'REPLACE')
    modifier=obj.modifiers.new('Scalp skinning','ARMATURE');modifier.object=rig;obj.parent=rig
    rest=mesh.attributes.new('rest_position','FLOAT_VECTOR','POINT')
    rest.data.foreach_set('vector',np.array([p for p in points],dtype=np.float32).ravel())
    obj.hide_render=True;obj.hide_set(True)
    return obj


def hide_runtime_cards(mesh):
    group,source,output=geometry_group(mesh.name+'_HideRuntimeCards')
    index=group.nodes.new('GeometryNodeInputMaterialIndex')
    compare=group.nodes.new('ShaderNodeMath');compare.operation='COMPARE';compare.inputs[1].default_value=1;compare.inputs[2].default_value=.1
    delete=group.nodes.new('GeometryNodeDeleteGeometry');delete.domain='FACE'
    group.links.new(index.outputs[0],compare.inputs[0]);group.links.new(compare.outputs[0],delete.inputs['Selection'])
    group.links.new(source.outputs['Geometry'],delete.inputs['Geometry']);group.links.new(delete.outputs['Geometry'],output.inputs['Geometry'])
    modifier=mesh.modifiers.new('Hide cards for strand review','NODES');modifier.node_group=group


def build_grooms(core,targets,weights,base_definition,transforms,base_rig,mutant_rig,transition,base_scale,body_count=400000,tail_count=95000):
    rng=random.Random(74128)
    palette=[hair_material('M_Groom_Chestnut',(.11,.027,.007)),hair_material('M_Groom_Copper',(.20,.060,.014)),hair_material('M_Groom_Underfur',(.30,.22,.13)),hair_material('M_Groom_Dark',(.035,.010,.004))]
    base_surface=body_surface('GROOM_Surface_Base_Body',core,targets,weights,base_rig,base_scale,'base')
    mutant_surface=body_surface('GROOM_Surface_Mutant_Body',core,targets,weights,mutant_rig,base_scale,'mutant')
    base_paths=[];mutant_paths=[];base_uv=[];mutant_uv=[];base_colors=[];mutant_colors=[];all_targets=[]
    mesh=core.data;mesh.calc_loop_triangles();cumulative=[];area=0
    for triangle in mesh.loop_triangles:area+=triangle.area;cumulative.append(area)
    uvdata=mesh.uv_layers.active.data
    for _ in range(body_count):
        triangle=mesh.loop_triangles[min(bisect_left(cumulative,rng.random()*area),len(cumulative)-1)]
        r=math.sqrt(rng.random());s=rng.random();bary=[1-r,r*(1-s),r*s]
        point=sum((mesh.vertices[i].co*f for i,f in zip(triangle.vertices,bary)),V((0,0,0)))/base_scale
        normal=triangle.normal.normalized()
        if point.z<.016:continue
        if point.y<-.272:continue
        if any((point-V((sign*.029,-.211,.214))).length<.009 for sign in [-1,1]):continue
        flow=V((0,1,.12)) if point.y>-.22 else V((0,1,.25))
        flow=(flow-normal*normal.dot(flow)).normalized()
        if flow.length<.01:flow=V((1,0,0))
        side=flow.cross(normal).normalized()
        length=rng.uniform(.004,.012) if point.y>-.15 else rng.uniform(.0035,.0065)
        if point.y<-.24:length*=.45
        w={}
        for index,fraction in zip(triangle.vertices,bary):
            for bone,value in weights[index].items():w[bone]=w.get(bone,0)+value*fraction
        root_uv=sum((uvdata[index].uv*f for index,f in zip(triangle.loops,bary)),V((0,0)))
        path=[]
        for t in [0,.25,.5,.75,1]:
            curl=side*math.sin(t*5+rng.uniform(-.1,.1))*length*.035
            path.append(point+normal*(.00025+length*(.22*t+.30*t*t))+flow*length*t+curl*t)
        exposed=(point.y>-.15 and normal.z<.58) or (point.z<.12 and point.y<.02)
        mapped_root=details.weighted_map(point,w,transforms)
        surface_root=sum((V(targets[i])*f for i,f in zip(triangle.vertices,bary)),V((0,0,0)))
        target=[details.weighted_map(point+(p-point)*.01-normal*.004 if exposed else p,w,transforms)+surface_root-mapped_root for p in path]
        base_paths.append([p*base_scale for p in path]);all_targets.append(target);base_uv.append(tuple(root_uv))
        ventral=max(0,min(1,(.051-abs(point.x))/.024))*max(0,min(1,(.201-point.z)/.040))*max(0,min(1,(.13-point.y)/.05))
        muzzle=max(0,min(1,(-point.y-.222)/.03))*max(0,min(1,(.184-point.z)/.010))
        cream=rng.random()<max(ventral,muzzle)
        color=2 if cream else rng.choices([0,1,3],[.58,.31,.11])[0];base_colors.append(color)
        if not exposed:
            mutant_paths.append(target);mutant_uv.append(tuple(root_uv));mutant_colors.append(color)
    result=[]
    result.append(make_curves('GROOM_Base_Body',base_paths,base_uv,palette,base_colors,base_surface))
    result.append(make_curves('GROOM_Mutant_Body',mutant_paths,mutant_uv,palette,mutant_colors,mutant_surface))
    result.append(make_curves('GROOM_Transform_Body',base_paths,base_uv,palette,base_colors,targets=all_targets,owner=transition))
    # The tail has a dedicated scalp and UV field, so its curl follows eight bones.
    centers=[base_definition[f'tail_{i+1:02d}'][0] for i in range(8)]+[base_definition['tail_08'][1]]
    radii=[.010,.011,.012,.012,.011,.010,.008,.005,.0015]
    tail_pair=geo.MeshPair([core.data.materials[0]])
    points=[];rs=[];bone_weights=[]
    for ring in range(65):
        t=ring/64;i=min(int(t*8),7);fraction=t*8-i;points.append(details.catmull(centers,t));rs.append(radii[i]*(1-fraction)+radii[i+1]*fraction)
        name=f'tail_{i+1:02d}';nxt=f'tail_{min(8,i+2):02d}'
        bone_weights.append({name:1-fraction*.5,nxt:fraction*.5} if name!=nxt else {name:1})
    tail_pair.tube(points,rs,tail_pair.materials[0],bone_weights,transforms,sides=32,flatten=1.22)
    tail_base=tail_pair.mesh('GROOM_Surface_Base_Tail','base',base_rig);tail_mut=tail_pair.mesh('GROOM_Surface_Mutant_Tail','mutant',mutant_rig)
    for vertex in tail_base.data.vertices:vertex.co*=base_scale
    for obj in [tail_base,tail_mut]:
        rest=obj.data.attributes.new('rest_position','FLOAT_VECTOR','POINT')
        rest.data.foreach_set('vector',np.array([v.co for v in obj.data.vertices],dtype=np.float32).ravel())
        obj.hide_render=True;obj.hide_set(True)
    paths=[];targets_tail=[];uvs=[];colors=[]
    for _ in range(tail_count):
        t=rng.uniform(.05,.985);i=min(int(t*8),7);fraction=t*8-i;center=details.catmull(centers,t)
        direction=(details.catmull(centers,min(1,t+.002))-details.catmull(centers,max(0,t-.002))).normalized()
        axis=direction.cross(V((1,0,0))).normalized();side=direction.cross(axis).normalized();angle=rng.random()*math.tau
        radius=radii[i]*(1-fraction)+radii[i+1]*fraction;normal=(axis*math.cos(angle)+side*math.sin(angle)/1.22).normalized()
        point=center+radius*(axis*math.cos(angle)+side*math.sin(angle)*1.22)
        length=rng.uniform(.075,.125)*(math.sin(math.pi*t)**.45)*(1-.25*max(0,(t-.8)/.2))
        w=bone_weights[min(64,int(t*64))]
        path=[point+normal*length*(.95*u-.18*u*u)+direction*length*(.28*u*u)+side*math.sin(u*5+angle)*length*.075*u for u in [0,.25,.5,.75,1]]
        paths.append([p*base_scale for p in path]);targets_tail.append([details.weighted_map(point,w,transforms)+(details.weighted_map(p,w,transforms)-details.weighted_map(point,w,transforms))*(.08 if normal.dot((V((0,.18,.27))-center).normalized())>.45 else .62) for p in path]);uvs.append((angle/math.tau,t));colors.append(rng.choices([0,1,3],[.56,.36,.08])[0])
    result.append(make_curves('GROOM_Base_Tail',paths,uvs,palette,colors,tail_base))
    result.append(make_curves('GROOM_Mutant_Tail',targets_tail,uvs,palette,colors,tail_mut))
    result.append(make_curves('GROOM_Transform_Tail',paths,uvs,palette,colors,targets=targets_tail,owner=transition))
    for mesh_name in ['SK_Nibbler_Base','SK_Nibbler_Mutant','SK_Nibbler_Transform']:hide_runtime_cards(bpy.data.objects[mesh_name])
    print('NATIVE_GROOM',len(base_paths),len(mutant_paths),len(paths),'strands',flush=True)
    return result


def ear_grooms(base_definition,transforms,base_rig,mutant_rig,transition,base_scale):
    rng=random.Random(91914)
    palette=[bpy.data.materials[n] for n in ['M_Groom_Chestnut','M_Groom_Copper','M_Groom_Underfur','M_Groom_Dark']]
    result=[]
    for sign,side in [(1,'L'),(-1,'R')]:
        origin=V(base_definition['ear.'+side][0]);paths=[];targets=[];colors=[]
        for strand_index in range(6400):
            angle=rng.uniform(-math.pi,math.pi);r=rng.uniform(.82,1.02) if strand_index<5200 else math.sqrt(rng.uniform(.02,.60))
            point=origin+V((.015*math.cos(angle)*r+sign*.003,.005,(math.sin(angle)+1)*.021*r))
            tuft=max(0,math.sin(angle))**6
            length=(rng.uniform(.006,.016)+.040*tuft*r*r) if strand_index<5200 else rng.uniform(.0012,.0038)
            direction=V((sign*.22+rng.uniform(-.20,.20),rng.uniform(-.10,.20),1)).normalized()
            path=[point+direction*length*t+V((0,-.002*math.sin(t*math.pi),0)) for t in [0,.25,.5,.75,1]]
            paths.append([p*base_scale for p in path]);targets.append([transforms['ear.'+side]@p for p in path]);colors.append(rng.choice([0,0,1,3]))
        for state,positions,rig in [('Base',paths,base_rig),('Mutant',targets,mutant_rig)]:
            obj=make_curves('GROOM_'+state+'_Ear_'+side,positions,[(0,0)]*len(paths),palette,colors)
            obj.parent=rig;obj.parent_type='BONE';obj.parent_bone='ear.'+side
            parent_matrix=rig.matrix_world@rig.pose.bones['ear.'+side].matrix@Matrix.Translation((0,rig.data.bones['ear.'+side].length,0))
            obj.matrix_parent_inverse=parent_matrix.inverted();obj.matrix_basis=Matrix.Identity(4)
            result.append(obj)
        result.append(make_curves('GROOM_Transform_Ear_'+side,paths,[(0,0)]*len(paths),palette,colors,targets=targets,owner=transition))
    return result
