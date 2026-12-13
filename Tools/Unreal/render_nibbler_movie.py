"""Deterministic UE mutation playback, rendered from the actual mesh and strand caches."""
from pathlib import Path
import sys,json,traceback
import unreal
sys.path.insert(0,str(Path(__file__).resolve().parent))
import render_nibbler_beauty as beauty
ROOT=beauty.ROOT
OUT=ROOT/'Assets/Creatures/NibblerV2/Previews/EngineMovie';OUT.mkdir(exist_ok=True)
error=ROOT/'Saved/NibblerMovieError.txt'
if error.exists():error.unlink()


def finished(executor,success):
    frames=list(OUT.glob('UE-Mutation.*.png'))
    (ROOT/'Saved/NibblerMovieReport.json').write_text(json.dumps({'pipeline_success':success,'frames':len(frames),'fps':24,'expected_frames':121,'visual_review':'pending'},indent=2))
    unreal.SystemLibrary.quit_editor()

try:
    beauty.build_shot('MutationMovie',0,unreal.NibblerForm.MUTATING)
    job=beauty.queue.get_jobs()[0]
    world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    actor=next(a for a in beauty.actors.get_all_level_actors() if isinstance(a,unreal.NibblerReviewActor) and a.get_actor_label()=='Nibbler Transform')
    actor.preview_form=unreal.NibblerForm.MUTATING;actor.freeze_preview=True;actor.loop_mutation_preview=False;actor.preview_time=0;actor.apply_preview()
    beauty.levels.save_current_level()
    sequence=unreal.load_asset(beauty.ASSET+'/LS_MutationMovie')
    sequence.set_playback_start(0);sequence.set_playback_end(121)
    for track in sequence.get_tracks():
        for section in track.get_sections():section.set_range(-1,121)
    binding=sequence.add_possessable(actor)
    track=binding.add_track(unreal.MovieSceneFloatTrack);track.set_property_name_and_path('PreviewTime','PreviewTime')
    section=track.add_section();section.set_range(-1,121)
    channel=section.get_all_channels()[0]
    for frame,time in [(0,0),(24,0),(96,3),(120,3)]:
        channel.add_key(unreal.FrameNumber(frame),time,interpolation=unreal.MovieSceneKeyInterpolation.LINEAR)
    beauty.LIB.save_loaded_asset(sequence,False)
    config=job.get_configuration();output=config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    beauty.prop(output,output_directory=unreal.DirectoryPath(str(OUT)),file_name_format='UE-Mutation.{frame_number}',output_resolution=unreal.IntPoint(1280,1040))
    aa=config.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    beauty.prop(aa,spatial_sample_count=16,temporal_sample_count=1,engine_warm_up_count=8,render_warm_up_count=8)
    executor=unreal.MoviePipelinePIEExecutor(beauty.queue_subsystem)
    executor.on_executor_finished_delegate.add_callable_unique(finished)
    beauty.queue_subsystem.render_queue_with_executor_instance(executor)
except Exception:
    error.write_text(traceback.format_exc());unreal.SystemLibrary.quit_editor()
