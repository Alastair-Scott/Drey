"""Import the split cabinet and the render and collision layers without resaving the map."""
from pathlib import Path
import runpy
import unreal as ue

level = runpy.run_path(str(Path(__file__).with_name('level.py')))
folder = level['OUT'].parent / 'Mill'
dest = '/Game/Frontier/Blackpine'
for name, material in {
    'MillCollider': None,
    'TalusCollider': None,
    'SpillwayMill': '/Game/Blackpine/Materials/Night/M_RainSteel',
    'RelayBody': '/Game/Frontier/M_Relay',
    'RelayLever': '/Game/Frontier/M_Relay',
    'SawLine': '/Game/Frontier/M_Sawmill',
}.items():
    source = level['OUT'] / 'Frontier' if name == 'SpillwayMill' else folder
    mesh = level['import_mesh']('SM_' + name, source, dest, visual=material is not None,
                                nanite=name == 'SpillwayMill')
    assert mesh.get_path_name() == f'{dest}/SM_{name}.SM_{name}'
    if material:
        surface = ue.load_asset(material)
        assert surface, material
        mesh.set_material(0, surface)
    else:
        assert (mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')
                == ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    count = mesh.get_num_triangles(0)
    assert count > 100
    if name == 'RelayLever':
        bounds = mesh.get_bounds()
        assert 11 < bounds.box_extent.z < 13 and 3 < bounds.origin.x < 5
    assert ue.EditorAssetLibrary.save_loaded_asset(mesh, False)
    ue.log(f'MILL_ASSET {name} {count} {mesh.get_bounds()}')
ue.log('MILL_IMPORT_OK')
