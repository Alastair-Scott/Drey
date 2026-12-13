"""Import the board art and create the isolated Orbital lobby level."""
from pathlib import Path
import unreal as ue

root = Path(__file__).resolve().parents[2]
art = root / "mockups/Blackpine-v1/Art"
level = "/Game/Orbital/Maps/L_Orbital"
assets = ue.EditorAssetLibrary
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
tools = ue.AssetToolsHelpers.get_asset_tools()

for name in ("bridge", "bay", "crew", "descent"):
    task = ue.AssetImportTask()
    task.filename = str(art / f"{name}.png")
    task.destination_path = "/Game/Orbital/Art"
    task.automated = True
    task.replace_existing = True
    task.save = False
    tools.import_asset_tasks([task])
    texture = ue.load_asset(f"{task.destination_path}/{name}")
    if not task.imported_object_paths or not isinstance(texture, ue.Texture2D):
        raise RuntimeError(f"Import failed for {name}")
    texture.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_EDITOR_ICON)
    texture.set_editor_property("lod_group", ue.TextureGroup.TEXTUREGROUP_UI)
    texture.set_editor_property("mip_gen_settings", ue.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    texture.set_editor_property("srgb", True)
    if not assets.save_loaded_asset(texture, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {name}")
    ue.log(f"Orbital {texture.get_path_name()} {texture.blueprint_get_size_x()} x {texture.blueprint_get_size_y()}")

load_or_create = levels.load_level if assets.does_asset_exist(level) else levels.new_level
if not load_or_create(level):
    raise RuntimeError(f"Could not open {level}")

# The screen is rendered by Slate. A start still gives GameMode a valid login spot.
if not any(isinstance(a, ue.PlayerStart) for a in actors.get_all_level_actors()):
    start = actors.spawn_actor_from_class(ue.PlayerStart, ue.Vector(0, 0, 150))
    start.set_actor_label("Orbital login")
if not levels.save_current_level() or not levels.load_level(level):
    raise RuntimeError("Could not save and reopen Orbital")
if not any(isinstance(a, ue.PlayerStart) for a in actors.get_all_level_actors()):
    raise RuntimeError("Missing login start")
ue.log(f"ORBITAL_OK {level}")
