"""Make matte Frontier variants of the installed Drey prop finishes. Preserve the source pack."""

import unreal as u

assets = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
prop = u.MaterialProperty
kits = {
    "Lead": "b_w_aasault_rifle/material",
    "Scout": "Sci_fi_shoot_gun/Material",
    "Heavy": "B_W_Mini_Gun/Material",
    "Medic": "b_w_smg_mini/material",
}

# Keep the original wear, normal maps and decals. Reserve the pod colour for
# painted areas and limit glare under the fitting room's large area lights.
coat = """
float3 c = Albedo.rgb;
float peak = max(c.r, max(c.g,c.b));
float chroma = peak - min(c.r,min(c.g,c.b));
float y = dot(c,float3(.2126,.7152,.0722));
float3 steel = lerp(y.xxx, c, .18)*float3(.09,.105,.116) + .011;
float3 paint = Stripe.rgb * (.08 + .18 * peak);
return lerp(steel, paint, smoothstep(.13,.35,chroma));
"""


def finish(source, role):
    source_mat = assets.load_asset(source)
    if not isinstance(source_mat, u.Material):
        return False
    old = edit.get_material_property_input_node(source_mat, prop.MP_BASE_COLOR)
    if not isinstance(old, u.MaterialExpressionCustom):
        return False
    key = f"/Game/Frontier/Kit/{role}_{source_mat.get_name()}"
    if assets.does_asset_exist(key):
        mat = assets.load_asset(key)
    else:
        mat = assets.duplicate_asset(source, key)
    base = edit.get_material_property_input_node(mat, prop.MP_BASE_COLOR)
    base.set_editor_property("code", coat)
    for field, minimum, maximum, y in (
        (prop.MP_ROUGHNESS, 0.48, 0.89, 150),
        (prop.MP_METALLIC, 0.08, 0.57, 300),
    ):
        node = edit.get_material_property_input_node(mat, field)
        if not isinstance(node, u.MaterialExpressionClamp):
            channel = edit.get_material_property_input_node_output_name(mat, field)
            limit = edit.create_material_expression(mat, u.MaterialExpressionClamp, -260, y)
            assert edit.connect_material_expressions(node, channel, limit, "")
            assert edit.connect_material_property(limit, "", field)
            node = limit
        node.set_editor_property("min_default", minimum)
        node.set_editor_property("max_default", maximum)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    assert not edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat, False)
    return True


count = sum(
    finish(path, role)
    for role, folder in kits.items()
    for path in assets.list_assets("/Game/Pack/" + folder, recursive=False)
)
assert count == 14, count
u.log(f"KIT_OK {count}")
