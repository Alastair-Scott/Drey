"""Run after prepare.py and bind.py with UE 5.9 PythonScript and commandlet rendering."""

from pathlib import Path
import json
import os
import unreal as u

root = Path(__file__).resolve().parents[2]
assert Path(u.Paths.project_dir()).resolve() == root
stage = root / "Saved/Frontier/Direct"
dest = "/Game/Frontier"
tools = u.AssetToolsHelpers.get_asset_tools()
assets = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
sk = u.load_asset("/Game/RetroFuturisticSoldier/Meshes/SK_Mannequin")
bones = list(sk.get_reference_pose().get_bone_names())
editor = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)


def save(obj):
    assert assets.save_loaded_asset(obj, False), obj.get_path_name()


def load_file(f, opts=None):
    task = u.AssetImportTask()
    task.filename = str(f)
    task.destination_path = dest
    task.destination_name = f.stem
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    if opts:
        task.factory = u.FbxFactory()
        task.options = opts
    else:
        task.factory = u.TextureFactory()
    tools.import_asset_tasks([task])
    obj = next((x for x in task.get_objects() if x.get_name() == f.stem), None)
    assert obj and obj.get_path_name() == dest + "/" + f.stem + "." + f.stem, (
        f,
        task.imported_object_paths,
    )
    return obj


def surface(name, crew):
    key = "M_" + name
    path = dest + "/" + key
    mat = (
        u.load_asset(path)
        if assets.does_asset_exist(path)
        else tools.create_asset(key, dest, u.Material, u.MaterialFactoryNew())
    )
    edit.delete_all_material_expressions(mat)
    if crew:
        mat.set_editor_property("used_with_skeletal_mesh", True)

    def sample(slot, y, compression, sampler):
        t = load_file(stage / name / f"T_{name}_{slot}.png")
        t.set_editor_property("compression_settings", compression)
        t.set_editor_property("srgb", slot == "Base")
        if crew or name in ("Seat", "DropPod", "Table"):
            # Keep close-up assets resident across the abrupt changes in camera position.
            t.set_editor_property("never_stream", True)
            if crew:
                t.set_editor_property("lod_group", u.TextureGroup.TEXTUREGROUP_CHARACTER)
            if slot == "Base":
                t.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_BC7)
                t.set_editor_property("mip_gen_settings", u.TextureMipGenSettings.TMGS_SHARPEN3)
        save(t)
        node = edit.create_material_expression(mat, u.MaterialExpressionTextureSample, -500, y)
        node.set_editor_property("texture", t)
        node.set_editor_property("sampler_type", sampler)
        return node

    tc = u.TextureCompressionSettings
    sm = u.MaterialSamplerType
    prop = u.MaterialProperty
    base = sample("Base", -410, tc.TC_DEFAULT, sm.SAMPLERTYPE_COLOR)
    orm = sample("ORM", -110, tc.TC_MASKS, sm.SAMPLERTYPE_MASKS)

    for node, channel, field in [
        (base, "RGB", prop.MP_BASE_COLOR),
        (orm, "G", prop.MP_ROUGHNESS),
        (orm, "B", prop.MP_METALLIC),
    ]:
        assert edit.connect_material_property(node, channel, field)
    mat.set_editor_property("two_sided", True)
    errors = edit.recompile_material(mat)
    assert not errors, list(errors)
    save(mat)
    return mat


def install(name):
    crew = name in ("Ash", "Finch", "Rook", "Pip")
    key = ("SK_" if crew else "SM_") + name
    pod_piece = name in ("PodShell", "PodHatch")
    f = stage / ("DropPod" if pod_piece else name) / (key + ".fbx")
    opt = u.FbxImportUI()
    opt.automated_import_should_detect_type = False
    opt.mesh_type_to_import = (
        u.FBXImportType.FBXIT_SKELETAL_MESH if crew else u.FBXImportType.FBXIT_STATIC_MESH
    )
    opt.import_as_skeletal = crew
    opt.import_mesh = True
    opt.import_animations = False
    opt.import_materials = False
    opt.import_textures = False
    if crew:
        data = opt.get_editor_property("skeletal_mesh_import_data")
        data.set_editor_property(
            "normal_import_method", u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        )
        opt.skeleton = sk
        opt.create_physics_asset = False
        rig = json.loads((stage / name / "rig.json").read_text())
    else:
        data = opt.get_editor_property("static_mesh_import_data")
        for k, v in dict(
            combine_meshes=True,
            convert_scene=True,
            convert_scene_unit=True,
            generate_lightmap_u_vs=False,
            auto_generate_collision=False,
            remove_degenerates=True,
            normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
        ).items():
            data.set_editor_property(k, v)
    mesh = load_file(f, opt)
    bounds = mesh.get_bounds()
    u.log(f"FRONTIER inspecting {key} {bounds}")
    if crew:
        assert mesh.get_editor_property("skeleton") == sk and bones == list(
            sk.get_reference_pose().get_bone_names()
        )
        assert 176 < 2 * bounds.box_extent.z < 190
        count = editor.list_lo_ds(mesh)[0].num_triangles
        assert abs(count - rig["triangles"]) < rig["triangles"] * 0.01
        slots = list(mesh.get_editor_property("materials"))
        # The legacy FBX reimporter can keep the previous slot beside the unnamed one.
        assert slots and editor.list_lo_ds(mesh)[0].num_sections == 1
        material = surface(name, True)
        for slot in slots:
            slot.set_editor_property("material_interface", material)
        mesh.set_editor_property("materials", slots)
    else:
        count = mesh.get_num_triangles(0)
        floor = 20.0 if name == "PodHatch" else 0.0
        assert abs(bounds.origin.z - bounds.box_extent.z - floor) < 0.2 and count > 1000
        if pod_piece:
            assert len(mesh.get_editor_property("static_materials")) == 2
            mesh.set_material(0, u.load_asset(dest + "/M_DropPod"))
            mesh.set_material(1, u.load_asset("/Game/Orbital/Art/M_OrbitHull"))
            save(mesh)
            return count
        material = surface(name, False)
        for index in range(max(1, len(mesh.get_editor_property("static_materials")))):
            mesh.set_material(index, material)
    save(mesh)
    u.log(f"FRONTIER installed {key} {count}")
    return count


names = json.loads((root / "Assets/Frontier/References/prompts.json").read_text())
selected = os.environ.get("DREY_FRONTIER", "").split() or [*names, "PodShell", "PodHatch"]
report = {name: install(name) for name in selected}
(stage / "import.json").write_text(json.dumps(report, indent=2))
u.log(f"IMPORT_OK {len(report)}")
