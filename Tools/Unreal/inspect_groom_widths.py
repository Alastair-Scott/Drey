from pathlib import Path
import unreal
ROOT=Path(__file__).resolve().parents[2]
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/NibblerV2/NibblerReview')
actor=next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a,unreal.NibblerReviewActor))
report=actor.describe_fur_widths()
(ROOT/'Saved/NibblerFurWidths.txt').write_text(report)
unreal.log(report)
