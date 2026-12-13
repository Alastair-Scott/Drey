"""Isolate native groom colour shading from source strand colour attributes."""
from pathlib import Path
import sys,json,unreal,traceback
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import render_nibbler_beauty as beauty
import import_nibbler as imp
OUT=beauty.ROOT/'Assets/Creatures/NibblerV2/Previews/FurColourTest';OUT.mkdir(exist_ok=True)
m=imp.material('M_Nibbler_Strands_Diagnostic');m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_HAIR);m.set_editor_property('two_sided',True)
imp.MAT.set_material_usage(m,unreal.MaterialUsage.MATUSAGE_HAIR_STRANDS)
color=imp.node(m,unreal.MaterialExpressionConstant3Vector,constant=unreal.LinearColor(.10,.026,.008,1))
imp.MAT.connect_material_property(color,'',unreal.MaterialProperty.MP_BASE_COLOR)
imp.MAT.connect_material_property(imp.scalar(m,.66),'',unreal.MaterialProperty.MP_ROUGHNESS)
imp.MAT.connect_material_property(imp.scalar(m,.12),'',unreal.MaterialProperty.MP_SPECULAR)
imp.compile_material(m);imp.save(m)
try:
    for label,time,form in [('MutationColourTest',3,unreal.NibblerForm.MUTATING),('MutantColourTest',0,unreal.NibblerForm.MUTATED)]:
        beauty.build_shot(label,time,form)
        actor=next(a for a in beauty.actors.get_all_level_actors() if isinstance(a,unreal.NibblerReviewActor))
        for groom in actor.get_components_by_class(unreal.GroomComponent):
            for i in range(groom.get_num_materials()):groom.set_material(i,m)
        beauty.levels.save_current_level()
        job=beauty.queue.get_jobs()[-1];output=job.get_configuration().find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
        output.output_directory=unreal.DirectoryPath(str(OUT))
    def finished(executor,success):
        (beauty.ROOT/'Saved/NibblerFurColourTest.json').write_text(json.dumps({'pipeline_success':success,'purpose':'identical uniform hair colour in cache and bound forms'},indent=2))
        unreal.SystemLibrary.quit_editor()
    executor=unreal.MoviePipelinePIEExecutor(beauty.queue_subsystem);executor.on_executor_finished_delegate.add_callable_unique(finished)
    beauty.queue_subsystem.render_queue_with_executor_instance(executor)
except Exception:
    (beauty.ROOT/'Saved/NibblerFurColourTestError.txt').write_text(traceback.format_exc());unreal.SystemLibrary.quit_editor()
