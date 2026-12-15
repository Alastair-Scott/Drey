"""Import only the visual layers. No actor, collision, level or navigation saves."""
from pathlib import Path
import runpy
import unreal as ue

level = runpy.run_path(str(Path(__file__).with_name('level.py')))
source = level['OUT'] / 'Frontier'
dest = '/Game/Frontier/Blackpine'
materials = '/Game/Blackpine/Materials/'
steel = runpy.run_path(str(Path(__file__).with_name('night.py')))['wet']
airlock = steel(ue.load_asset, 'M_Airlock', 'Ind_Sheet_Metal_Corroded_27',
                225, 4.4, .34, .32, .63, folder=dest, mesh_uv=True)
for layer, surface in {
    'Airlock': 'local',
    'Gangway': 'local',
    'PodHollow': 'Night/M_RainSteel',
    'SpillwayMill': 'Night/M_RainSteel',
    'StationTrim': 'Night/M_RainSteel',
    'Station09': 'Night/M_RainDeck',
    'FreightPad': 'Night/M_RainDeck',
    'FacilitySignals': 'M_Signal',
}.items():
    name = 'SM_' + layer
    material = airlock if surface == 'local' else ue.load_asset(materials + surface)
    assert material, surface
    mesh = level['import_mesh'](name, source, dest, visual=True, nanite=surface == 'Night/M_RainSteel')
    assert mesh.get_path_name() == f'{dest}/{name}.{name}', mesh.get_path_name()
    assert mesh.get_num_triangles(0) > 0, name
    mesh.set_material(0, material)
    assert ue.EditorAssetLibrary.save_loaded_asset(mesh, only_if_is_dirty=False)
    ue.log(f'Frontier Blackpine {name} {mesh.get_num_triangles(0)} triangles {mesh.get_bounds()}')
ue.log('BLACKPINE_FRONTIER_OK')
