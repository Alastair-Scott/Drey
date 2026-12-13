"""Bake the animation sets on Alastair's derivative rigs and append glTF tracks without touching mesh data."""
import bpy
from pathlib import Path
import json,sys
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from motion import motion,BASE,MUTANT,ramp
from motion_io import pack,rig_keys

root=Path('Assets/Creatures/Rigged').resolve()
out=root/'FirstTurn'
stage=Path('Saved/Brood/FirstTurn').resolve()
for p in (out,stage):
    p.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.fps=100
scene.frame_start=0
scene.frame_end=400
scene.unit_settings.system='METRIC'
stats={}

def smooth(a,b,f):
    aa,ao,aw=a
    ba,bo,bw=b
    return ({k:q.slerp(ba[k],f) for k,q in aa.items()},ao.lerp(bo,f),aw+(bw-aw)*f)

def bake(name,clips):
    with bpy.data.libraries.load(str(root/name/(name+'.blend')),link=False) as (src,dst):
        dst.objects=['Rig_'+name,'SK_'+name]
    rig,skin=dst.objects
    for obj in [rig,skin]:
        scene.collection.objects.link(obj)
        obj.hide_set(False)
        obj.animation_data_clear()
    keys={}
    for clip,length in clips.items():
        frames=[motion(rig,clip,i) for i in range(length+1)]
        if clip=='Attack':
            for i in range(13):
                turns,off,weight=smooth(frames[60+i],keys['Chase'][(i-12)%30],ramp(i,0,12))
                # Lift the body slightly as the final stance changes to the bounding gait.
                lift=Vector((0,0,.006*(1-((i-6)/6)**2)))
                off+=rig.data.bones['pelvis'].matrix_local.to_quaternion().inverted()@lift
                frames[60+i]=(turns,off,weight)
        for prev,now in zip(frames,frames[1:]):
            for k,q in now[0].items():
                q.make_compatible(prev[0][k])
        keys[clip]=frames
        action=bpy.data.actions.new(clip)
        rig_keys(rig,frames,action)
        info=dict(ticks=length,seconds=length/100)
        checks=[]
        for i in range(0,length+1,2):
            scene.frame_set(i)
            obj=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
            pts=np.empty((len(obj.data.vertices),3),np.float32)
            obj.data.vertices.foreach_get('co',pts.ravel())
            checks.append([i,*pts.min(axis=0).tolist(),*pts.max(axis=0).tolist()])
        info['min_z_mm']=round(1000*min(v[3] for v in checks),2)
        info['max_z_mm']=round(1000*max(v[6] for v in checks),2)
        info['max_forward_mm']=round(-1000*min(v[2] for v in checks),2)
        stats[clip]=info
        (stage/(clip+'.json')).write_text(json.dumps(checks))
        print(clip,info,flush=True)
    pack(name,keys,out)
    if 'Forage' in clips:
        timeline=keys['Forage'][:-1]+keys['StopWatch'][:-1]+keys['TurnBase']
    else:
        timeline=[keys['TurnMutant'][0]]*315+keys['TurnMutant'][:-1]+keys['Attack'][:-1]+keys['Chase']
    rig_keys(rig,timeline,bpy.data.actions.new('Study_'+name))

bake('nibbler_base',BASE)
bake('nibbler_mutated',MUTANT)
scene.frame_end=562
scene.frame_set(0)
for tick,label in [(0,'Forage'),(240,'StopWatch'),(315,'TurnCracks'),(358,'TurnRattle'),(425,'Rise'),(460,'Pounce_01'),(494,'Reach'),(532,'Chase')]:
    scene.timeline_markers.new(label,frame=tick)
(stage/'bounds.json').write_text(json.dumps(stats,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(stage/'animation.blend'))
