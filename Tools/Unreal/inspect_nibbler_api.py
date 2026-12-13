from pathlib import Path
import unreal,json
out={}
for name in ['GroomImportOptions','GroomConversionSettings','GroomCacheImportOptions','GroomCacheImportSettings','GroomComponent','GroomLibrary','GroomAsset','GroomAssetImportData','GroomInterpolationSettings','GroomGroupDesc','HairGroupDesc','GroomAssetRendering','GroomAssetInterpolation','GroomHairGroupsRendering','HairGroupsRendering','MaterialEditingLibrary','GroomCacheImportType','MaterialShadingModel','AssetImportTask','MoviePipelinePIEExecutor','MoviePipelineQueueSubsystem']:
 try:
  c=getattr(unreal,name);out[name]=str(c.__doc__)+'\nMETHODS '+str([m for m in dir(c) if not m.startswith('_')])
 except Exception as e:out[name]=str(e)
Path(r'C:/Projects/Random/xy-game/Saved/NibblerUnrealAPI.txt').write_text('\n\n'.join(k+'\n'+v for k,v in out.items()))
