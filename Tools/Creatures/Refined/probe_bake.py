import bpy,sys,numpy as np,json
from pathlib import Path
p=Path(r'C:/Projects/Random/xy-game');bpy.ops.wm.open_mainfile(filepath=str(p/'Assets/Creatures/NibblerV2/NibblerV2.blend'))
o=bpy.data.objects['SOURCE_ContinuousAnatomy'];uv=np.array([x.uv[:] for x in o.data.uv_layers.active.data]);print('CORE',o.hide_viewport,o.hide_render,[m.name for m in o.data.materials],len(o.data.polygons),uv.min(0),uv.max(0),np.mean(np.abs(uv)))
for name in ['T_Nibbler_BaseBody_BaseColor','T_Nibbler_BaseBody_Roughness','T_Nibbler_BaseBody_Normal']:
 im=bpy.data.images[name];a=np.array(im.pixels[:]).reshape(-1,4);print(name,a.min(0),a.max(0),a.mean(0))
for n in bpy.data.materials['SOURCE_BaseHide'].node_tree.nodes:
 if n.type=='TEX_IMAGE':print('TEXTURE',n.image.name,n.image.filepath,n.image.source)
print('MODE',o.mode,'UV LAYERS',[(x.name,x.active_render) for x in o.data.uv_layers]);print('MODIFIERS',[(m.name,m.show_render,m.show_viewport) for m in o.modifiers])
