"""UE 5.9 Python commandlet. Only the generated Waves tree belongs in Content."""
import os
from pathlib import Path
import wave
import unreal as ue

root = Path(__file__).resolve().parents[2]
waves = root / "Assets/Audio/Waves"
verify = os.getenv("DREY_AUDIO_CHECK") == "1"
tools = ue.AssetToolsHelpers.get_asset_tools()
stages = {"CombatStage": "Combat", "MatriarchStage": "Matriarch"}
group = stages.get(Path(ue.Paths.project_dir()).name, "*")
files = sorted(waves.glob(f"{group}/*.wav"))
if not files:
    raise RuntimeError("Render Waves first")

for file in files:
    folder = "/Game/Audio/" + file.parent.name
    path = folder + "/" + file.stem
    looping = file.stem.endswith("_Loop")
    with wave.open(str(file), "rb") as wav:
        if wav.getframerate() != 48000 or wav.getsampwidth() != 2 or wav.getnchannels() not in (1,2):
            raise RuntimeError(f"Unexpected PCM format in {file}")
        duration = wav.getnframes()/wav.getframerate()
        channels = wav.getnchannels()
    importing = not verify and (os.getenv("DREY_AUDIO_REFRESH") == "1"
                                or not ue.EditorAssetLibrary.does_asset_exist(path))
    if importing:
        task = ue.AssetImportTask()
        task.filename = str(file)
        task.destination_path = folder
        task.automated = True
        task.replace_existing = True
        task.save = False
        tools.import_asset_tasks([task])
        if not task.imported_object_paths:
            raise RuntimeError(f"Import failed for {path}")
    asset = ue.load_asset(path)
    if not isinstance(asset, ue.SoundWave):
        raise RuntimeError(f"Missing SoundWave {path}")
    if importing:
        asset.set_editor_property("looping", looping)
        asset.set_editor_property("compression_quality", 85)
        if not ue.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save {path}")
    if asset.get_editor_property("looping") != looping or asset.get_editor_property("compression_quality") != 85:
        raise RuntimeError(f"Playback settings differ for {path}")
    if asset.get_editor_property("num_channels") != channels or abs(asset.get_editor_property("duration") - duration) > .0001:
        raise RuntimeError(f"Channel count or duration differs for {path}")
    ue.log(f"DREY_WAVE {path} loop={looping} source={duration:.4f}s channels={channels}")

ue.log(f"DREY_AUDIO_OK count={len(files)} verify={verify}")

