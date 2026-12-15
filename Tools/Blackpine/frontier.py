"""Render surfaces for the existing collision and nav. Run in Blender with factory settings."""
from math import cos, sin, pi, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import valley as v
from valley import box, pole, drum, tint, dark, steel, silver, rust, amber, warm, cold
from abutments import abutments, cabinets

v.OUT = v.OUT / 'Frontier'
v.OUT.mkdir(parents=True, exist_ok=True)
v.board = lambda *args: None  # No freestanding boards on the Phase 9 routes.
enamel = (.51, .56, .52)
rubber = (.014, .019, .022)


def signal(x, y, z, width, depth, height, colour, angle=0):
    v.glints.append((x, y, z, width, depth, height, colour, angle))


def hollow():
    # Sacrificial base plates stay under the capsule after touchdown.
    colours = [rust, (.22,.29,.115), amber, enamel]
    for y, paint in zip((-7.5,-2.5,2.5,7.5), colours):
        drum(-6,y,-.14,2.04,.36,rubber,16,1.96)
        drum(-6,y,.22,1.95,.14,paint,16)
        drum(-6,y,.36,1.89,.08,steel,16)
        for i in range(16):
            a = i*tau/16
            drum(-6+1.78*cos(a),y+1.78*sin(a),.44,.061,.036,silver,6)
        for side in (-1,1):
            box(-4.56,y+side*.91,.34,.53,.36,.28,dark)
            signal(-4.28,y+side*.91,.39,.05,.22,.043,warm)
    for x,y in [(163,-135),(166,-135),(164,-133.4)]:
        box(x,y,20.09,2.03,1.37,.18,dark)
        for s in (-1,1):
            box(x+s*.76,y,20.12,.18,1.42,.21,steel)
    v.export('SM_PodHollow',bevel=.012)


def spillway():
    for x,y in cabinets:
        # Lettering in the level faces west. Recess the new relay behind that plane.
        box(x,y,6.12,1.28,1.59,.24,dark)
        box(x,y,8.73,1.45,1.8,.17,rust)
        box(x,y,8.84,1.51,1.85,.07,steel)
        for sy in (-1,1):
            drum(x+.51,y+sy*.68,6.22,.061,2.49,silver)
            for z in (6.4,7,8.48):
                drum(x+.51,y+sy*.68,z,.087,.09,dark)
        box(x-.63,y,7.39,.12,.81,.71,rubber)
        box(x-.65,y,7.84,.19,.91,.14,dark)

    # Service gantries flank the turbine. The girders land on the original concrete sill.
    for x in (281,309):
        box(x,-54.35,11.5,14,2.42,.22,steel)
        for i in range(8):
            u = x-6.65+1.9*i
            pole((u,-55.52,9.76),(u,-53.28,11.4),.105,dark)
            drum(u,-53.25,11.6,.046,1.14,rust,8)
            box(u,-55.43,8.72,.32,.27,5.36,steel)
        for h in (12.12,12.73):
            pole((x-6.65,-53.25,h),(x+6.65,-53.25,h),.052,amber,8)
        for i in range(5):
            u = x-5.4+2.7*i
            box(u,-55.36,8.62,2.22,.29,3.7,dark)
            for j in range(13):
                box(u,-55.16,7.07+.26*j,2.03,.21,.115,steel)
        for j in range(3):
            u = x-5.6+j*5.6
            box(u,-53.22,11.32,1.28,.29,.29,dark)
            signal(u,-53.05,11.28,.91,.08,.12,warm)
    for i in range(40):
        a = i*tau/40
        x,z = 295+5.31*cos(a),13.5+5.31*sin(a)
        pole((x,-53.05,z),(x,-52.85,z),.145,dark,6)
        pole((x,-52.85,z),(x,-52.81,z),.091,silver,6)
    # Tower truss and reinforced feet.
    for y in (-65,-50):
        box(263,y,6.26,1.65,1.57,.52,steel)
        for side in (-1,1):
            pole((263+side*.7,y,6.5),(263+side*.7,y,19.58),.105,steel)
        for i in range(9):
            dx = -.7 if i%2 else .7
            pole((263+dx,y,6.5+1.45*i),(263-dx,y,7.95+1.45*i),.063,rust)
    for x in (296,334):
        for sy in (-1,1):
            y = -28+sy*5.08
            box(x,y,7.145,2.04,1.28,.19,steel)
            for j in range(6):
                box(x-.8+j*.32,y+sy*.65,7.145,.14,.03,.145,amber)
    v.mill(abutments,cabinets,open_gates=True,frontier=True)


def station():
    # The west canopy has a heavy rubber seal, sliding door tracks and recessed work strips.
    box(517.98,-162,42.46,3.14,7.53,.24,steel)
    for side in (-1,1):
        y = -162+side*3.46
        pole((519,y,40.33),(516.77,y,42.34),.128,steel)
        box(518.05,y,42.25,3.21,.19,.21,rust)
        box(518.96,-162+side*2.03,38.36,1.87,.115,4.61,rubber)
        for x in (517.02,518.08):
            box(x,-162+side*1.59,42.29,.38,2.66,.16,dark)
            signal(x,-162+side*1.59,42.19,.21,1.87,.051,warm)
        # Keep the STATION 09 lettering and wall number clear.
        for distance in (3.92,8.05,10.84):
            y = -162+side*distance
            box(519.01,y,39.38,.33,.38,6.44,steel)
            box(518.87,y,37.18,.26,.52,2.22,rust)
            for z in (36.37,37.99,39.02,40.66,42.29):
                pole((518.68,y,z),(519.15,y,z),.065,silver,6)
        # The two rows of specimen tanks have separate coolant feeds and isolation valves.
        y = -162+side*7
        pole((521,y,41.32),(553,y,41.32),.13,steel,16)
        for x in (527,533,539,545):
            drum(x,y,40.48,.21,.85,dark)
            drum(x,y,40.43,1.42,.18,steel,32)
            drum(x,y,40.38,1.38,.07,rust,32)
            for i in range(12):
                a = i*tau/12
                u,w = x+1.39*cos(a),y+1.39*sin(a)
                if i%3 == 0:
                    drum(u,w,36.51,.057,3.89,steel)
                drum(u,w,36.54,.066,.052,silver,6)
            signal(x,y-side*1.4,40.47,.67,.05,.049,tint(cold,.55))
        for x in (529,545):
            w = y-side*3
            box(x,w,36.18,3.41,1.32,.22,dark)
            box(x,w,36.29,3.45,1.35,.048,steel)
            for j in (-1,1):
                box(x+j*1.56,w,36.21,.18,1.39,.25,rust)
    for i in range(12):
        x = 520.5+3*i
        # Standing seams, shrink joints and removable floor inspection panels.
        box(x,-162,42.61,.18,20,.23,steel)
        for side in (-1,1):
            y = -162+side*1.38
            box(x,y,36.076,2.94,.48,.01,dark)
            box(x,y,36.082,2.87,.414,.012,steel)
            for j in range(8):
                box(x-1.19+j*.34,y,36.093,.068,.275,.011,rubber)
            box(x,y+side*.34,36.081,2.72,.067,.012,enamel)
            if i%2 == 0:
                box(x,-162+side*9.89,43.1,.38,.42,1.36,steel)
    # Vertical ribs across the blind side wall, interrupted for the exit.
    for x in range(520,548,3):
        box(x,-150.51,39.31,.42,.47,6.75,steel)
        box(x,-150.26,37.35,.46,.15,1.79,rust)
    for h in (43.58,44.13):
        for y in (-171.89,-152.11):
            pole((520,y,h),(553,y,h),.06,rust)
    for y in (-171.89,-152.11):
        for x in range(520,554,3):
            drum(x,y,43.32,.05,.86,steel)
    for i in range(24):
        a = i*tau/24
        x,y = 539+1.32*cos(a),-164+1.32*sin(a)
        drum(x,y,37.28,.041,.041,dark,6)
        if i%3==0:
            signal(x,y,37.21,.08,.26,.064,cold,a)
    v.export('SM_StationTrim',bevel=.011)
    v.lab(frontier=True)


def freight():
    for i in range(80):
        a = i*tau/80
        dx,dy = cos(a),sin(a)
        box(620+20*dx,65+20*dy,7.093,8.52,.036,.006,dark,a)
        if i%2 == 0:
            # Inlaid tie-down sockets and recessed guidance lamps.
            x,y = 620+14.28*dx,65+14.28*dy
            drum(x,y,7.091,.36,.018,dark)
            drum(x,y,7.109,.25,.012,steel)
            box(x,y,7.13,.38,.09,.025,dark,a)
        if i%5 == 0:
            x,y = 620+8.63*dx,65+8.63*dy
            box(x,y,7.104,.27,1.17,.028,dark,a)
            signal(x,y,7.128,.12,.81,.024,warm,a)
            for side in (-1,1):
                box(x-side*.94*dy,y+side*.94*dx,7.097,.32,.39,.013,amber,a)
    for i in range(4):
        a = i*pi/2+pi/4
        x,y = 620+26*cos(a),65+26*sin(a)
        drum(x,y,7.46,.37,2.41,dark)
        for side in (-1,1):
            pole((x,y,15.6),(x+side*1.41*cos(a),y+side*1.41*sin(a),18.1),.08,steel)
        for j in range(4):
            d = -.99+j*.66
            u,w = x+cos(a)*d+sin(a)*.51,y+sin(a)*d-cos(a)*.51
            box(u,w,18.41,.65,.18,.77,dark,a)
            signal(u+.1*sin(a),w-.1*cos(a),18.41,.48,.06,.51,tint(cold,.55),a)
    # The beacon is the objective at 632,65. Keep the west-facing socket unobstructed.
    for i in range(8):
        a = i*tau/8
        x,y = 632+1.44*cos(a),65+1.44*sin(a)
        drum(x,y,7.65,.088,.08,silver,6)
        if i != 4:
            pole((x,y,7.66),(632+.41*cos(a),65+.41*sin(a),10.03),.084,steel)
    v.pad(frontier=True)


def gangway():
    # The two meshes share one hinge origin. +X points out of the airlock.
    box(-.85,0,1.41,1.61,2.14,3.16,dark)
    box(-.16,0,1.38,.28,1.96,2.89,rubber)
    for side in (-1,1):
        y = side*1.035
        box(-.29,y,1.44,.55,.19,3.04,enamel)
        box(-.33,y,1.38,.61,.23,2.42,rust)
        pole((-.27,y,0),(-.27,y,2.81),.12,steel,12)
        for z in (.21,.66,2.12,2.65):
            drum(-.27,y,z,.148,.089,silver,12)
            pole((-.19,y,z),(.018,y,z),.044,dark,6)
        pole((0,y-side*.19,0),(0,y+side*.12,0),.112,rust,16)
        pole((0,y,0),(0,y+side*.14,0),.071,steel,8)
    box(-.39,0,2.97,.78,2.29,.23,steel)
    for i in range(8):
        box(-.22,-.86+i*.246,3.12,.38,.12,.13,rust)
    v.export('SM_Airlock',bevel=.016)

    box(1.54,0,-.071,3.08,1.86,.14,dark)
    pole((0,-.88,0),(0,.88,0),.079,steel,16)
    for side in (-1,1):
        box(1.54,side*.89,.023,3.06,.08,.094,rust)
        box(1.54,side*.68,-.155,3.08,.12,.077,steel)
        for i in range(9):
            drum(.18+i*.34,side*.89,.069,.028,.021,silver,6)
            box(.18+i*.34,side*.68,-.194,.12,.12,.014,amber)
    for i in range(10):
        x = .17+i*.30
        box(x,0,.012,.238,1.44,.027,steel)
        for dx in (-.08,.0,.08):
            box(x+dx,0,.029,.027,1.31,.016,silver)
        box(x,0,-.15,.23,1.16,.031,enamel if i in (0,9) else steel)
    for side in (-1,1):
        for i in range(4):
            box(1.17+i*.21,side*.25,.043,.054,.56,.012,amber,-side*.52)
    v.export('SM_Gangway',bevel=.008)


gangway()
hollow()
spillway()
station()
freight()
for item in v.glints:
    box(*item)
v.export('SM_FacilitySignals',False,glow=True)
print('Blackpine Frontier', [m['name'] for m in v.scene['meshes']], len(v.glints), 'signals')
