"""Finish a private staging copy of the four PStudio props in UE 5.9."""
from pathlib import Path
import unreal as ue

project = Path(ue.Paths.project_dir()).resolve()
if project != Path(__file__).resolve().parents[2] / "Saved/Integration/CombatArt/Finish":
    raise RuntimeError("Only run on the isolated subset. Never change the Fab originals.")

graph = ue.MaterialEditingLibrary
registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(["/Game/Pack"], force_rescan=True)


def finish(mat):
    prop = ue.MaterialProperty.MP_BASE_COLOR
    original = graph.get_material_property_input_node(mat, prop)
    if not isinstance(original, ue.MaterialExpressionTextureSample):
        return  # Leave glass, numbers and completed materials alone.
    tint = graph.create_material_expression(mat, ue.MaterialExpressionVectorParameter, -980, -620)
    tint.set_editor_property("parameter_name", "DreyStripe")
    tint.set_editor_property("default_value", ue.LinearColor(1, .13, .02, 1))
    # Keep texture wear and markings. Pick out saturated paint and the brightest panels.
    coat = graph.create_material_expression(mat, ue.MaterialExpressionCustom, -410, -540)
    pins = []
    for label in ("Albedo", "Stripe"):
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", label)
        pins.append(pin)
    coat.set_editor_property("inputs", pins)
    coat.set_editor_property("description", "Drey gunmetal and pod paint")
    coat.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    coat.set_editor_property("code", """
float3 c = Albedo.rgb;
float y = dot(c, float3(.2126,.7152,.0722));
float peak = max(c.r,max(c.g,c.b));
float chroma = peak-min(c.r,min(c.g,c.b));
float paint = max(smoothstep(.09,.27,chroma),.48*smoothstep(.42,.78,y));
float3 alloy = lerp(y.xxx,c,.22)*float3(.42,.49,.57);
return lerp(alloy,Stripe.rgb*(.16+.65*peak),paint);
""")
    assert graph.connect_material_expressions(original, "RGB", coat, "Albedo")
    assert graph.connect_material_expressions(tint, "", coat, "Stripe")
    assert graph.connect_material_property(coat, "", prop)
    graph.recompile_material(mat)
    assert ue.EditorAssetLibrary.save_loaded_asset(mat, False)
    ue.log("Finished " + mat.get_path_name())


for asset in registry.get_assets_by_path("/Game/Pack", recursive=True):
    kind = str(asset.asset_class_path.asset_name)
    if kind == "Texture2D":
        tex = asset.get_asset()
        result = ue.TextureAssetActionsBlueprintFns.resize_texture_source(tex, 2048)
        assert result != ue.TextureAssetActionsBlueprintReturn.ERROR, tex.get_name()
        if result == ue.TextureAssetActionsBlueprintReturn.SUCCESS:
            assert ue.EditorAssetLibrary.save_loaded_asset(tex, False)
    elif kind == "Material":
        finish(asset.get_asset())
