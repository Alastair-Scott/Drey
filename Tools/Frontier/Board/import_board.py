"""Import the baked sequence only. Check every frame before saving the new package."""

import json
from pathlib import Path

import unreal as u

work = Path(__file__).resolve().parents[3] / "Saved/Frontier/Board"
dest = "/Game/Frontier"
name = "A_Board"
sk = u.load_asset("/Game/RetroFuturisticSoldier/Meshes/SK_Mannequin")
idle = u.load_asset("/Game/RetroFuturisticSoldier/Anims/Unarmed/MM_Idle")
assert sk and idle.get_editor_property("skeleton") == sk
bones = list(sk.get_reference_pose().get_bone_names())

opts = u.FbxImportUI()
opts.automated_import_should_detect_type = False
opts.mesh_type_to_import = u.FBXImportType.FBXIT_ANIMATION
opts.skeleton = sk
opts.import_mesh = False
opts.import_animations = True
opts.import_materials = False
opts.import_textures = False
opts.create_physics_asset = False
data = opts.get_editor_property("anim_sequence_import_data")
data.set_editor_property("use_default_sample_rate", False)
data.set_editor_property("custom_sample_rate", 60)
data.set_editor_property("import_bone_tracks", True)

task = u.AssetImportTask()
task.filename = str(work / "A_Board.fbx")
task.destination_name = name
task.destination_path = dest
task.automated = True
task.replace_existing = True
task.replace_existing_settings = True
task.factory = u.FbxFactory()
task.options = opts
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
clip = next((obj for obj in task.get_objects() if isinstance(obj, u.AnimSequence)), None)
assert clip and clip.get_path_name() == f"{dest}/{name}.{name}", task.imported_object_paths
assert sk == clip.get_editor_property("skeleton")
assert bones == list(sk.get_reference_pose().get_bone_names())
length = clip.get_play_length()
u.log(f"BOARD imported {clip.get_path_name()}, duration {length}")
assert abs(length - 2.5) < 0.001

ext = u.AnimPoseExtensions
settings = u.AnimPoseEvaluationOptions()
standing = ext.get_anim_pose_at_time(idle, 0, settings)
expected = json.loads((work / "expected.json").read_text())
worst = {}
initial = {}


def point(pose, joint):
    return ext.get_bone_pose(pose, joint, u.AnimPoseSpaces.WORLD).translation


for i, row in enumerate(expected):
    pose = ext.get_anim_pose_at_time(clip, min(length, i / 60), settings)
    for joint, (x, y, z) in row.items():
        actual = point(pose, joint)
        target = u.Vector(x, -y, z)
        if i == 0:
            prior = point(standing, joint)
            initial[joint] = (actual - prior).length()
            u.log(f"BOARD start {joint} idle={prior} actual={actual} predicted={target}")
        if i == 150:
            u.log(f"BOARD end {joint} actual={actual} predicted={target}")
        worst[joint] = max(worst.get(joint, 0), (actual - target).length())
    worst["root"] = max(worst.get("root", 0), point(pose, "root").length())
u.log(f"BOARD maximum deviation in cm {worst}. Idle deviation in cm {initial}")
assert len(expected) == 151 and max(worst.values()) < 1.5 and max(initial.values()) < 1.5
assert u.EditorAssetLibrary.save_loaded_asset(clip, False)
(work / "validation.json").write_text(json.dumps(dict(worst=worst, idle=initial), indent=2))
u.log("BOARD_OK")
