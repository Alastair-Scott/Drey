"""The two fixed aprons, bearing houses and overhead relay markers."""
import valley as v
from valley import box, pole, steel, silver, dark, amber, rust, red, warm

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
