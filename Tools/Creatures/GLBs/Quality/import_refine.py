"""Apply the measured weight corrections and matching fur to the existing Drey packages."""
from pathlib import Path
import hashlib
import json
import unreal as ue

root = Path(__file__).resolve().parents[4]
assert Path(ue.Paths.project_dir()).resolve() == root
stage = root / 'Saved/Brood/Refine'
inputs = json.loads((stage / 'weights.json').read_text())
assert set(inputs) == {'Bulwark', 'Matriarch'}
editor = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)


def links(mesh):
    slots = mesh.get_editor_property('materials')
    assert len(slots) == 1
    return (mesh.get_editor_property('skeleton'), mesh.get_editor_property('physics_asset'),
            slots[0].get_editor_property('material_interface'))


def update(path, files, triangles):
    mesh = ue.load_asset(path)
    before = links(mesh)
    rows = editor.list_lo_ds(mesh)
    sizes = [row.screen_size for row in rows]
    assert triangles == [row.num_triangles for row in rows], path
    for index, file in enumerate(files):
        assert editor.import_lod(mesh, index, str(file)) == index, file
    assert before == links(mesh)
    for row, size, count in zip(editor.list_lo_ds(mesh), sizes, triangles, strict=True):
        assert row.num_sections == 1 and row.num_triangles == count
        assert abs(row.screen_size-size) < .0002
    ue.log(f'REFINE validated {path} {triangles}')
    return mesh


meshes = []
for form, levels in inputs.items():
    directory = f'/Game/Brood/{form}/SK_{form}/SkeletalMeshes'
    files = []
    for level in levels:
        file = stage / level['mesh']
        assert hashlib.sha256(file.read_bytes()).hexdigest() == level['sha256']
        files.append(file)
    meshes.append(update(f'{directory}/SK_{form}', files, [level['triangles'] for level in levels]))
    fur = root / f'Assets/Creatures/Rigged/Fur/SK_Fur_{form}.glb'
    meshes.append(update(f'/Game/Brood/Fur/SK_Fur_{form}', [fur], [7300 if form == 'Bulwark' else 12800]))

for mesh in meshes:
    assert ue.EditorAssetLibrary.save_loaded_asset(mesh, False)
ue.log('REFINE DONE')
