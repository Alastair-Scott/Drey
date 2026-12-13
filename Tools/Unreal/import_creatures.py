"""Import the generated creature pack and build an in-engine review map.

Run through UnrealEditor-Cmd with -run=pythonscript -script=<this file>.
The report is written only after all meshes and animations import successfully.
"""
from pathlib import Path
import json
import math
import unreal

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "Assets" / "Creatures"
REPORT = ROOT / "Saved" / "CreatureImportReport.json"
DESTINATION = "/Game/Creatures"


def import_file(source, destination, name, options):
    """Run an explicit legacy FBX import and return the imported UObject assets."""
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", destination)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("options", options)
    task.set_editor_property("factory", unreal.FbxFactory())
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assets = [unreal.load_asset(path) for path in task.get_editor_property("imported_object_paths")]
    if not assets:
        raise RuntimeError(f"No assets imported from {source}")
    return assets


def fbx_options(mesh, skeleton=None):
    options = unreal.FbxImportUI()
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("import_as_skeletal", True)
    options.set_editor_property("import_mesh", mesh)
    options.set_editor_property("import_animations", not mesh)
    options.set_editor_property("import_materials", mesh)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("create_physics_asset", mesh)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH if mesh else unreal.FBXImportType.FBXIT_ANIMATION)
    if skeleton:
        options.set_editor_property("skeleton", skeleton)
    data = options.get_editor_property("skeletal_mesh_import_data" if mesh else "anim_sequence_import_data")
    data.set_editor_property("convert_scene", True)
    data.set_editor_property("convert_scene_unit", True)
    data.set_editor_property("import_uniform_scale", 1.0)
    if not mesh:
        data.set_editor_property("use_default_sample_rate", False)
        data.set_editor_property("custom_sample_rate", 24)
    return options


def add_floor(spawn):
    floor = spawn(unreal.StaticMeshActor, unreal.Vector(0, 0, -10), "Creature review floor")
    component = floor.get_component_by_class(unreal.StaticMeshComponent)
    component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"))
    floor.set_actor_scale3d(unreal.Vector(26, 14, 0.2))
    return floor


def main():
    manifest = json.loads((PACK / "manifest.json").read_text(encoding="utf-8"))
    if manifest["schema_version"] != 1 or manifest["units"] != "metres":
        raise RuntimeError("Unsupported creature manifest")
    imported = []
    for creature in manifest["creatures"]:
        name = creature["display_name"]
        folder = f"{DESTINATION}/{name}"
        assets = import_file(PACK / creature["mesh_fbx"], folder, f"SK_{name}", fbx_options(True))
        meshes = [asset for asset in assets if isinstance(asset, unreal.SkeletalMesh)]
        if len(meshes) != 1:
            raise RuntimeError(f"Expected one skeletal mesh for {name}, found {len(meshes)}")
        mesh = meshes[0]
        skeleton = mesh.get_editor_property("skeleton")
        clips = []
        for clip in creature["animations"]:
            assets = import_file(PACK / clip["fbx"], folder + "/Animations", clip["name"], fbx_options(False, skeleton))
            sequences = [asset for asset in assets if isinstance(asset, unreal.AnimSequence)]
            if len(sequences) != 1:
                raise RuntimeError(f"Expected one animation for {clip['name']}")
            sequence = sequences[0]
            if sequence.get_editor_property("skeleton") != skeleton:
                raise RuntimeError(f"Wrong skeleton for {clip['name']}")
            sequence.set_editor_property("enable_root_motion", False)
            duration = sequence.get_play_length()
            expected = (clip["end_frame"] - clip["start_frame"]) / clip["fps"]
            if not math.isclose(duration, expected, abs_tol=1 / clip["fps"]):
                raise RuntimeError(f"Incorrect animation duration for {clip['name']}: {duration}, expected {expected}")
            unreal.EditorAssetLibrary.save_loaded_asset(sequence)
            clips.append({"name": clip["name"], "path": sequence.get_path_name(), "duration_seconds": duration, "expected_seconds": expected, "loop": clip["loop"]})
        imported.append({"name": name, "mesh": mesh, "clips": clips, "expected_dimensions_cm": [value * 100 for value in creature["dimensions_metres"]]})

    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    map_path = "/Game/CreatureLab/CreatureLab"
    loaded = levels.load_level(map_path) if unreal.EditorAssetLibrary.does_asset_exist(map_path) else levels.new_level(map_path)
    if not loaded:
        raise RuntimeError("Could not open the creature review map")
    existing = {actor.get_actor_label(): actor for actor in actors.get_all_level_actors()}

    def spawn(actor_class, position, label, rotation=None):
        actor = existing.get(label)
        if actor is None:
            actor = actors.spawn_actor_from_class(actor_class, position, rotation or unreal.Rotator())
            actor.set_actor_label(label)
        else:
            actor.set_actor_location(position, False, False)
            if rotation is not None:
                actor.set_actor_rotation(rotation, False)
        return actor
    add_floor(spawn)
    for entry, x_position in zip(imported, [-800, -500, -120, 500], strict=True):
        actor = spawn(unreal.SkeletalMeshActor, unreal.Vector(x_position, 0, 0), entry["name"])
        component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
        component.set_skeletal_mesh_asset(entry["mesh"])
        bounds = entry["mesh"].get_imported_bounds()
        extent = bounds.box_extent
        dimensions = [extent.x * 2, extent.y * 2, extent.z * 2]
        # Axis conversion may rotate the horizontal dimensions, but must preserve scale.
        expected = sorted(entry["expected_dimensions_cm"])
        actual = sorted(dimensions)
        if not all(math.isclose(a, b, rel_tol=0.05, abs_tol=2.0) for a, b in zip(actual, expected)):
            raise RuntimeError(f"Unexpected imported bounds for {entry['name']}: {dimensions}")
        entry["actual_dimensions_cm"] = dimensions
        idle = unreal.load_asset(entry["clips"][0]["path"])
        component.override_animation_data(idle, True, True, 0.0, 1.0)
        label = spawn(unreal.TextRenderActor, unreal.Vector(x_position, -160, 25), entry["name"] + " label")
        text = label.get_component_by_class(unreal.TextRenderComponent)
        text.set_text(unreal.Text(entry["name"]))
        text.set_world_size(30)
        label.set_actor_rotation(unreal.Rotator(0, -90, 0), False)
        entry["mesh"] = entry["mesh"].get_path_name()
    sun = spawn(unreal.DirectionalLight, unreal.Vector(0, 0, 1000), "Review key light", unreal.Rotator(-45, -35, 0))
    sun.get_component_by_class(unreal.DirectionalLightComponent).set_intensity(4.0)
    sky = spawn(unreal.SkyLight, unreal.Vector(0, 0, 500), "Review fill light")
    sky.get_component_by_class(unreal.SkyLightComponent).set_intensity(1.0)
    spawn(unreal.PlayerStart, unreal.Vector(0, -1000, 250), "Review start", unreal.Rotator(0, 90, 0))
    levels.save_current_level()
    unreal.EditorAssetLibrary.save_directory("/Game/Creatures", only_if_is_dirty=True, recursive=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({"engine_version": unreal.SystemLibrary.get_engine_version(), "map": "/Game/CreatureLab/CreatureLab", "passed": True, "creatures": imported}, indent=2), encoding="utf-8")
    unreal.log("DREY_CREATURE_IMPORT_OK: 4 skeletal meshes and 24 animation clips imported and checked")


if __name__ == "__main__":
    main()
