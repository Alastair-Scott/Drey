"""Blender pass. Generate just the replacement mill, signals, deck collision and pivoted leaves."""
from pathlib import Path
import sys
import json
sys.path.insert(0, str(Path(__file__).parent))
import valley as v
from valley import box, pole, steel, silver, dark, amber, rust
from abutments import abutments, cabinets, hinges, paint

falls = '--falls' in sys.argv
remnants = falls or '--remnants' in sys.argv
v.OUT = v.OUT / ('Phase9' if falls else 'Phase8' if remnants else 'Spillway')
v.OUT.mkdir(exist_ok=True)


def leaf(name,d):
    # Geometry is authored relative to a hinge at roadway height. Both actors use zero yaw.
    box(d*9.5,0,-.145,18.98,8.98,.31,steel)
    for y in (-4.15,-2.35,0,2.35,4.15):
        box(d*9.5,y,-.72,18.97,.125,.89,dark)
        box(d*9.5,y,-1.16,18.97,.38,.095,steel)
    for i in range(10):
        x=d*(.26+i*2.05)
        box(x,0,-.7,.17,8.88,.76,steel)
        box(x,0,-1.09,.28,8.88,.09,silver)
        box(x,0,.014,.052,8.25,.012,dark)
        for y in [-3.97,3.97,-2.8,2.8]:
            box(x,y,.023,.12,.12,.024,silver)
    for side in (-1,1):
        y=4.29*side
        box(d*9.5,y,.15,18.97,.31,.31,dark)
        for z in (.71,1.34):
            box(d*9.5,y,z,18.96,.106,.1,paint)
        for i in range(11):
            x=d*(.16+1.86*i)
            box(x,y,.69,.115,.13,1.4,amber)
            box(x,y,.28,.26,.24,.49,steel)
            if i<10:
                pole((x,y,.36 if i%2 else 1.28),(x+d*1.86,y,1.28 if i%2 else .36),.041,steel,6)
                box(x+d*.88,side*3.58,.024,1.34,.145,.022,paint)
                box(x+d*.85,side*3.09,.022,.9,.064,.016,silver)
        for i in range(5):
            x=d*(.23+3.7*i)
            pole((x,side*4.42,-1.11),(x+3.61*d,side*4.42,-.22),.09,rust,8)
            pole((x,side*4.42,-.22),(x+3.61*d,side*4.42,-1.11),.09,amber,8)
        for i in range(3):
            box(d*(5.5+1.04*i),side*1.22,.03,.32,2.52,.022,paint,d*side*.35)
    for i in range(17):
        box(d*18.61,(i-8)*.47,.025,.59,.22,.026,paint,d*.48)
    v.export('SM_'+name,False)


# Replay the seeded glint generation to retain unrelated lights, without rewriting any base FBXs.
export=v.export
retired = dict(signs={},posts=[])
replacements = {'SM_HollowAndTrails':'SM_DropZone','SM_SpillwayMill':'SM_MillYard',
                'SM_Station09':'SM_ArchiveStation','SM_FreightPad':'SM_FreightDeck'}


def omit_board(x,y,z,yaw,text,*args):
    retired['signs'][text]=(x,y,z)


def selective(name,*args,**kwargs):
    if falls and name=='SM_SpillwayMill':
        export('SM_Headworks')
    elif not falls and remnants and name in replacements:
        export(replacements[name])
    elif name=='SM_SpillwayMill':
        export('SM_BasculeMill')
    else:
        v.verts.clear()
        v.faces.clear()
        v.colours.clear()


v.export=selective
v.terrain()
v.pine_tree()
v.scatter()
if remnants:
    v.board=omit_board
v.hollow(retired['posts'] if remnants else None)
v.streams()
v.mill(abutments,cabinets,open_gates=falls)
if falls:
    sys.exit(0)
v.lab()
v.pad()
v.export=export
for item in v.glints:
    box(*item)
if remnants:
    export('SM_FacilityLights',False,glow=True)
    assert len(retired['signs'])==7
    assert not any(w==.2 and d==.2 and h==.18 for x,y,z,w,d,h,c in v.glints)
    print('Retired',len(retired['posts']),'trail posts and',len(retired['signs']),'signboards')
    (v.OUT/'retired.json').write_text(json.dumps(retired,indent=2))
else:
    export('SM_BasculeSignals',False,glow=True)
    box(315,-28,5.49,38,9,1.04,steel)
    for y in [-32.29,-23.71]:
        box(315,y,6.68,38,.32,1.36,dark)
    export('SM_BridgeCollision')
    leaf('BridgeWest',1)
    leaf('BridgeEast',-1)
    (v.OUT/'assembly.json').write_text(json.dumps(dict(cabinets=cabinets,hinges=hinges,
        markers=v.scene['markers'],lights=v.scene['lights'][6:18]),indent=2))
