from pathlib import Path
import bpy,sys
root=Path('Assets/Creatures/Rigged/FirstTurn').resolve()
bpy.ops.wm.open_mainfile(filepath=str(root/'FirstTurn.blend'))
stage=Path('Saved/Brood/FirstTurn/film').resolve()
stage.mkdir(parents=True,exist_ok=True)
sc=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
for frame in map(int,args) if args else range(0,561,4):
    file=stage/f'{frame//4:03}.png'
    sc.frame_set(frame)
    sc.render.filepath=str(file)
    bpy.ops.render.render(write_still=True)
