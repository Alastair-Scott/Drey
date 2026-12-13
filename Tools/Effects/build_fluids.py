"""Rebuild creature death materials, splatter mask and Niagara bursts in UE 5.9."""
from math import cos, sin, tau
from pathlib import Path
from random import Random
from struct import pack

import unreal as ue

DEST = "/Game/Effects/CreatureDeath"
OUT = Path(__file__).resolve().parents[2] / "Saved/Integration/Gore"
OUT.mkdir(parents=True, exist_ok=True)
assets = ue.EditorAssetLibrary
tools = ue.AssetToolsHelpers.get_asset_tools()
graph = ue.MaterialEditingLibrary


def make_mask():
    # Radial jets break into smaller satellite droplets. The same mask takes either fluid colour.
    rng = Random(724)
    size = 1024
    pixels = bytearray(size * size)

    def dot(x, y, radius):
        for row in range(max(0, int(y-radius)), min(size, int(y+radius)+1)):
            width = int(max(0, radius*radius - (row-y)**2)**0.5)
            lo, hi = max(0, int(x-width)), min(size, int(x+width)+1)
            if hi > lo:
                pixels[row*size+lo:row*size+hi] = b'\xff' * (hi-lo)

    dot(512, 512, 96)
    for i in range(100):
        angle = rng.random() * tau
        length = rng.uniform(110, 460)
        thickness = rng.uniform(4, 35)
        bend = rng.uniform(-0.4, 0.4)
        for j in range(55):
            t = j/55
            a = angle + t*bend + rng.gauss(0, 0.018)
            if rng.random() > t**0.6:
                dot(512 + cos(a)*length*t, 512 + sin(a)*length*t,
                    thickness*(1-t)**2*rng.uniform(0.6, 1.35) + rng.uniform(1, 6))

    # TGA is BGR. Pack droplet shading, droplet opacity and ground splatter together.
    data = bytearray(size * size * 3)
    data[2::3] = pixels
    for row in range(size):
        y = row / 512 - 1
        for col in range(size):
            x = col / 512 - 1
            r2 = (x / (0.88 - y * 0.32))**2 + (y / 0.97)**2
            index = 3 * (row * size + col)
            data[index+1] = int(255 * min(1, max(0, (1-r2)*9)))
            data[index] = int(255 * min(1, 0.27 + 0.4*(1-x*x) +
                                    0.5*max(0, 1-13*((x+0.42)**2+(y+0.35)**2))))
    path = OUT / "T_Spatter.tga"
    path.write_bytes(pack("<BBB9xHHBB", 0, 0, 2, size, size, 24, 32) + data)
    job = ue.AssetImportTask()
    job.filename = str(path)
    job.destination_path = DEST
    job.automated = True
    job.replace_existing = True
    tools.import_asset_tasks([job])
    mask = ue.load_asset(job.imported_object_paths[0])
    mask.set_editor_property("srgb", False)
    mask.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_MASKS)
    assert assets.save_loaded_asset(mask, only_if_is_dirty=False)
    return mask


def material(name, mask, decal=False, channel="G"):
    path = DEST + "/" + name
    # Runtime references can root graph nodes during commandlets. Reuse saved graphs.
    if assets.does_asset_exist(path):
        mat = ue.load_asset(path)
        if decal:
            rough = graph.get_material_property_input_node(mat, ue.MaterialProperty.MP_ROUGHNESS)
            rough.set_editor_property("r", 0.52)
            tint = graph.get_material_property_input_node(mat, ue.MaterialProperty.MP_BASE_COLOR)
            tint.set_editor_property("default_value", ue.LinearColor(0.16, 0.001, 0.002, 1))
            assert assets.save_loaded_asset(mat, only_if_is_dirty=False)
        return mat
    mat = tools.create_asset(name, DEST, ue.Material, ue.MaterialFactoryNew())
    def node(cls, x, y, **props):
        expression = graph.create_material_expression(mat, cls, x, y)
        for prop, value in props.items():
            expression.set_editor_property(prop, value)
        return expression

    def product(a, pin_a, b, pin_b, y):
        mul = node(ue.MaterialExpressionMultiply, -240, y)
        assert graph.connect_material_expressions(a, pin_a, mul, "A")
        assert graph.connect_material_expressions(b, pin_b, mul, "B")
        return mul

    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    tex = node(ue.MaterialExpressionTextureSample, -750, 280, texture=mask,
               sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
    if decal:
        mat.set_editor_property("material_domain", ue.MaterialDomain.MD_DEFERRED_DECAL)
        fade = node(ue.MaterialExpressionDecalLifetimeOpacity, -750, 650)
        opacity = product(tex, "R", fade, "", 440)
        tint = node(ue.MaterialExpressionVectorParameter, -470, -270, parameter_name="Tint",
                    default_value=ue.LinearColor(0.16, 0.001, 0.002, 1))
        glow = node(ue.MaterialExpressionVectorParameter, -470, 60, parameter_name="Glow",
                    default_value=ue.LinearColor(0, 0, 0, 1))
        rough = node(ue.MaterialExpressionConstant, -220, 0, r=0.52)
        assert graph.connect_material_property(tint, "", ue.MaterialProperty.MP_BASE_COLOR)
        assert graph.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS)
    else:
        mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property("used_with_niagara_sprites", True)
        color = node(ue.MaterialExpressionParticleColor, -750, -140)
        opacity = product(tex, channel, color, "A", 370)
        glow = product(tex, "B", color, "", -30)
    assert graph.connect_material_property(opacity, "", ue.MaterialProperty.MP_OPACITY)
    assert graph.connect_material_property(glow, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    assert assets.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def configure(obj, key, text):
    value = obj.get_editor_property(key)
    value.import_text(text)
    obj.set_editor_property(key, value)


def burst(name, count, speed, width, length, cone, low, high, sprite, lifetime=1.1):
    template = "/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight"
    path = DEST + "/" + name
    system = (ue.load_asset(path) if assets.does_asset_exist(path)
              else tools.duplicate_asset(name, DEST, ue.load_asset(template)))
    handle, = system.get_editor_property("emitter_handles")
    emitter = handle.get_editor_property("stateless_emitter")
    configure(emitter, "fixed_bounds", "(Min=(X=-650,Y=-650,Z=-700),Max=(X=650,Y=650,Z=600),IsValid=True)")
    spawns = emitter.get_editor_property("spawn_infos")
    spawn = spawns[0]
    configure(spawn, "amount", f"(Mode=UniformConstant,Min={count},Max={count})")
    spawns[0] = spawn
    emitter.set_editor_property("spawn_infos", spawns)
    mods = {m.get_class().get_name().split("_")[-1]: m for m in emitter.get_editor_property("modules")}
    initial = mods["InitializeParticle"]
    configure(initial, "sprite_size_distribution",
              f"(Mode=NonUniformRange,Min=(X=1,Y=3),Max=(X={width},Y={length}),ChannelConstantsAndRanges=(1,3,{width},{length}))")
    configure(initial, "lifetime_distribution",
              f"(Mode=UniformRange,Min=0.22,Max={lifetime},ChannelConstantsAndRanges=(0.22,{lifetime}))")
    colors = ",".join(f"(R={r},G={g},B={b},A=1)" for r,g,b in (low,high))
    channels = ",".join(map(str, (*low,1,*high,1)))
    configure(initial, "color_distribution",
              f"(Mode=NonUniformRange,Values=({colors}),ChannelConstantsAndRanges=({channels}))")
    velocity = mods["AddVelocity"]
    velocity.set_editor_property("cone_angle", cone)
    configure(velocity, "cone_rotation",
              "(Mode=NonUniformConstant,Min=(Pitch=0),Max=(Pitch=0),ChannelConstantsAndRanges=(0,0,0))")
    configure(velocity, "cone_velocity_distribution",
              f"(Mode=UniformRange,Min=95,Max={speed},ChannelConstantsAndRanges=(95,{speed}))")
    renderer, = emitter.get_editor_property("renderer_properties")
    renderer.set_editor_property("material", sprite)
    assert emitter.get_editor_property("spawn_infos")[0].get_editor_property("amount").get_editor_property("min") == count
    assert assets.save_loaded_asset(system, only_if_is_dirty=False)
    ue.log(f"DREY_BURST {name} {count}")


mask = make_mask()
material("M_Spatter", mask, decal=True)
droplet = material("M_Droplet", mask)
spray = material("M_Spray", mask, channel="R")
blood = ((0.025, 0.0005, 0.001), (0.52, 0.003, 0.007))
burst("NS_Blood", 90, 450, 9, 21, 190, *blood, droplet)
burst("NS_Headshot", 330, 920, 10, 36, 210, *blood, droplet)
burst("NS_Rupture", 74, 530, 68, 112, 245, *blood, spray, lifetime=0.52)
burst("NS_Gallnut", 155, 580, 23, 35, 165, (0.035, 0.28, 0.001), (0.43, 4.8, 0.015), droplet)
