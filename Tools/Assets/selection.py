"""Reload only installed packages. No vendor samples are available to mask missing dependencies."""
from pathlib import Path
import json
import unreal as ue

project = Path(ue.Paths.project_dir()).resolve()
assert project.name=='Selection'
registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(['/Game','/Fab','/ACLPlugin'],force_rescan=True)
expected = json.loads((project.parent/'selection.json').read_text())
actual = {str(a.package_name):str(a.asset_class_path.asset_name) for a in registry.get_assets_by_path('/Game',recursive=True)}
assert actual==expected, (actual.keys()-expected.keys(),expected.keys()-actual.keys())
options = ue.AssetRegistryDependencyOptions(include_hard_package_references=True,include_soft_package_references=True)
missing = []
loaded = 0
for path,kind in sorted(expected.items()):
    for ref in registry.get_dependencies(path,options) or []:
        name = str(ref)
        if name.startswith(('/Script/','/Engine/')) or name in actual:
            continue
        if name.startswith(('/Fab/','/ACLPlugin/')) and registry.get_assets_by_package_name(name):
            continue
        missing.append((path,name))
    obj = ue.load_asset(path)
    assert obj and obj.get_class().get_name()==kind, path
    loaded += 1
assert not missing, missing[:20]
ue.log(f'Checked {len(actual)} packages. Loaded {loaded} assets. No unresolved package references.')
