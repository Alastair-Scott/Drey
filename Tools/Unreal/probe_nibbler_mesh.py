import unreal,json
from pathlib import Path
p=Path(r'C:/Projects/Random/xy-game/Saved/NibblerMeshProbe.txt');out=[]
m=unreal.load_asset('/Game/NibblerV2/Meshes/SK_Nibbler_Base');out.append('Mesh '+str(m));out.append('Skeleton '+str(m.get_editor_property('skeleton')))
out.append(str(unreal.FbxImportUI.__doc__))
for n in ['FbxAnimSequenceImportData','HairGroupsRendering','HairGeometrySettings','GroomAsset','NibblerFormAssets','GroomCache']:
 out.append(n+' '+str(getattr(unreal,n).__doc__))
p.write_text('\n'.join(out))
