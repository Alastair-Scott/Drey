"""Evaluate Blender at the same clip times as the Phase 1 component. Run offline."""
import bpy,shutil,sys
from pathlib import Path

out=Path('Assets/Creatures/Rigged/FirstTurn').resolve()
stage=Path('Saved/Brood/FirstTurn').resolve()
folder=stage/'phase1'
folder.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(out/'FirstTurn.blend'))
scene=bpy.context.scene
reuse='--reuse-unchanged' in sys.argv
for frame in range(206):
    dst=folder/f'{frame:03}.png'
    if frame<60 or frame>=180:
        original=frame if frame<60 else frame-65
        source=stage/'film'/f'{original:03}.png'
        if reuse and source.exists():
            shutil.copyfile(source,dst)
            continue
        tick=original*4
    elif frame<95:
        tick=240+(frame-60)*75/35
    else:
        tick=315+(frame-95)*145/85
    scene.frame_set(int(tick),subframe=tick-int(tick))
    scene.render.filepath=str(dst)
    bpy.ops.render.render(write_still=True)
