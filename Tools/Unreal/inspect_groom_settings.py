from pathlib import Path
import unreal,json
ROOT=Path(__file__).resolve().parents[2]
levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
report=[]
for label in ['MutationEnd','Mutant']:
    levels.load_level('/Game/NibblerV2/Beauty/MAP_'+label)
    target='Nibbler '+('Transform' if label=='MutationEnd' else 'Mutant')
    actor=next(a for a in actors.get_all_level_actors() if isinstance(a,unreal.NibblerReviewActor) and a.get_actor_label()==target)
    actor.apply_preview()
    for index,groom in enumerate(actor.get_components_by_class(unreal.GroomComponent)):
        asset=groom.get_editor_property('groom_asset')
        data={'form':label,'part':index,'asset':asset.get_name(),'component':[],'asset_settings':[]}
        for desc in groom.get_editor_property('groom_groups_desc'):
            data['component'].append({p:str(desc.get_editor_property(p)) for p in ['hair_width','hair_width_override','hair_root_scale','hair_root_scale_override','hair_tip_scale','hair_tip_scale_override']})
        for group in asset.get_editor_property('hair_groups_rendering'):
            geom=group.get_editor_property('geometry_settings')
            data['asset_settings'].append({p:str(geom.get_editor_property(p)) for p in ['hair_width','hair_width_override','hair_root_scale','hair_tip_scale']})
        report.append(data)
(ROOT/'Saved/NibblerGroomSettings.json').write_text(json.dumps(report,indent=2))
