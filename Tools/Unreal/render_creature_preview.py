"""Render short, actual Run action previews without modifying creature source files."""
from pathlib import Path
import bpy

root=Path(__file__).resolve().parents[2]
output=root/'Saved'/'CreaturePreviews'
output.mkdir(parents=True,exist_ok=True)
for name in ['Nibbler','Razorback','Spitter','Dreadnought']:
    bpy.ops.wm.open_mainfile(filepath=str(root/'Assets'/'Creatures'/name/(name+'.blend')))
    scene=bpy.context.scene
    rig=next(obj for obj in scene.objects if obj.type=='ARMATURE')
    rig.animation_data.action=bpy.data.actions['A_'+name+'_Run']
    scene.frame_start=1
    scene.frame_end=24
    scene.render.fps=24
    scene.render.resolution_x=480
    scene.render.resolution_y=480
    scene.render.resolution_percentage=100
    scene.render.engine='CYCLES'
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED'
    scene.render.threads=8
    scene.render.image_settings.media_type='VIDEO'
    scene.render.image_settings.file_format='FFMPEG'
    scene.render.ffmpeg.format='MPEG4'
    scene.render.ffmpeg.codec='H264'
    scene.render.ffmpeg.constant_rate_factor='MEDIUM'
    scene.render.filepath=str(output/(name+'-Run.mp4'))
    bpy.ops.render.render(animation=True)
    print('DREY_PREVIEW_RENDERED',name,flush=True)

