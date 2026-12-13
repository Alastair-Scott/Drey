import unreal,json
from pathlib import Path
p=Path(r'C:/Projects/Random/xy-game/Saved/NibblerRuntimeProbe.txt');out=[]
for state in ['Base','Mutant','Transform']:
 m=unreal.load_asset('/Game/NibblerV2/Meshes/SK_Nibbler_'+state)
 out.append(state+' '+str([x for x in dir(m) if any(s in x for s in ['morph','lod','material','socket'])]))
 try:out.append('Morphs '+str(m.get_editor_property('morph_targets')))
 except Exception as e:out.append(str(e))
for n in ['AnimationLibrary','AnimationBlueprintLibrary','AnimationCurveType','AnimSequence','GroomCacheInfo','HairGroupsMaterial','AutomationLibrary','PostProcessSettings']:
 try:out.append(n+' '+str(getattr(unreal,n).__doc__)+' '+str([x for x in dir(getattr(unreal,n)) if 'curve' in x or 'sample' in x or 'screenshot' in x]))
 except Exception as e:out.append(str(e))
p.write_text('\n'.join(out))
