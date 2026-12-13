import unreal,json
from pathlib import Path
root=Path(r'C:/Projects/Random/xy-game')
task=unreal.AssetImportTask();task.filename=str(root/'Assets/Creatures/NibblerV2/GroomProbe.abc');task.destination_path='/Game/NibblerV2/Probe';task.automated=True;task.save=True;task.replace_existing=True
o=unreal.GroomImportOptions();c=unreal.GroomConversionSettings();c.scale=unreal.Vector(100,100,100);o.conversion_settings=c;task.options=o
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
assets=[unreal.load_asset(p) for p in task.imported_object_paths]
(root/'Saved/NibblerGroomProbe.txt').write_text('\n'.join(str(a.get_path_name())+' '+str(a.get_class().get_name())+' '+str(a.get_editor_property('hair_groups_info')) for a in assets))
