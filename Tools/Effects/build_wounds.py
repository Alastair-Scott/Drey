"""UE 5.9 Python commandlet. Layer wound response onto the existing Brood coats."""
import unreal as ue

graph = ue.MaterialEditingLibrary
label = "Drey blood and impact marks"

# P is the rest position in centimetres. The profile sets the scale for each rig.
# Break up both the advancing stain and the cuts with the sculpted coat's own detail.
code = """
float3 coat = Coat.rgb;
if (Damage <= 0) return float4(coat, Dry);
float3 p = P / Radius;
float3 a = cross(p - Hit0 / Radius, Ray0);
float3 b = cross(p - Hit1 / Radius, Ray1);
float3 c = cross(p - Hit2 / Radius, Ray2);
float d2 = dot(Ray0, Ray0) > .5 ? dot(a,a) : 100;
if (dot(Ray1, Ray1) > .5) d2 = min(d2, dot(b,b));
if (dot(Ray2, Ray2) > .5) d2 = min(d2, dot(c,c));
float strand = saturate(sqrt(dot(coat, float3(.25,.65,.1))) * 1.7);
float3 q = p + .31 * sin(p.zxy * 3.7 + p.yzx * 2.6);
float3 waves = sin(q * float3(1.36, 2.13, 1.07) + q.zxy * 1.17);
float grain = dot(waves, float3(.22, .09, .17)) + .23 * (.5 - strand);
float stain = smoothstep(.53, .64, .66 * Damage + grain);
float d = sqrt(d2) + grain;
float cut = 1 - smoothstep(.72, 1.08, d);
float coverage = max(.86 * stain, cut);
float3 red = float3(.32, .002, .004) * (.34 + 1.15 * strand);
red *= .19 + .81 * smoothstep(.14, .38, d);
return float4(lerp(coat, red, coverage), lerp(Dry, .19, coverage));
"""


def build(mat):
    def node(kind, **fields):
        n = graph.create_material_expression(mat, getattr(ue, "MaterialExpression" + kind))
        for key, value in fields.items():
            n.set_editor_property(key, value)
        return n

    def connect(out, dest, pin="", channel=""):
        assert graph.connect_material_expressions(out, channel, dest, pin), (out, dest, pin)

    colour = ue.MaterialProperty.MP_BASE_COLOR
    roughness = ue.MaterialProperty.MP_ROUGHNESS
    coat = graph.get_material_property_input_node(mat, colour)
    dry = graph.get_material_property_input_node(mat, roughness)
    if isinstance(coat, ue.MaterialExpressionComponentMask):
        shader, = graph.get_inputs_for_material_expression(mat, coat)
        assert shader.get_editor_property("description") == label
        shader.set_editor_property("code", code)
    else:
        assert isinstance(dry, (ue.MaterialExpressionTextureSample, ue.MaterialExpressionConstant))
        pos = node("LocalPosition", local_origin=ue.LocalPositionOrigin.INSTANCE_PRE_SKINNING)
        interp = node("VertexInterpolator")
        connect(pos, interp)
        inputs = {"Coat": coat, "Dry": dry, "P": interp}
        # Custom floats 0..3 belong to guard hair motion. See FBroodMotion::ApplyWound.
        for i, key in enumerate(("Hit0", "Ray0", "Hit1", "Ray1", "Hit2", "Ray2")):
            inputs[key] = node("VectorParameter", parameter_name=key, default_value=ue.LinearColor(0, 0, 0, 0),
                               use_custom_primitive_data=True, primitive_data_index=4 + 4 * i)
        for index, key, default in ((28, "Damage", 0.), (29, "Radius", 1.)):
            inputs[key] = node("ScalarParameter", parameter_name=key, default_value=default,
                               use_custom_primitive_data=True, primitive_data_index=index)
        pins = []
        for key in inputs:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name", key)
            pins.append(pin)
        shader = node("Custom", description=label, code=code, inputs=pins,
                      output_type=ue.CustomMaterialOutputType.CMOT_FLOAT4)
        for key, source in inputs.items():
            orm = key == "Dry" and isinstance(dry, ue.MaterialExpressionTextureSample)
            connect(source, shader, key, "G" if orm else "")
        for prop, rgb in ((colour, True), (roughness, False)):
            mask = node("ComponentMask", r=rgb, g=rgb, b=rgb, a=not rgb)
            connect(shader, mask)
            assert graph.connect_material_property(mask, "", prop)
        graph.layout_material_expressions(mat)
    errors = graph.recompile_material(mat)
    assert not errors, list(errors)
    if mat.get_name() == "M_Mutant":
        assert graph.get_material_property_input_node(mat, ue.MaterialProperty.MP_OPACITY_MASK)
        assert graph.get_material_property_input_node(mat, ue.MaterialProperty.MP_EMISSIVE_COLOR)
    ue.log("Drey wound shader " + mat.get_name())


materials = [ue.load_asset(f"/Game/Brood/{s}/M_{s}") for s in
             ("Mutant", "Springheel", "Bulwark", "Gallnut", "Matriarch")]
materials.append(ue.load_asset("/Game/Brood/Fur/M_GuardHair"))
for material in materials:
    build(material)
for material in materials:
    assert ue.EditorAssetLibrary.save_loaded_asset(material, False)
ue.log("Drey wound materials complete")
