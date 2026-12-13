"""Load the saved Blender imports in a fresh UE process and verify their references."""
import json
from pathlib import Path
import unreal as ue
import os

stage = Path(__file__).resolve().parents[2]/'Saved/PackImport'
pack_type = os.environ.get('DREY_IMPORT','PolyHaven')
prefix = {'Sawmill':'QX_', 'FactoryProps':'FY_', 'PolyHaven':'PH_'}[pack_type]
fab = pack_type != 'PolyHaven'
props = pack_type == 'FactoryProps'
if fab:
    stage = stage/pack_type
meshes = json.loads((stage/'meshes.json').read_text())
records = {}
for path in json.loads((stage/'packages.json').read_text()):
    asset = ue.load_asset(path)
    assert asset, path
    name = asset.get_name()
    record = dict(kind=asset.get_class().get_name())
    if isinstance(asset,ue.StaticMesh):
        info = meshes[name]
        size = asset.get_bounds().box_extent * 2
        dims = [size.x, size.y, size.z]
        assert all(abs(actual-100*expected)<1 for actual,expected in zip(sorted(dims),sorted(info['dimensions']))), (name,dims,info)
        slots = [s.get_editor_property('material_interface').get_name() for s in asset.get_editor_property('static_materials')]
        assert set(slots)=={'M_'+prefix+key for key in info['slots']}, (name,slots)
        record.update(size_cm=dims,materials=slots,triangles=asset.get_num_triangles(0))
    elif isinstance(asset,ue.Material):
        textures = [tex.get_name() for tex in ue.MaterialEditingLibrary.get_material_used_textures(asset)]
        assert len(textures)>=(4 if 'twig' in name else 3), (name,textures)
        if 'twig' in name:
            assert asset.get_editor_property('two_sided') and asset.get_editor_property('blend_mode')==ue.BlendMode.BLEND_MASKED
        if name.endswith('_Blend'):
            assert asset.get_editor_property('two_sided') and asset.get_editor_property('blend_mode')==ue.BlendMode.BLEND_TRANSLUCENT
        if 'CeilHighBay' in name:
            assert any(t.endswith('_emission') for t in textures)
        record.update(textures=textures)
    elif isinstance(asset,ue.Texture2D):
        if name.endswith('_nor_gl'):
            assert asset.get_editor_property('flip_green_channel')
        assert asset.get_editor_property('srgb')==name.endswith(('_diff','_emission')), name
    records[path]=record
assert sum(r['kind']=='StaticMesh' for r in records.values())=={'PolyHaven':18,'Sawmill':6,'FactoryProps':15}[pack_type]
(stage/'verified.json').write_text(json.dumps(records,indent=2))
