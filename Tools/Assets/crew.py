"""Redirect missing optional mannequin previews to the supplied character in a disposable copy."""
from pathlib import Path
import unreal as ue

assert Path(ue.Paths.project_dir()).resolve().name=='Crew'
root='/Game/RetroFuturisticSoldier/'
registry=ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous([root],force_rescan=True)
assets=ue.EditorAssetLibrary
tools=ue.AssetToolsHelpers.get_asset_tools()
target=ue.SoftObjectPath(root+'Meshes/SKM_Soldier_Manny.SKM_Soldier_Manny')
mapping={ue.SoftObjectPath('/Game/Characters/Mannequins/Meshes/'+stem+'.'+stem):target
         for stem in ('SKM_Manny_Simple','SKM_Quinn_Simple','SKM_Manny')}
hard=ue.AssetRegistryDependencyOptions(include_hard_package_references=True,include_soft_package_references=False)
soft=ue.AssetRegistryDependencyOptions(include_hard_package_references=False,include_soft_package_references=True)
for a in registry.get_assets_by_path(root,recursive=True):
    name=str(a.package_name)
    if str(a.asset_class_path.asset_name) not in ('Skeleton','AnimSequence'):
        continue
    if '/Attack/' in name or name.endswith('MM_WallJump'):
        continue
    deps=[str(d) for d in registry.get_dependencies(name,soft) or [] if str(d).startswith('/Game/Characters/')]
    if not deps:
        continue
    ue.log('Preview redirects '+name+' '+str(deps))
    assert not any(str(d).startswith('/Game/Characters/') for d in registry.get_dependencies(name,hard) or [])
    obj=ue.load_asset(name)
    assert obj
    tools.rename_referencing_soft_object_paths([obj.get_outermost()],mapping)
    assert assets.save_loaded_asset(obj,False),name
