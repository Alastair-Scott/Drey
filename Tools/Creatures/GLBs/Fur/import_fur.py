"""Unreal 5.9 Python commandlet. Import new fur packages and bind to the six existing skeletons."""
import json
from pathlib import Path
import unreal as ue

root = Path(__file__).resolve().parents[4]
assert Path(ue.Paths.project_dir()).resolve() == root
src = root / 'Assets/Creatures/Rigged/Fur'
dest = '/Game/Brood/Fur'
tools = ue.AssetToolsHelpers.get_asset_tools()
assets = ue.EditorAssetLibrary
edit = ue.MaterialEditingLibrary
editor = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
manager = ue.InterchangeManager.get_interchange_manager_scripted()


def build_material():
    name = 'M_GuardHair'
    path = dest+'/'+name
    mat = (ue.load_asset(path) if assets.does_asset_exist(path)
           else tools.create_asset(name, dest, ue.Material, ue.MaterialFactoryNew()))
    mat.set_editor_property('used_with_skeletal_mesh', True)
    mat.set_editor_property('two_sided', True)
    edit.delete_all_material_expressions(mat)

    def node(kind, x, y, **props):
        n = edit.create_material_expression(mat, getattr(ue, 'MaterialExpression'+kind), x, y)
        for key, value in props.items():
            n.set_editor_property(key, value)
        return n

    def wire(a, b, pin, channel=''):
        assert edit.connect_material_expressions(a, channel, b, pin), (a, b, pin, channel)

    def output(source, prop):
        assert edit.connect_material_property(source, '', getattr(ue.MaterialProperty, 'MP_'+prop))

    colour = node('VertexColor', -1020, -480)
    output(colour, 'BASE_COLOR')
    output(node('Constant', -320, -200, r=.81), 'ROUGHNESS')
    output(node('Constant', -320, -80, r=.24), 'SPECULAR')
    # XYZ is lag in world cm. W retracts the hairs along their surface normals at the distance cut.
    bend = node('VectorParameter', -1020, 80, parameter_name='GuardHairMotion',
                default_value=ue.LinearColor(0, 0, 0, 0), use_custom_primitive_data=True, primitive_data_index=0)
    shrink = node('Multiply', -720, 290)
    wire(node('VertexNormalWS', -1020, 370), shrink, 'A')
    wire(bend, shrink, 'B', 'A')
    offset = node('Add', -510, 80)
    wire(bend, offset, 'A')
    wire(shrink, offset, 'B')
    tips = node('Multiply', -270, 80)
    wire(offset, tips, 'A')
    wire(colour, tips, 'B', 'A')
    output(tips, 'WORLD_POSITION_OFFSET')
    errors = edit.recompile_material(mat)
    assert not errors, list(errors)
    assert assets.save_loaded_asset(mat, False)
    return mat


def import_coat(file, material):
    form = file.stem.removeprefix('SK_Fur_')
    skeleton = ue.load_asset(f'/Game/Brood/{form}/SK_{form}/SkeletalMeshes/SK_{form}_Skeleton')
    assert skeleton
    path = f'{dest}/{file.stem}'
    if not assets.does_asset_exist(path):
        pipeline = ue.InterchangeGenericAssetsPipeline()
        settings = pipeline.get_editor_property('common_skeletal_meshes_and_animations_properties')
        settings.set_editor_property('skeleton', skeleton)
        pipeline.get_editor_property('mesh_pipeline').set_editor_property('create_physics_asset', False)
        params = ue.ImportAssetParameters()
        params.set_editor_property('is_automated', True)
        params.set_editor_property('override_pipelines', [ue.SystemLibrary.get_soft_object_path(pipeline)])
        assert manager.import_asset(dest, manager.create_source_data(str(file)), params), file
        ue.log('FUR import '+str(assets.list_assets(dest)))
    mesh = ue.load_asset(path)
    assert mesh and mesh.get_editor_property('skeleton') == skeleton, path
    assert not mesh.get_editor_property('physics_asset')
    slots = list(mesh.get_editor_property('materials'))
    assert len(slots) == 1
    slots[0].set_editor_property('material_interface', material)
    mesh.set_editor_property('materials', slots)
    assert assets.save_loaded_asset(mesh, False)
    lod, = editor.list_lo_ds(mesh)
    assert lod.num_sections == 1 and lod.num_triangles > 0
    ue.log(f'FUR {form} {lod.num_triangles} triangles {lod.num_vertices} vertices {path}')
    return dict(mesh=path, triangles=lod.num_triangles, vertices=lod.num_vertices)


mat = build_material()
results = {f.stem: import_coat(f, mat) for f in sorted(src.glob('SK_Fur_*.glb'))}
assert len(results) == 6
report = root / 'Saved/Brood/Fur/import.json'
report.parent.mkdir(exist_ok=True, parents=True)
report.write_text(json.dumps(results, indent=2))
ue.log('FUR DONE')
