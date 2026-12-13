"""Read-only audit of installed prop copies in the disposable Audit project."""
from pathlib import Path
import unreal as u, json
root=Path(__file__).resolve().parents[3]
out=root/'Saved/PackImport/Remnants'
assert Path(u.Paths.project_dir()).resolve()==out/'Audit'
report={}
lib=u.MaterialEditingLibrary
for file in (out/'Audit/Content').rglob('SM_*.uasset'):
    name=file.stem
    if not name.lower().startswith(('sm_fence','sm_ind_ware_light_bulkhead','sm_lamp','sm_light_fixture','sm_cables_01_cables_hanging_0')):
        continue
    path='/Game/'+file.relative_to(out/'Audit/Content').with_suffix('').as_posix()
    mesh=u.load_asset(path)
    if not mesh:
        continue
    b=mesh.get_bounds()
    def v(p): return [round(q,3) for q in (p.x,p.y,p.z)]
    data=report[name]=dict(path=path,minimum=v(b.origin-b.box_extent),maximum=v(b.origin+b.box_extent),materials=[])
    for slot in mesh.get_editor_property('static_materials'):
        m=slot.material_interface
        rec={'slot':str(slot.material_slot_name),'material':m.get_path_name() if m else None}
        data['materials'].append(rec)
        if isinstance(m,u.MaterialInstanceConstant):
            try:
                rec['scalar']={str(key):lib.get_material_instance_scalar_parameter_value(m,key) for key in lib.get_scalar_parameter_names(m)}
                rec['vector']=[str(k) for k in lib.get_vector_parameter_names(m)]
            except Exception as e:
                u.log(str(e))
    (out/'audit.json').write_text(json.dumps(report,indent=2))
    if 'Bulkhead' in name or 'fence' in name.lower() or name in ('SM_Lamp02','SM_Lamp01'):
        task=u.AssetExportTask()
        task.object=mesh
        task.automated=True
        task.prompt=False
        task.replace_identical=True
        task.filename=str(out/(name+'.obj'))
        task.exporter=u.StaticMeshExporterOBJ()
        u.log('REMNANT exported '+name+' '+str(u.Exporter.run_asset_export_task(task)))
u.log('REMNANT DONE Audit')
