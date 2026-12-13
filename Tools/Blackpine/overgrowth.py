"""Blender 5.2. Reuse the phase 5 surface, without writing any earlier assets."""
from collections import defaultdict
from pathlib import Path
from math import atan2, degrees, hypot, cos, sin, tau
import json
import random
import struct
import sys

import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import watershed as ground
from watershed import seat, stream
import valley as v

out = v.OUT / 'Phase6'
out.mkdir(exist_ok=True)
v.OUT = out
rng = random.Random(6679)
rand, pick = rng.uniform, rng.choice
stands = defaultdict(list)
trails = [v.ridge, v.creek]


def wheel_mask():
    # Map -32..288 by -164..92 m, sampled at 7.8 x 6.25 cm. No projection seams on bends.
    size = 4096
    mask = np.zeros((size, size, 3), np.uint8)
    paths = [[(-11,-1,0), (0,-1,0), (7,-3,0), *v.ridge[1:]],
             [(1,0,0), (9,3,0), *v.creek[1:]]]
    for path in paths:
        # Round corners into short connected chords. Accumulated distance keeps wander continuous.
        for _ in range(3):
            path = [path[0]] + [tuple(a*t+b*(1-t) for a,b in zip(p,q))
                for p,q in zip(path,path[1:]) for t in (.75,.25)] + [path[-1]]
        travel = 0
        for (x,y,_),(b,c,_) in zip(path,path[1:]):
            length = hypot(b-x,c-y)
            u,w = (b-x)/length,(c-y)/length
            l,r = int((min(x,b)+26)*12.8),int((max(x,b)+38)*12.8)
            j,k = int((min(y,c)+158)*16),int((max(y,c)+170)*16)
            X,Y = np.meshgrid((np.arange(l,r)+.5)/12.8-32,(np.arange(j,k)+.5)/16-164)
            t = np.clip((X-x)*u+(Y-y)*w,0,length)
            s = t + travel
            sway = .26*np.sin(s*.35) + .13*np.sin(s*.71)
            d = np.hypot(X-x-u*t+w*sway,Y-y-w*t-u*sway)
            lane = np.abs(d-.88-.045*np.sin(s*.82))
            ridge = np.clip(1-(lane-.125)/.135,0,1)
            mud = np.clip((2.5-d+.28*np.sin(s*1.34)+.21*np.sin(3*X+Y))*.96,0,1)
            wet = .52 + .23*np.sin(X*2.61+Y*.93) + .18*np.sin(3.22*Y-X*1.2) + .24*np.sin(X*.78+Y*.89)
            pools = np.clip((wet-.44)*2.4,0,1)*np.clip((.46-lane)*3.8,0,1)
            # Blend the ends of each chord before union to avoid circular stamping.
            ends = np.maximum(0,np.abs((X-x)*u+(Y-y)*w-length/2)-length/2)
            weight = np.clip(1-ends*2,0,1)
            tile = mask[j:k,l:r]
            for i,value in enumerate((mud,pools,ridge)):
                tile[:,:,i] = np.maximum(tile[:,:,i],np.uint8(value*weight*255))
            travel += length
    # Pooled hollows and a churned apron between the pods and the fork.
    j,k,l,r = 2400,2848,256,580
    X,Y = np.meshgrid((np.arange(l,r)+.5)/12.8-32,(np.arange(j,k)+.5)/16-164)
    apron = np.clip((1-((X-2)/12)**4-(Y/11)**4)*2.4,0,1)
    churn = .47+.17*np.sin(1.31*X+Y*2.2)+.11*np.cos(5*Y-X)+.21*np.sin(1.21*Y-X*.83)
    mask[j:k,l:r,0] = np.maximum(mask[j:k,l:r,0],np.uint8(apron*(.6+.37*churn)*255))
    mask[j:k,l:r,1] = np.maximum(mask[j:k,l:r,1],np.uint8(apron*np.clip((churn-.62)*3,0,.95)*255))
    with (out/'T_Wheelways.tga').open('wb') as f:
        f.write(struct.pack('<BBB9xHHBB',0,0,2,size,size,24,32))
        f.write(mask.tobytes())


# Keep the full team lane and the two 28 m sight corridors unplanted.
def distance(x,y):
    result=999
    for path in trails:
        for a,b in zip(path,path[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
            result=min(result,hypot(x-a[0]-dx*t,y-a[1]-dy*t))
    return result


def channel(x,y):
    if 31<x<233 and y>0:
        c,z,w=stream(x)
        return abs(y-c)-w
    return 99


def plant(kind,x,y,scale,yaw=None,sink=.035,pitch=0,roll=0):
    if isinstance(scale,(int,float)):
        scale=(scale,)*3
    yaw = rand(-180,180) if yaw is None else yaw
    stands[kind].append([round(a,4) for a in (x,y,seat(x,y)-sink,yaw,pitch,roll,*scale)])


def grove(x,y,dense=False):
    if channel(x,y)<.85 or distance(x,y)<3.75 or x>246 or (-9<x<12 and abs(y)<10.7):
        return
    if any(hypot(x-a,y-b)<1.95 for a,b in trunks):
        return
    trunks.append((x,y))
    tall = rng.random()<(.42 if dense else .63)
    kind=pick(['Column1','Column2']) if tall else pick(['Spruce1','Spruce2','Spruce3'])
    height=rand(.86,1.49) if tall else rand(.57,1.28)
    width=height*rand(.75,1.11)
    if distance(x,y)<5 or dense:
        width=min(width,.94)
    plant(kind,x,y,(width,width,height),sink=.33+width*.16,pitch=rand(-6,6),roll=rand(-5,5))
    if rng.random()<.66:
        plant('Root',x,y,width*rand(.74,1.15),sink=.05)


def patch(x,y,kind,size,opening=False):
    if x>247 or channel(x,y)<-.04 or (-8.7<x<11.9 and abs(y)<10.25):
        return
    d=distance(x,y)
    if not opening and d<{'Grass':1.6,'Fern':2.0,'Shrub':2.75,'Young':3.05}[kind]:
        return
    if d<2.6:
        size=min(size,1.03)
    if kind in ('Young','Shrub') and 11<x<15 and -6.1<y<3:
        size=min(size,.81)
    name=kind+pick('AB') if kind!='Young' else 'Spruce1'
    h=rand(.86,1.16)
    plant(name,x,y,(size,size,size*h),sink=.10 if kind=='Young' else .03,
          pitch=rand(-9,9),roll=rand(-7,7))


def verge(x,y,yaw):
    for kind,count,lo,hi,drift in [('Grass',9,.68,1.53,1.34),('Fern',4,.67,1.48,.94),
                                   ('Shrub',1,.74,1.56,.68),('Young',1,.135,.42,.76)]:
        if kind=='Young' and rng.random()>.20:
            continue
        for i in range(rng.randint(1,count)):
            patch(x+rand(-drift,drift),y+rand(-drift,drift),kind,rand(lo,hi))
    if channel(x,y)>.6 and x<244 and distance(x,y)>2.48:
        if rng.random()<.11:
            angle=yaw+rand(-27,27)
            u,w=cos(angle*tau/360),sin(angle*tau/360)
            pitch=degrees(atan2(seat(x+u,y+w)-seat(x-u,y-w),2))
            if abs(pitch)<24:
                plant('Log',x,y,rand(.76,1.28),angle,.06,pitch)
                plant('Root',x-u,y-w,rand(.55,.95),angle,.04,pitch)
        if rng.random()<.19:
            plant('Fungi',x,y,rand(.72,1.65),sink=.015)
        if rng.random()<.42:
            plant('Slash',x,y,rand(.55,1.23),sink=.01)


def scatter():
    # Irregular trees at the immediate edge, a second line in the hollows and distant crowns.
    for path in trails:
        for a,b in zip(path[1:],path[2:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            length=hypot(dx,dy)
            u,w=dx/length,dy/length
            yaw=degrees(atan2(w,u))
            def along(d):
                t=rand(0,length)
                return a[0]+u*t-w*d,a[1]+w*t+u*d
            for side in (-1,1):
                for i in range(int(length*.64)):
                    d=side*pick([rand(3.9,5.7),rand(5.4,9.5),rand(8,16)])
                    grove(*along(d))
                for i in range(int(length*1.18)):
                    d=side*pick([rand(2.1,3.3),rand(2.9,4.2),rand(4,6.6)])
                    x,y=along(d)
                    verge(x,y,yaw)
                for i in range(int(length*.16)):
                    x,y=along(side*rand(1.44,2.2))
                    if x<243 and channel(x,y)>.32:
                        plant('Slash',x,y,rand(.41,.81),yaw+rand(-65,65),.015)
            if path==v.creek and 35<b[0]<235:
                for i in range(int(length*.77)):
                    x=rand(max(34,a[0]),b[0])
                    c,z,width=stream(x)
                    verge(x,c+width+rand(.58,2.9),yaw)
    # Three sides of the pod apron. Leave broad gaps into each trail.
    for i in range(355):
        angle=rand(0,tau)
        x=2.5+rand(12,23)*cos(angle)
        y=rand(11,19)*sin(angle)
        grove(x,y,True)
        if i%2:
            verge(x,y,degrees(angle)+90)
    for x,y in [(12.6,-2),(15,-6.1),(17,1.4),(20,-1.6),(23,2.4),(13.8,-14.7),
                (7.3,11.3),(-2,-11.6),(-10,3),(-10,-6),(-9,9),(18,-10),(23,-14)]:
        grove(x,y,True)
    for i in range(90):
        x,y=rand(12.2,18),rand(-7.3,2.85)
        for k in range(3):
            patch(x+rand(-.53,.53),y+rand(-.53,.53),pick(['Grass','Grass','Fern','Shrub']),rand(.76,1.54),True)
    # Small low rosettes and ground litter break up the gaps between the four lanes.
    for i in range(125):
        x,y=rand(-4,9),pick([-9.7,-5,.04,5,9.7])+rand(-.42,.42)
        if x<-.8 and abs(y)<9 and x>-3.6:
            continue
        plant(pick(['GrassA','GrassB','Slash']),x,y,rand(.21,.61),sink=.022)
    for i in range(53):
        x,y=rand(-9.7,-3.3),rand(-11.2,11.2)
        if min(hypot(x+6,y-p) for p in [-7.5,-2.5,2.5,7.5])>1.88:
            plant(pick(['FernA','GrassB','ShrubA']),x,y,rand(.7,1.24))
    for x,y in [(13,-5.5),(13.2,.3),(12.5,1.6),(-3,-9.4),(6.7,9.6),(10.3,-9.7)]:
        plant('Fungi',x,y,1.38,sink=.008)


trunks=[]


def splinter(a,b,r,tip,colour):
    v.pole(a,b,r,colour,7,tip)


def treeside():
    # Roots with raised knuckles and lateral strands that taper back into the ground.
    bark=(.185,.091,.046)
    for i in range(8):
        a=i*tau/8+rand(-.24,.24)
        reach=rand(.62,1.8)
        prev=(0,0,.38)
        for j,h in enumerate([.25,.17,.12,.09,.12,.04,-.11]):
            a+=rand(-.19,.19)
            d=reach*(j+1)/7
            pos=(d*cos(a),d*sin(a),h+rand(-.03,.03))
            splinter(prev,pos,.022*(8-j),.022*(7-j),v.tint(bark,rand(.6,1)))
            if j==3:
                splinter(prev,(prev[0]+.62*cos(a+.64),prev[1]+.62*sin(a+.64),-.08),.065,.013,bark)
            prev=pos
    v.export('SM_Buttress',False,True)
    for i in range(6):
        x,y=rand(-.72,.72),rand(-.38,.38)
        a=rand(-2,2)
        L=rand(.18,.61)
        for j in range(4):
            a+=rand(-.34,.34)
            end=(x+L*cos(a)*.5,y+L*sin(a)*.5,rand(-.01,.06))
            splinter((x,y,.015),end,.019*(1-j*.18),.014*(1-j*.18),v.tint(bark,rand(.73,1.45)))
            if j==1:
                splinter(end,(x+L*cos(a-.84),y+L*sin(a-.84),.03),.01,.003,bark)
            x,y=end[:2]
    # Cupped fallen leaves catch a scattering of wet highlights.
    for i in range(51):
        x,y=rand(-.7,.7),rand(-.42,.42)
        angle=rand(0,tau)
        length=rand(.047,.114)
        c=pick([(.39,.16,.027),(.37,.28,.063),(.12,.085,.019),(.091,.117,.032)])
        u,w=cos(angle)*length,sin(angle)*length
        base=len(v.verts)
        for t,b,h in [(-.76,0,.011),(0,-.41,.034),(0,0,.019),(0,.36,.044),(1,0,.029)]:
            v.point((x+t*u-b*w,y+t*w+b*u,h),v.tint(c,rand(.65,1.23)))
        for tri in [(0,1,2),(0,2,3),(2,1,4),(2,4,3)]:
            v.faces.append(tuple(base+k for k in tri))
    v.export('SM_BranchLitter',False,True)

    for i in range(13):
        a=rand(0,tau)
        d=rand(.04,.39)
        x,y=d*cos(a),d*sin(a)
        h=rand(.075,.235)*(1.15-d)
        cap=pick([(.51,.13,.018),(.72,.23,.024),(.57,.31,.09)])
        v.pole((x,y,-.05),(x+.014,y,h),h*.126,(.61,.48,.31),8,h*.081)
        start=len(v.verts)
        for j,(r,z) in enumerate([(.08,.81),(.58,.71),(.55,.86),(.39,1.09),(.18,1.19),(.025,1.21)]):
            for k in range(11):
                t=k*tau/11
                v.point((x+.014+h*r*cos(t),y+h*r*sin(t),h*(z+.04*sin(2*t))),
                        (.71,.49,.22) if j<2 else v.tint(cap,rand(.78,1.18)))
                if j:
                    b=start+11*j
                    n=(k+1)%11
                    v.faces.append((b-11+k,b-11+n,b+n,b+k))
    v.export('SM_HoneyCaps',False,True)

    # Windthrow with a bare crown. The lowest forks stay above the shoulder camera.
    def limb(p,q,width,depth):
        mid=tuple((a+b)/2+rand(-.07,.07) for a,b in zip(p,q))
        splinter(p,mid,width,width*.68,bark)
        splinter(mid,q,width*.71,width*.32,bark)
        if depth:
            for start in [mid,q]:
                end=tuple(b+(b-a)*rand(.32,.73)+rand(-.38,.38)*depth for a,b in zip(p,q))
                limb(start,end,width*.46,depth-1)
    from mathutils import Vector
    from mathutils.geometry import interpolate_bezier
    # Cambium ridges stay continuous along each crooked stem. No end caps between joints.
    for variant,tip in enumerate([(5.7,.47,5.44),(3.4,-1.3,7.6),(5.2,1.1,6.2)]):
        knots=interpolate_bezier(Vector((0,0,-.42)),Vector((.05,0,2.65)),
                Vector((rand(.21,1.07),rand(-1,1),tip[2]-.71)),Vector(tip),26)
        for i,p in enumerate(knots):
            p.y+=.09*sin(.77*i+variant)
            p.x+=.068*cos(i*.85+variant)
        base=len(v.verts)
        flutes=[rand(.81,1.17) for _ in range(17)]
        for i,p in enumerate(knots):
            axis=(knots[min(i+1,25)]-knots[max(0,i-1)]).normalized()
            right=axis.cross(Vector((0,1,0))).normalized()
            ahead=axis.cross(right)
            radius=(.014+.217*(1-i/25)**.89+.132*max(0,1-i/5))*rand(.92,1.11)
            for j,f in enumerate(flutes):
                a=tau*j/17+i*.023
                point=p+(right*cos(a)+ahead*sin(a))*radius*f
                v.point(tuple(point),v.tint(bark,f*rand(.47,.95)))
                if i:
                    start=base+17*i
                    k=(j+1)%17
                    v.faces.append((start-17+j,start-17+k,start+k,start+j))
        side=1
        for i in sorted(rng.sample(range(11,25),[9,6,11][variant])):
            p=knots[i]
            side*=-1 if rand(0,1)<.77 else 1
            spread=rand(.42,1.92)*(1.47-i/30)
            end=(p.x+rand(-.62,1.3),p.y+side*spread,p.z+rand(.24,1.83))
            limb(tuple(p),end,rand(.028,.081)*(1.43-i/26),pick([1,2,2,3]))
        v.export('SM_Snag'+['','B','C'][variant],False,True)


def refine():
    # A fallen branch and a clump of caps should never float out from a near-vertical bank.
    for key in ['Fungi','Slash','Log','GrassA','GrassB','FernA','FernB']:
        keep=[]
        for row in stands[key]:
            x,y,z,yaw,pitch,roll,sx,sy,sz=row
            slope=hypot(seat(x+.28,y)-seat(x-.28,y),seat(x,y+.28)-seat(x,y-.28))/.56
            if key in ('Fungi','Slash') and slope>.41 or key=='Log' and slope>.66 or slope>1.5:
                continue
            if key=='Fungi':
                row[6:]=[round(a*.67,4) for a in row[6:]]
            if key=='Slash' and slope>.09:
                a=yaw*tau/360
                u,w=.23*cos(a),.23*sin(a)
                row[4]=degrees(atan2(seat(x+u,y+w)-seat(x-u,y-w),.46))
                row[2]-=.013
            keep.append(row)
        stands[key]=keep
    for i,row in enumerate(stands.pop('Snag')):
        x,y=row[:2]
        if (x,y)==(15,-2) or (47<x<49 and y<-75) or (53<x<55 and y<-76):
            continue
        stands[['Snag','SnagB','SnagC'][i%3]].append(row)
    # A low fringe round the inner side of the wheel ruts and deeper clumps on the outside.
    for path in trails:
        for a,b in zip(path[1:],path[2:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            length=hypot(dx,dy)
            for i in range(int(length*.67)):
                t=rand(0,1)
                side=pick([-1,1])*rand(1.76,2.95)
                x,y=a[0]+dx*t-dy*side/length,a[1]+dy*t+dx*side/length
                if x>242 or channel(x,y)<.27:
                    continue
                for j in range(3):
                    plant(pick(['GrassA','GrassB']),x+rand(-.27,.27),y+rand(-.27,.27),rand(.50,1.33))
                if abs(side)>2.23:
                    plant(pick(['FernA','FernB']),x,y,rand(.8,1.25))


def furniture():
    # Preserve the original pods, sweep posts, cache and later trail geometry exactly.
    # The two heavy rectangular boards become shorter split planks with hand-painted margins.
    old_board=v.board
    def board(x,y,z,yaw,text,c=v.amber,w=5):
        if x!=14:
            return old_board(x,y,z,yaw,text,c,w)
        a=yaw*tau/360
        width=3.48 if y<0 else 2.64
        colour=(.23,.117,.052)
        def xyz(xoff,yoff,h):
            return x+xoff*cos(a)-yoff*sin(a),y+xoff*sin(a)+yoff*cos(a),h
        v.box(*xyz(0,0,.99),.17,.17,2.3,colour,a)
        for j,h in enumerate([1.46,1.70,1.94]):
            v.box(*xyz(.107,rand(-.035,.035),h),.085,width+rand(-.07,.07),.233,v.tint(colour,.55+j*.08),a)
        for side in (-1,1):
            offset=side*(width*.5-.22)
            v.box(*xyz(.077,offset,1.70),.1,.087,.83,colour,a)
            for h in (1.45,1.94):
                v.pole(xyz(.14,offset,h),xyz(.164,offset,h),.032,v.silver,9)
            for j in range(8):
                v.box(*xyz(.155,side*(width*.5-.10),1.4+j*.083),.016,rand(.045,.116),.085,v.tint(c,rand(.56,1.0)),a)
        # Narrow, chipped stripe along the top edge.
        for i in range(38):
            v.box(*xyz(.152,width*((i+.5)/38-.5),2.016),.01,width/38,rand(.02,.056),v.tint(c,rand(.46,.91)),a)
    v.board=board
    export=v.export
    v.export=lambda name:export('SM_TrailFurniture',False)
    v.hollow()


if __name__=='__main__':
    print('Sampling surface',flush=True)
    ground.terrain(sample_only=True)
    print('Sampling tracks',flush=True)
    wheel_mask()
    scatter()
    for i,(x,y) in enumerate(trunks):
        if i%6 or distance(x,y)>7 or x<12:
            continue
        target=min((p for route in trails for p in route),key=lambda p:hypot(x-p[0],y-p[1]))
        plant('Snag',x,y,rand(.91,1.34),degrees(atan2(target[1]-y,target[0]-x)))
    for x,y,a in [(15,-2,-141),(18,1.5,82),(10,-15,70),(-10,7,-15),(6,12,-63),(32,-61,-126),
                  (49,-75,66),(71,28,110),(84,35,90),(98,55,-93)]:
        if channel(x,y)>.4 and distance(x,y)>2.8:
            plant('Snag',x,y,1.23,a)
    refine()
    from clear_forest import clear
    clear(stands,prune=True)
    print({k:len(vv) for k,vv in stands.items()},flush=True)
    (out/'stands.json').write_text(json.dumps(stands,separators=(',',':')))
    treeside()
    furniture()
