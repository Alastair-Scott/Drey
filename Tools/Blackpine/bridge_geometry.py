"""Blender pass. Generate just the replacement mill, signals, deck collision and pivoted leaves."""
from pathlib import Path
import sys
import json
sys.path.insert(0, str(Path(__file__).parent))
import valley as v
from valley import box, pole, steel, silver, dark, amber, rust, red, warm

falls = '--falls' in sys.argv
remnants = falls or '--remnants' in sys.argv
v.OUT = v.OUT / ('Phase9' if falls else 'Phase8' if remnants else 'Spillway')
v.OUT.mkdir(exist_ok=True)
cabinets = [(249,-51),(291,-24)]
hinges = {'BridgeWest':(296,-28,6),'BridgeEast':(334,-28,6)}
paint = (.98,.57,.07)


def abutments():
    for x,side in [(296,1),(334,-1)]:
        # Four metre fixed aprons overlap the two banks. Bearings sit outside the rotating rails.
        box(x-2*side,-28,5.49,4,9,1.04,steel)
        box(x-1.1*side,-28,.3,2.65,9.8,9.4,v.rock)
        for sy in [-1,1]:
            y = -28+4.35*sy
            box(x-2*side,y,6.28,4,.37,.55,dark)
            for z in (6.78,7.32):
                box(x-2*side,y,z,4,.1,.105,amber)
            for i in (1,3.9):
                box(x-i*side,y,6.7,.12,.12,1.4,amber)
            v.mast(x-2.85*side,-28+sy*4,6,4.7)
            y=-28+5.08*sy
            box(x,y,4.92,2,1.23,2.2,steel)
            box(x,y,6,1.62,1.16,1.05,rust)
            for r,d,col in [(.78,.62,dark),(.63,.7,amber),(.41,.78,steel),(.25,.81,silver)]:
                pole((x,y,6),(x,y+sy*d,6),r,col,24)
            box(x-.68*side,y,8.35,.55,.55,4.8,dark)
            for z in [7.2,9.85,10.3]:
                box(x-.68*side,y,z,.62,.62,.21,paint)
            box(x-.68*side,y,10.88,.72,.72,.35,steel)
            v.glints.append((x-.68*side,y,11.29,.46,.46,.56,red))
            v.light(x+.53*side,y-.86*sy,10.96,red,2300,11)
    for x in (305,325):
        box(x,-42,8.05,1.36,1,.5,dark)
        v.glints.append((x,-41.46,8.05,1.16,.11,.28,warm))
        v.light(x,-40.65,8.2,warm,2300,11)
    # The relay ID can also be read from the far side of the cabinet.
    for x,y in cabinets:
        box(x,y,9.36,.18,.13,1.25,steel)
        box(x,y,10,.21,1.74,1.7,dark)
        for z in (9.14,10.86):
            box(x,y,z,.32,1.82,.1,amber)
        v.glints.append((x,y,11,.29,1.63,.12,warm))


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
