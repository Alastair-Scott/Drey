"""Materials and exportable PBR baking for the refined squirrel asset."""
from pathlib import Path
import bpy


def shader_material(name, color, roughness, kind='hide'):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = (*color, 1)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Subsurface Weight'].default_value = .045 if kind in {'hide', 'flesh', 'ear'} else 0
    shader.inputs['Subsurface Radius'].default_value = (.8, .3, .18)
    shader.inputs['IOR'].default_value = 1.42 if kind == 'chitin' else 1.46
    coords = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeVectorMath'); mapping.operation = 'MULTIPLY'
    mapping.inputs[1].default_value = (1, 1, 1) if kind != 'flesh' else (1.5, .33, 2)
    links.new(coords.outputs['Object'], mapping.inputs[0])
    broad = nodes.new('ShaderNodeTexNoise'); broad.inputs['Scale'].default_value = 38
    broad.inputs['Detail'].default_value = 5; broad.inputs['Roughness'].default_value = .7
    links.new(mapping.outputs['Vector'], broad.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = .16
    ramp.color_ramp.elements[0].color = (*(v * .42 for v in color), 1)
    ramp.color_ramp.elements[1].position = .84
    ramp.color_ramp.elements[1].color = (*(min(1, v * 1.65) for v in color), 1)
    links.new(broad.outputs['Fac'], ramp.inputs['Fac']); links.new(ramp.outputs['Color'], shader.inputs['Base Color'])
    rough = nodes.new('ShaderNodeMapRange')
    rough.inputs['From Min'].default_value = 0; rough.inputs['From Max'].default_value = 1
    rough.inputs['To Min'].default_value = max(.12, roughness - .15)
    rough.inputs['To Max'].default_value = min(.95, roughness + .16)
    links.new(broad.outputs['Fac'], rough.inputs['Value']); links.new(rough.outputs['Result'], shader.inputs['Roughness'])
    fine = nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 1400 if kind != 'chitin' else 250
    fine.inputs['Detail'].default_value = 3; fine.inputs['Roughness'].default_value = .7
    links.new(mapping.outputs['Vector'], fine.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .36 if kind == 'flesh' else .22
    bump.inputs['Distance'].default_value = .00065 if kind != 'chitin' else .0025
    links.new(fine.outputs['Fac'], bump.inputs['Height']); links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    if kind in {'flesh', 'chitin', 'horn'}:
        wave = nodes.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = 'X'
        wave.inputs['Scale'].default_value = 115 if kind == 'flesh' else 38
        wave.inputs['Distortion'].default_value = 6; wave.inputs['Detail'].default_value = 4
        links.new(mapping.outputs['Vector'], wave.inputs['Vector'])
        ridge = nodes.new('ShaderNodeBump'); ridge.inputs['Strength'].default_value = .3
        ridge.inputs['Distance'].default_value = .0018 if kind == 'flesh' else .001
        links.new(wave.outputs['Color'], ridge.inputs['Height']); links.new(bump.outputs['Normal'], ridge.inputs['Normal'])
        links.new(ridge.outputs['Normal'], shader.inputs['Normal'])
    return material


def fur_material(path):
    material = bpy.data.materials.new('M_Nibbler_FurCards')
    material.use_nodes = True
    material.diffuse_color = (.17, .055, .018, 1)
    material.surface_render_method = 'DITHERED'
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .7
    shader.inputs['Sheen Weight'].default_value = .3
    shader.inputs['Specular IOR Level'].default_value = .25
    texture = nodes.new('ShaderNodeTexImage'); texture.image = bpy.data.images.load(str(path), check_existing=True)
    links.new(texture.outputs['Color'], shader.inputs['Base Color'])
    alpha = nodes.new('ShaderNodeMapRange'); alpha.clamp = True
    alpha.inputs['From Min'].default_value = .035; alpha.inputs['From Max'].default_value = .8
    links.new(texture.outputs['Alpha'], alpha.inputs['Value']); links.new(alpha.outputs['Result'], shader.inputs['Alpha'])
    return material


def plain_material(name, color, roughness=.35):
    material = bpy.data.materials.new(name); material.use_nodes = True
    material.diffuse_color = (*color, 1)
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1); shader.inputs['Roughness'].default_value = roughness
    return material


def bake_maps(obj, material, directory, prefix, size=4096):
    """Bake the actual material, including its bump, to UV-based PBR maps."""
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 1; scene.cycles.use_denoising = False
    scene.render.threads_mode = 'FIXED'; scene.render.threads = 12
    scene.render.bake.use_selected_to_active = False; scene.render.bake.margin = 12
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get('Principled BSDF'); output = nodes.get('Material Output')
    emission = nodes.new('ShaderNodeEmission')
    target = nodes.new('ShaderNodeTexImage'); target.label = 'PBR bake target'
    result = {}
    for channel in ['BaseColor', 'Roughness', 'Normal']:
        image = bpy.data.images.new(prefix + '_' + channel, width=size, height=size, alpha=False)
        if channel != 'BaseColor': image.colorspace_settings.name = 'Non-Color'
        target.image = image; nodes.active = target
        for node in nodes: node.select = False
        target.select = True
        if channel != 'Normal':
            socket = shader.inputs['Base Color' if channel == 'BaseColor' else 'Roughness']
            for link in list(emission.inputs['Color'].links):links.remove(link)
            if socket.is_linked:
                links.new(socket.links[0].from_socket, emission.inputs['Color'])
            else:
                value = socket.default_value
                emission.inputs['Color'].default_value = value if channel == 'BaseColor' else (value, value, value, 1)
            links.new(emission.outputs['Emission'], output.inputs['Surface'])
            bpy.ops.object.bake(type='EMIT')
        else:
            links.new(shader.outputs['BSDF'], output.inputs['Surface'])
            bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT')
        image.filepath_raw = str(directory / (prefix + '_' + channel + '.png')); image.file_format = 'PNG'; image.save()
        if channel=='BaseColor':
            import numpy as np
            pixels=np.empty(len(image.pixels),dtype=np.float32);image.pixels.foreach_get(pixels)
            if float(pixels.reshape(-1,4)[:,:3].max())<.005:raise RuntimeError('Blank material bake: '+prefix)
        result[channel] = image.filepath_raw
        print('PBR_BAKED', prefix, channel, flush=True)
    links.new(shader.outputs['BSDF'], output.inputs['Surface']); nodes.remove(emission); nodes.remove(target)
    return result


def baked_material(name, maps, subsurface=0):
    material = bpy.data.materials.get(name)
    if material is None:material=plain_material(name,(.2,.1,.04),.6)
    else:
        material.use_nodes=True;material.node_tree.nodes.clear()
        shader=material.node_tree.nodes.new('ShaderNodeBsdfPrincipled');output=material.node_tree.nodes.new('ShaderNodeOutputMaterial')
        material.node_tree.links.new(shader.outputs[0],output.inputs['Surface'])
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get('Principled BSDF'); shader.inputs['Subsurface Weight'].default_value = subsurface
    for channel in ['BaseColor', 'Roughness', 'Normal']:
        texture = nodes.new('ShaderNodeTexImage'); texture.image = bpy.data.images.load(str(maps[channel]), check_existing=True)
        if texture.image.source=='FILE':texture.image.reload()
        if channel != 'BaseColor': texture.image.colorspace_settings.name = 'Non-Color'
        if channel == 'Normal':
            normal = nodes.new('ShaderNodeNormalMap'); links.new(texture.outputs['Color'], normal.inputs['Color']); links.new(normal.outputs['Normal'], shader.inputs['Normal'])
        else:
            links.new(texture.outputs['Color'], shader.inputs['Base Color' if channel == 'BaseColor' else 'Roughness'])
    return material


def apply_surface_texture(material,path,scale=10,belly=False):
    """Project authored microdetail onto the sculpt before baking its unique UVs."""
    nodes,links=material.node_tree.nodes,material.node_tree.links
    shader=nodes.get('Principled BSDF')
    coords=nodes.new('ShaderNodeTexCoord')
    mapping=nodes.new('ShaderNodeVectorMath');mapping.operation='SCALE';mapping.inputs['Scale'].default_value=scale
    links.new(coords.outputs['Object'],mapping.inputs[0])
    texture=nodes.new('ShaderNodeTexImage');texture.image=bpy.data.images.load(str(path),check_existing=True)
    texture.projection='BOX';texture.projection_blend=.35;texture.extension='REPEAT'
    links.new(mapping.outputs[0],texture.inputs['Vector'])
    color=texture.outputs['Color']
    if 'Undercoat' in str(path):
        dim=nodes.new('ShaderNodeMixRGB');dim.blend_type='MULTIPLY';dim.inputs[0].default_value=1;dim.inputs[2].default_value=(.52,.48,.44,1)
        links.new(color,dim.inputs[1]);color=dim.outputs[0]
    if belly:
        rest=nodes.new('ShaderNodeVectorMath');rest.operation='SCALE';rest.inputs['Scale'].default_value=1/1.30
        links.new(coords.outputs['Object'],rest.inputs[0])
        separate=nodes.new('ShaderNodeSeparateXYZ');links.new(rest.outputs[0],separate.inputs[0])
        def soft(socket,start,end):
            node=nodes.new('ShaderNodeMapRange');node.clamp=True;node.interpolation_type='SMOOTHSTEP'
            node.inputs['From Min'].default_value=start;node.inputs['From Max'].default_value=end
            links.new(socket,node.inputs['Value']);return node.outputs['Result']
        def math_node(kind,a,b):
            node=nodes.new('ShaderNodeMath');node.operation=kind
            links.new(a,node.inputs[0]);links.new(b,node.inputs[1]);return node.outputs[0]
        absx=nodes.new('ShaderNodeMath');absx.operation='ABSOLUTE';links.new(separate.outputs['X'],absx.inputs[0])
        narrow=soft(absx.outputs[0],.055,.025)
        low=soft(separate.outputs['Z'],.201,.161)
        front=soft(separate.outputs['Y'],.13,.08)
        ventral=math_node('MULTIPLY',math_node('MULTIPLY',narrow,low),front)
        muzzle=math_node('MULTIPLY',soft(separate.outputs['Y'],-.222,-.253),soft(separate.outputs['Z'],.186,.174))
        mask=math_node('MAXIMUM',ventral,muzzle)
        tint=nodes.new('ShaderNodeMixRGB');tint.inputs[2].default_value=(.32,.25,.17,1)
        links.new(mask,tint.inputs[0]);links.new(color,tint.inputs[1]);color=tint.outputs[0]
    links.new(color,shader.inputs['Base Color'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.30;bump.inputs['Distance'].default_value=.00065 if 'Undercoat' in str(path) else .0025
    links.new(texture.outputs['Color'],bump.inputs['Height'])
    if shader.inputs['Normal'].is_linked:links.new(shader.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    links.new(bump.outputs[0],shader.inputs['Normal'])


def surviving_mutant_coat(material,texture_path):
    """Paint the fur-bearing forehead, dorsal strip and hip islands into the skin bake."""
    nodes,links=material.node_tree.nodes,material.node_tree.links
    if nodes.get('SurvivingCoat'):return
    shader=nodes.get('Principled BSDF');old=shader.inputs['Base Color'].links[0].from_socket
    coords=nodes.new('ShaderNodeTexCoord');separate=nodes.new('ShaderNodeSeparateXYZ');links.new(coords.outputs['Object'],separate.inputs[0])
    def smooth(socket,start,end):
        n=nodes.new('ShaderNodeMapRange');n.clamp=True;n.interpolation_type='SMOOTHSTEP'
        n.inputs['From Min'].default_value=start;n.inputs['From Max'].default_value=end;links.new(socket,n.inputs['Value']);return n.outputs['Result']
    def combine(kind,a,b):
        n=nodes.new('ShaderNodeMath');n.operation=kind;links.new(a,n.inputs[0]);links.new(b,n.inputs[1]);return n.outputs[0]
    head=combine('MULTIPLY',smooth(separate.outputs['Y'],-.51,-.66),smooth(separate.outputs['Z'],.49,.55))
    back=combine('MULTIPLY',smooth(separate.outputs['Z'],.60,.64),smooth(separate.outputs['Y'],-.44,-.27))
    hip=combine('MULTIPLY',smooth(separate.outputs['Y'],.24,.37),smooth(separate.outputs['Z'],.42,.51))
    mask=combine('MAXIMUM',head,combine('MAXIMUM',back,hip))
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=125;noise.inputs['Detail'].default_value=3;links.new(coords.outputs['Object'],noise.inputs['Vector'])
    breakup=combine('MULTIPLY',mask,smooth(noise.outputs['Fac'],.17,.46))
    mapping=nodes.new('ShaderNodeVectorMath');mapping.operation='SCALE';mapping.inputs['Scale'].default_value=10;links.new(coords.outputs['Object'],mapping.inputs[0])
    texture=nodes.new('ShaderNodeTexImage');texture.image=bpy.data.images.load(str(texture_path),check_existing=True);texture.projection='BOX';texture.projection_blend=.35;links.new(mapping.outputs[0],texture.inputs['Vector'])
    dim=nodes.new('ShaderNodeMixRGB');dim.blend_type='MULTIPLY';dim.inputs[0].default_value=1;dim.inputs[2].default_value=(.45,.38,.31,1);links.new(texture.outputs['Color'],dim.inputs[1])
    mix=nodes.new('ShaderNodeMixRGB');mix.name='SurvivingCoat';links.new(breakup,mix.inputs[0]);links.new(old,mix.inputs[1]);links.new(dim.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],shader.inputs['Base Color'])
    rough=nodes.new('ShaderNodeMixRGB');rough.inputs[2].default_value=(.82,.82,.82,1)
    source=shader.inputs['Roughness']
    if source.is_linked:links.new(source.links[0].from_socket,rough.inputs[1])
    links.new(breakup,rough.inputs[0]);links.new(rough.outputs[0],shader.inputs['Roughness'])


def organic_tissue(material):
    nodes,links=material.node_tree.nodes,material.node_tree.links
    if nodes.get('FascialWeb'):return
    shader=nodes.get('Principled BSDF')
    for n in nodes:
        if n.bl_idname=='ShaderNodeBump':
            n.inputs['Strength'].default_value=.14;n.inputs['Distance'].default_value=min(n.inputs['Distance'].default_value,.00065)
    coords=nodes.new('ShaderNodeTexCoord');noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=18;noise.inputs['Detail'].default_value=4;noise.inputs['Roughness'].default_value=.75;links.new(coords.outputs['Object'],noise.inputs['Vector'])
    distort=nodes.new('ShaderNodeVectorMath');distort.operation='SCALE';distort.inputs['Scale'].default_value=.023;links.new(noise.outputs['Color'],distort.inputs[0])
    add=nodes.new('ShaderNodeVectorMath');add.operation='ADD';links.new(coords.outputs['Object'],add.inputs[0]);links.new(distort.outputs[0],add.inputs[1])
    flow=nodes.new('ShaderNodeVectorMath');flow.operation='MULTIPLY';flow.inputs[1].default_value=(1.2,.14,.9);links.new(add.outputs[0],flow.inputs[0])
    web=nodes.new('ShaderNodeTexVoronoi');web.feature='DISTANCE_TO_EDGE';web.inputs['Scale'].default_value=88;links.new(flow.outputs[0],web.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB');ramp.name='FascialWeb'
    ramp.color_ramp.elements[0].position=.014;ramp.color_ramp.elements[0].color=(.26,.10,.09,1)
    ramp.color_ramp.elements[1].position=.075;ramp.color_ramp.elements[1].color=(.095,.006,.012,1)
    links.new(web.outputs['Distance'],ramp.inputs[0])
    old=shader.inputs['Base Color'].links[0].from_socket
    mix=nodes.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.11;links.new(old,mix.inputs[1]);links.new(ramp.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],shader.inputs['Base Color'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.20;bump.inputs['Distance'].default_value=.0008
    if shader.inputs['Normal'].is_linked:links.new(shader.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    links.new(web.outputs['Distance'],bump.inputs['Height']);links.new(bump.outputs[0],shader.inputs['Normal'])
