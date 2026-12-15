"""Import the thigh pouch and its UV-anchored weathered canvas in UE 5.9."""

from pathlib import Path
import unreal as u

root = Path(__file__).resolve().parents[2]
dest = "/Game/Frontier"
tools = u.AssetToolsHelpers.get_asset_tools()
assets = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
key = "M_MedicPouch"
mat = (
    assets.load_asset(dest + "/" + key)
    if assets.does_asset_exist(dest + "/" + key)
    else tools.create_asset(key, dest, u.Material, u.MaterialFactoryNew())
)
edit.delete_all_material_expressions(mat)
coords = edit.create_material_expression(mat, u.MaterialExpressionTextureCoordinate, -750, 0)
paint = edit.create_material_expression(mat, u.MaterialExpressionCustom, -420, 0)
pin = u.CustomInput()
pin.set_editor_property("input_name", "UV")
paint.set_editor_property("inputs", [pin])
paint.set_editor_property("description", "Cotton duck, worn bindings and faded stencil")
paint.set_editor_property("output_type", u.CustomMaterialOutputType.CMOT_FLOAT3)
paint.set_editor_property(
    "code",
    """
struct Canvas {
    float hash(float2 x) {
        float3 p = frac(x.xyx*float3(.1031,.11369,.13787));
        p += dot(p,p.yzx+19.19);
        return frac((p.x+p.y)*p.z);
    }
    float noise(float2 q) {
        float2 i=floor(q), t=frac(q);
        t=t*t*(3.-2.*t);
        return lerp(lerp(hash(i),hash(i+float2(1,0)),t.x),
                    lerp(hash(i+float2(0,1)),hash(i+1),t.x),t.y);
    }
};
Canvas c;
float tile=floor(UV.x);
float2 uv=frac(UV);
float2 p=uv-.5;
float grain=c.noise(uv*55.);
float stain=c.noise(uv*5.+float2(12,3))*.64+c.noise(uv*14.)*.36;
float2 margin=.5-abs(p);
float dist=min(margin.x,margin.y);
float fray=1.-smoothstep(.01,.11,dist+.05*(grain-.5));
float weave=sin(uv.x*391.)*sin(uv.y*517.)*saturate(1.-length(fwidth(uv))*52.);
float3 base=float3(.124,.089,.057);
if(tile==1) base=float3(.035,.029,.021);
if(tile==2) base=float3(.158,.121,.077);
if(tile==3) base=float3(.073,.070,.061);
if(tile==4) {
    float2 q=abs(p*float2(1.19,1) + (grain-.5)*.025);
    float mark=max(q.x,q.y)-.36;
    mark=max(mark,min(q.x,q.y)-.122);
    float ink=(1.-smoothstep(-.021,.019,mark))*smoothstep(.12,.38,grain+stain*.19);
    base=lerp(float3(.324,.27,.181),float3(.214,.017,.009),ink);
}
float stitch=1.-smoothstep(.003,.015,abs(dist-.053));
stitch *= smoothstep(.2,.45,frac((margin.x<margin.y ? uv.y:uv.x)*22.));
base *= .18+.58*stain+.26*grain+.08*weave;
base += float3(.058,.044,.029)*(fray*grain+.6*stitch);
return base * smoothstep(-.115,.032,dist);
""",
)
assert edit.connect_material_expressions(coords, "", paint, "UV")
assert edit.connect_material_property(paint, "", u.MaterialProperty.MP_BASE_COLOR)
for field, value, y in [
    (u.MaterialProperty.MP_ROUGHNESS, 0.89, 320),
    (u.MaterialProperty.MP_SPECULAR, 0.19, 470),
]:
    node = edit.create_material_expression(mat, u.MaterialExpressionConstant, -400, y)
    node.set_editor_property("r", value)
    assert edit.connect_material_property(node, "", field)
assert not edit.recompile_material(mat)
assert assets.save_loaded_asset(mat, False)
task = u.AssetImportTask()
task.filename = str(root / "Saved/Frontier/SM_MedicPouch.fbx")
task.destination_path = dest
task.automated = True
task.replace_existing = True
task.factory = u.FbxFactory()
opts = u.FbxImportUI()
opts.automated_import_should_detect_type = False
opts.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
opts.import_materials = False
opts.import_textures = False
data = opts.get_editor_property("static_mesh_import_data")
data.set_editor_property("generate_lightmap_u_vs", False)
data.set_editor_property("auto_generate_collision", False)
data.set_editor_property("normal_import_method", u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
task.options = opts
tools.import_asset_tasks([task])
mesh = task.get_objects()[0]
assert mesh.get_path_name() == dest + "/SM_MedicPouch.SM_MedicPouch"
assert 16 < mesh.get_bounds().box_extent.z * 2 < 18
mesh.set_material(0, mat)
assert assets.save_loaded_asset(mesh, False)
u.log(f"POUCH_OK {mesh.get_num_triangles(0)} {mesh.get_bounds()}")
