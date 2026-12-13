"""Create the instanced glow and moving Gallnut film in UE 5.9."""
import unreal as ue

folder = "/Game/Effects/CreatureDeath"
name = "M_CombatGlow"
path = folder + "/" + name
assets = ue.EditorAssetLibrary
graph = ue.MaterialEditingLibrary

if not assets.does_asset_exist(path):
    mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    tint = graph.create_material_expression(mat, ue.MaterialExpressionVectorParameter, -340, 0)
    tint.set_editor_property("parameter_name", "Color")
    tint.set_editor_property("default_value", ue.LinearColor(1, 1, 1, 1))
    assert graph.connect_material_property(tint, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    assert assets.save_loaded_asset(mat, only_if_is_dirty=False)

mat = ue.load_asset(path)
assert mat.get_editor_property("used_with_instanced_static_meshes")
assert mat.get_editor_property("shading_model") == ue.MaterialShadingModel.MSM_UNLIT
assert str(graph.get_material_property_input_node(mat, ue.MaterialProperty.MP_EMISSIVE_COLOR).get_editor_property("parameter_name")) == "Color"
ue.log("Drey verified " + path)


# World coordinates keep the ripples continuous across the overlapping lobes.
film_name = "M_AcidFilm"
film_path = folder + "/" + film_name


def make_film():
    film = ue.AssetToolsHelpers.get_asset_tools().create_asset(film_name, folder, ue.Material, ue.MaterialFactoryNew())
    film.set_editor_property("used_with_instanced_static_meshes", True)

    def node(kind, x, y, **values):
        expr = graph.create_material_expression(film, getattr(ue, "MaterialExpression" + kind), x, y)
        for key, value in values.items():
            expr.set_editor_property(key, value)
        return expr

    def custom(label, x, y, size, code, **sources):
        pins = []
        for key in sources:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name", key)
            pins.append(pin)
        output = getattr(ue.CustomMaterialOutputType, "CMOT_FLOAT" + str(size))
        expr = node("Custom", x, y, description=label, code=code, output_type=output, inputs=pins)
        for key, source in sources.items():
            assert graph.connect_material_expressions(source, "", expr, key)
        return expr

    pos = node("WorldPosition", -1730, -60)
    time = node("Time", -1730, 180)
    water = ue.load_asset("/Game/Blackpine/Wilds/T_Water_N")
    assert water
    sampler = ("SAMPLERTYPE_VIRTUAL_NORMAL" if water.get_editor_property("virtual_texture_streaming")
               else "SAMPLERTYPE_NORMAL")

    def ripple(y, uv):
        coords = custom("Surface drift", -1350, y, 2, uv, P=pos, T=time)
        sample = node("TextureSample", -990, y, texture=water,
                      sampler_type=getattr(ue.MaterialSamplerType, sampler))
        assert graph.connect_material_expressions(coords, "", sample, "UVs")
        return sample

    a = ripple(-280, "return P.xy*.0031+float2(.028,-.013)*T;")
    b = ripple(150, "return P.yx*.0068+float2(.021,.044)*T;")
    normal = custom("Surface normals", -430, 300, 3,
                    "return normalize(float3(A.xy*.68+B.xy*.46,1));", A=a, B=b)
    color = node("VectorParameter", -930, -595, parameter_name="Color",
                 default_value=ue.LinearColor(.08, .7, .014, 1))
    glow = custom("Luminous eddies", -430, -130, 3, """
float2 v=A.xy+.52*B.yx;
float flow=dot(v,float2(.77,-.63));
float edge=1-smoothstep(.012,.067,abs(flow-.16));
float body=smoothstep(-.17,.24,flow);
return C.rgb*(.075+.67*body)+float3(.47,1.4,.045)*edge*min(C.g,1.0);
""", A=a, B=b, C=color)
    for prop, expr in [
        ("BASE_COLOR", node("Constant3Vector", -355, -470, constant=ue.LinearColor(.018,.096,.005,1))),
        ("ROUGHNESS", node("Constant", -370, 120, r=.13)),
        ("NORMAL", normal),
        ("EMISSIVE_COLOR", glow),
    ]:
        assert graph.connect_material_property(expr, "", getattr(ue.MaterialProperty, "MP_" + prop))
    assert assets.save_loaded_asset(film, only_if_is_dirty=False)


if not assets.does_asset_exist(film_path):
    make_film()
film = ue.load_asset(film_path)
assert film.get_editor_property("used_with_instanced_static_meshes")
assert graph.get_material_property_input_node(film, ue.MaterialProperty.MP_NORMAL)
ue.log("Drey verified " + film_path)

