"""Validate the imported meshes, animation timing, morph metadata and groom bindings."""
from pathlib import Path
import json,math,unreal
ROOT=Path(__file__).resolve().parents[2];PACK=ROOT/'Assets/Creatures/NibblerV2'
manifest=json.loads((PACK/'export_manifest.json').read_text());imports=json.loads((ROOT/'Saved/NibblerImportReport.json').read_text())
report={'engine_version':unreal.SystemLibrary.get_engine_version(),'meshes':{},'animations':{},'grooms':{},'visual_quality_status':'work in progress; not yet a close match to the six reference images'}
for state in ['Base','Mutant','Transform']:
    mesh=unreal.load_asset(imports['meshes'][state]['path']);skeleton=mesh.get_editor_property('skeleton');assert skeleton is not None
    morphs=[str(x) for x in mesh.get_all_morph_target_names()]
    if state=='Transform':assert {'Mutation','Convulsion'}.issubset(morphs),morphs
    report['meshes'][state]={'skeleton':skeleton.get_path_name(),'morph_targets':morphs,'bounds':str(mesh.get_imported_bounds())}
    report['animations'][state]=[]
    for i,path in enumerate(imports['animations'][state]):
        clip=unreal.load_asset(path);length=unreal.AnimationLibrary.get_sequence_length(clip)
        expected=3 if state=='Transform' else (manifest['clips'][state.lower()][i]['end_frame']-1)/24
        assert math.isclose(length,expected,abs_tol=1/24+1e-5),(path,length,expected)
        report['animations'][state].append({'path':path,'seconds':length,'keys':unreal.AnimationLibrary.get_num_keys(clip)})
    if state=='Transform':
        clip=unreal.load_asset(imports['animations'][state][0]);curves=[str(x) for x in unreal.AnimationLibrary.get_animation_curve_names(clip,unreal.RawCurveTrackTypes.RCT_FLOAT)]
        for name in ['Mutation','Convulsion']:
            assert name in curves
            assert unreal.AnimationLibrary.get_curve_meta_data_morph_target(skeleton,name)
        assert unreal.AnimationLibrary.get_curve_meta_data_material(skeleton,'Mutation')
        report['mutation_curves']=curves
    report['grooms'][state]=[]
    for exported,item in zip(manifest['grooms'][state],imports['grooms'][state]):
        groom=unreal.load_asset(item['asset']);info=groom.get_editor_property('hair_groups_info')
        counts=[g.get_editor_property('num_curves') for g in info]
        assert sum(counts)==exported['strands'],(state,item['part'],counts,exported['strands'])
        points=[g.get_editor_property('num_curve_vertices') for g in info]
        expected_points=exported.get('points_per_strand',5)
        # UE 5.9 adds a terminal control point when triangle-strip hair is enabled.
        assert all(p in {c*expected_points,c*(expected_points+1)} for p,c in zip(points,counts)),(state,item['part'],'strand control point mismatch',points,counts)
        data={'part':item['part'],'strands':sum(counts),'groups':counts,'source_points_per_strand':expected_points,'engine_points_per_strand':[p//c for p,c in zip(points,counts)],'strand_points':sum(points)}
        if item['binding']:
            binding=unreal.load_asset(item['binding']);binding_info=binding.get_editor_property('group_infos')
            roots=[g.get_editor_property('ren_root_count') for g in binding_info]
            assert roots==counts,(state,item['part'],roots,counts)
            data['bound_roots']=roots
        if item['cache']:
            cache=unreal.load_asset(item['cache']);cache_info=cache.get_editor_property('groom_cache_info');animation=cache_info.get_editor_property('animation_info')
            frames=animation.get_editor_property('num_frames');duration=animation.get_editor_property('duration')
            assert frames>=72 and abs(duration-3)<1/24+.001,(frames,duration)
            data['cache_frames']=frames;data['cache_seconds']=duration
        report['grooms'][state].append(data)
report['passed']=True
(PACK/'validation.json').write_text(json.dumps(report,indent=2));unreal.log('NIBBLER_ENGINE_VALIDATION_PASSED')
