import unreal as u
from pathlib import Path

root = Path(u.Paths.project_saved_dir()) / "Frontier"
root.mkdir(parents=True, exist_ok=True)
asset = u.load_asset("/Game/RetroFuturisticSoldier/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd")
t = u.AssetExportTask()
t.object = asset
t.automated = True
t.prompt = False
t.replace_identical = True
t.filename = str(root / "jog.fbx")
t.exporter = u.AnimSequenceExporterFBX()
opt = u.FbxExportOption()
opt.level_of_detail = False
opt.collision = False
opt.export_preview_mesh = True
t.options = opt
assert u.Exporter.run_asset_export_task(t)
u.log("Reference jog export complete")
