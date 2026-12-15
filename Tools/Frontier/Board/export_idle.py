import unreal as u
from pathlib import Path

root = Path(u.Paths.project_saved_dir()) / "Frontier/Board"
root.mkdir(parents=True, exist_ok=True)
asset = u.load_asset("/Game/RetroFuturisticSoldier/Anims/Unarmed/MM_Idle")
t = u.AssetExportTask()
t.object = asset
t.automated = True
t.prompt = False
t.replace_identical = True
t.filename = str(root / "idle.fbx")
t.exporter = u.AnimSequenceExporterFBX()
opt = u.FbxExportOption()
opt.level_of_detail = False
opt.collision = False
opt.export_preview_mesh = True
t.options = opt
assert u.Exporter.run_asset_export_task(t)
u.log("Reference idle export complete")
