"""Encode the actual UE PNG sequence with Blender's installed FFmpeg encoder."""
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3]
folder=ROOT/'Assets/Creatures/NibblerV2/Previews/EngineMovie'
frames=sorted(folder.glob('UE-Mutation.*.png'))
assert len(frames)==121,len(frames)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;editor=scene.sequence_editor_create()
strip=editor.strips.new_image('Unreal mutation',str(frames[0]),channel=1,frame_start=1)
for path in frames[1:]:strip.elements.append(path.name)
scene.render.resolution_x=1280;scene.render.resolution_y=1040;scene.render.resolution_percentage=100
scene.render.fps=24;scene.frame_start=1;scene.frame_end=len(frames)
scene.render.use_sequencer=True;scene.render.use_compositing=False
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.render.image_settings.media_type='VIDEO';scene.render.image_settings.file_format='FFMPEG'
scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.constant_rate_factor='HIGH'
scene.render.filepath=str(folder.parent/'UE-Nibbler-Mutation.mp4')
bpy.ops.render.render(animation=True)
print('UE_MOVIE_ENCODED',scene.render.filepath,flush=True)
