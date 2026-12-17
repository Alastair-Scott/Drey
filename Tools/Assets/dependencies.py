"""Run in Unreal's Python commandlet. Report missing packages and editor-only candidates."""
from pathlib import Path
import json
import unreal as ue

root = Path(__file__).resolve().parents[2]
work = root / "Saved/Packaging"
work.mkdir(parents=True, exist_ok=True)
registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(["/Game"], force_rescan=True)
options = ue.AssetRegistryDependencyOptions(include_hard_package_references=True,
                                            include_soft_package_references=True)
packages = {str(a.package_name) for a in registry.get_assets_by_path("/Game", recursive=True)}
references = {}
for package in sorted(packages):
    references[package] = sorted(str(dep) for dep in registry.get_dependencies(package, options) or []
                                 if str(dep).startswith("/Game/"))

known = {key.lower() for key in packages}
missing = {key: [dep for dep in deps if dep.lower() not in known] for key, deps in references.items()}
missing = {key: deps for key, deps in missing.items() if deps}
report = {"references": references, "missing": missing}
manifest = work / "CookedFiles.txt"
if manifest.exists():
    files = (row.split("\t")[0] for row in manifest.read_text().splitlines())
    cooked = {"/Game/" + name[len("Drey/Content/"):].rsplit(".", 1)[0] for name in files
              if name.startswith("Drey/Content/") and name.endswith((".umap", ".uasset"))}
    report["outside_cook"] = sorted(packages - cooked)
    report["outside_registry"] = sorted(cooked - packages)
    ue.log(f"Drey: {len(cooked)} cooked, {len(packages - cooked)} outside the cook")
(work / "Dependencies.json").write_text(json.dumps(report, indent=2))
ue.log(f"Drey: {len(packages)} registered, {len(missing)} with unresolved project references")
if missing:
    raise RuntimeError(f"Unresolved project dependencies: {missing}")
