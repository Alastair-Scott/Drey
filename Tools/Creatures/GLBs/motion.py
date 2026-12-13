"""Nibbler motion in metres. Rest axes in armature space are right, back, up."""
from math import cos, sin, pi, radians, sqrt, atan2, degrees
from mathutils import Quaternion, Vector

BASE = {'Forage':240, 'Flee':34, 'StopWatch':75, 'TurnBase':145}
MUTANT = {'TurnMutant':145, 'Chase':30, 'Attack':72}
V = Vector
X,Y,Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
TAU = 2*pi


def ramp(t, start, end):
    f = max(0,min(1,(t-start)/(end-start)))
    return f*f*(3-2*f)


def curve(t, *points):
    for (start,a),(end,b) in zip(points,points[1:]):
        if t <= end:
            return a+(b-a)*ramp(t,start,end)
    return points[-1][1]


def bell(t, at, width):
    return 1-ramp(abs(t-at),0,width)


def rot(pitch=0, yaw=0, roll=0):
    return Quaternion(Z,radians(yaw)) @ Quaternion(Y,radians(roll)) @ Quaternion(X,radians(pitch))


def bend(a,b,d,pole):
    # Law of cosines. Preserve the elbow/knee bend direction through extension.
    n = d.normalized()
    u = (pole-n*pole.dot(n)).normalized()
    length = min(a.length+b.length-.0001,max(abs(a.length-b.length)+.0001,d.length))
    h = (a.length_squared-b.length_squared+length*length)/(2*length)
    joint = n*h + u*sqrt(max(0,a.length_squared-h*h))
    return a.rotation_difference(joint), b.rotation_difference(n*length-joint)


def motion(rig, clip, tick):
    t=tick/100
    mutant=clip in MUTANT
    target = {}
    x=y=0
    z=-.008
    pelvis=spine=chest=neck=head=look=roll=jaw=tail=lash=ears=0
    reach=fan=0
    weight=1
    sprint=clip in ('Flee','Chase')
    turn=clip in ('TurnBase','TurnMutant')
    if clip in ('Forage','StopWatch'):
        f=TAU*t/2.4 if clip=='Forage' else 0
        stop=ramp(t,0,.19) if clip=='StopWatch' else 0
        sniff=sin(7*f)+.4*sin(13*f)
        eat=1-stop
        paw=bell(f,1.8,.8)
        lift=bell(f,4.45,.88)
        x=.009*eat*sin(f)
        y=-.013*eat
        z-=eat*(.013+.006*sin(2*f))
        pelvis=5*eat
        spine=(10-5*lift)*eat
        chest=7*eat
        neck=(27+3*sniff-13*lift)*eat-9*stop
        head=(12+2*sniff-4*lift)*eat-4*stop
        look=(15*sin(f)+4*sin(3*f)+9)*eat
        roll=(6*sin(2*f)+5)*eat
        jaw=eat*(3+3*sin(11*f))
        tail=(7*sin(f)+2*sin(3*f)+3)*eat
        lash=12*eat*sin(2*f)
        ears=7*sniff*eat
        if clip=='StopWatch':
            neck-=5*bell(t,.18,.10)
            head+=3*bell(t,.30,.10)
            ears-=17*bell(t,.14,.10)
            tail-=8*bell(t,.21,.19)
            roll=roll-5*bell(t,.47,.24)
            jaw=jaw+2*bell(t,.22,.13)
        target['hand.L']=(.017*paw*sin(4*f),.033*paw,0)
    elif turn:
        # Both skins recoil on the same clock. Growth and limb extension are independent.
        tremor=sin(46*t)*bell(t,.49,.37)+.6*sin(58*t)*bell(t,.96,.28)
        hit=bell(t,.09,.09)+.75*bell(t,.43,.09)+.6*bell(t,.77,.09)
        coil=ramp(t,1.01,1.43)
        weight=.88+.12*ramp(t,.28,1.25) if mutant else 1
        z-=.021*hit+.048*coil+.004*tremor
        y=.010*hit+.031*coil
        x=.008*bell(t,.48,.33)*sin(19*t)
        pelvis=4*hit-4*coil
        spine=5*hit+9*coil
        chest=3*hit+5*coil
        neck=-9+curve(t,(0,0),(.11,18),(.26,-8),(.43,12),(.6,-11),(.81,7),(1,-4),(1.45,10))
        head=-4-7*hit+3*tremor-4*coil
        roll=curve(t,(0,0),(.09,14),(.29,-8),(.43,-16),(.6,11),(.86,-4),(1.17,0))+4*tremor
        look=7*sin(16*t)*bell(t,.54,.54)
        ears=21*hit+5*tremor+12*coil
        tail=-13*hit+10*bell(t,.61,.4)+9*coil
        lash=17*sin(12*t)*bell(t,.62,.59)
        jaw=curve(t,(0,-12 if mutant else 0),(.23,-9 if mutant else 6),(.43,12),(.59,-4),(.79,10),(.95,2),(1.19,8),(1.45,-6))+3*tremor
        reach=curve(t,(0,3),(.28,4),(.43,11),(.63,23),(.83,11),(1.03,26),(1.45,9))
        fan=curve(t,(0,2),(.43,9),(.65,23),(1.02,14),(1.45,13))
    elif sprint:
        period=MUTANT['Chase'] if mutant else BASE['Flee']
        phase=tick/period
        a=TAU*phase
        bounce=sin(a)
        z+=.042*bounce-.011
        y=.013*sin(a+.65)
        pelvis=-9*cos(a)
        spine=8*sin(a-.65)
        chest=5*sin(a+.4)
        neck=-7-5*bounce
        head=5+5*cos(a)
        ears=22+6*sin(a-.6)
        jaw=6+4*sin(a-.9) if mutant else 1+sin(a)
        tail=12*cos(a-.9)
        lash=6*sin(a-.35)
        reach=19+10*cos(a)
        fan=9+3*sin(a)
        for side,lag in [('L',0),('R',.06)]:
            for hand,contact in [(True,.63),(False,.90)]:
                u=(phase-contact-lag+.5)%1-.5
                # Paws travel back in stance, tuck underneath and reach ahead in flight.
                length=.09 if hand else .087
                back=curve(u,(-.5,0),(-.29,-length),(-.06,-length),(0,0),(.06,length),(.23,length),(.5,0))
                up=curve(u,(-.5,.112),(-.23,.092),(-.06,0),(.06,0),(.30,.12),(.5,.112))
                # Keep the rear knees below the hip when the spine rolls onto the front feet.
                if hand:
                    up=min(up,max(.05,.105+z))
                else:
                    up=min(up,max(.032,.084+z))
                    if back<0:
                        back*=.72
                target[('hand.' if hand else 'foot.')+side]=(back,up,24*sin(TAU*u)*min(1,up/.055))
    elif clip=='Attack':
        launch=ramp(t,0,.13)
        hit=bell(t,.34,.14)
        land=bell(t,.49,.115)
        settle=ramp(t,.51,.72)
        flight=max(0,min(1,(t-.055)/.38))
        z+=-.048*(1-launch)+.17*4*flight*(1-flight)-.043*land
        y=.031*(1-launch)-.045*hit
        pelvis=-4*(1-launch)-12*bell(t,.16,.16)+7*land
        spine=9*(1-launch)+7*hit
        chest=5*(1-launch)-6*bell(t,.19,.16)+5*land
        neck=1-12*bell(t,.18,.17)+4*hit-5*settle
        head=-8+12*hit+4*settle
        jaw=curve(t,(0,-6),(.15,8),(.29,16),(.36,-10),(.49,-3),(.72,4))
        reach=curve(t,(0,9),(.13,30),(.29,60),(.36,43),(.51,14),(.72,18))
        fan=curve(t,(0,13),(.18,20),(.34,7),(.54,16),(.72,10))
        ears=12+9*hit
        tail=9*(1-launch)+14*bell(t,.21,.18)-12*land
        for side,sign in [('L',1),('R',-1)]:
            for hand in [True,False]:
                extend=bell(t,.246+.013*sign,.21)
                up=4*flight*(1-flight)*(.20 if hand else .18)
                target[('hand.' if hand else 'foot.')+side]=((-1 if hand else 1)*.128*extend,up,(-17 if hand else 21)*extend)
    else:
        raise ValueError(clip)

    bones=rig.data.bones
    start=bones['pelvis'].head_local
    shift=V((x,y,z))
    absolute={}
    result={}
    def origin(name):
        b=bones[name]
        if name=='pelvis':
            return start*weight+shift
        parent=b.parent.name
        base,q=absolute[parent]
        return base+q@((b.head_local-b.parent.head_local)*weight)

    def add(name,q,world=False):
        b=bones[name]
        parent=absolute[b.parent.name][1] if name!='pelvis' else Quaternion()
        if world:
            q=parent.inverted()@q
        B=b.matrix_local.to_quaternion()
        result[name]=B.inverted()@q@B
        absolute[name]=(origin(name),parent@q)
    add('pelvis',rot(pelvis))
    add('spine',rot(spine))
    add('chest',rot(chest))
    add('neck',rot(neck,look*.4))
    add('head',rot(head,look*.6,roll))
    add('jaw',rot(jaw))
    for i in range(1,7):
        add(f'tail_{i:02}',rot(tail*(.7 if i==1 else .11),lash*(.6 if i==1 else .15),lash*.13))
    for side,sign in [('.L',1),('.R',-1)]:
        add('ear'+side,rot(ears*(1 if sign==1 else .72),0,sign*ears*.3))
        for front in [True,False]:
            first,second,end=[k+side for k in (('upper_arm','forearm','hand') if front else ('thigh','shin','foot'))]
            back,up,pitch=target.get(end,(0,0,0))
            tip=bones[end].head_local.copy()
            if mutant and turn:
                # Recover full paw spacing as the mutant grows.
                base=V((.0648*sign,-.216,.0216)) if front else V((.0792*sign,.072,.0216))
                tip=base.lerp(tip,ramp(t,.35 if front else .73,1.26))
            tip+=V((0,back,up))
            a=bones[first].head_local
            b=bones[second].head_local
            c=bones[end].head_local
            pole=V((.18*sign,1,0)) if front else V((.22*sign,-1,0))
            q1,q2=bend((b-a)*weight,(c-b)*weight,tip-origin(first),pole)
            q3=q2
            if sprint and not front:
                # Fold the hock independently when the foot comes under the belly.
                # A rigid lower chain drives the thigh back up into the pelvis here.
                thigh=q1@(b-a)
                angle=degrees(atan2(-thigh.y,-thigh.z))
                if angle>47:
                    blend=ramp(angle,47,59)
                    q1=rot(blend*(angle-54))@q1
                    knee=origin(first)+q1@(b-a)
                    h=bones['hock'+side].head_local
                    shin,hock=bend(h-b,c-h,tip-knee,V((0,1,.08)))
                    q3=q2.slerp(hock,blend)
                    q2=q2.slerp(shin,blend)
            add(first,q1,True)
            add(second,q2,True)
            if not front:
                add('hock'+side,q3,True)
            add(end,rot(pitch),True)
        if mutant:
            # Lift the hook about its shoulder, preserving its reach as the chest dips.
            hook=['scythe_'+str(i)+side for i in range(1,5)]
            arcs=[rot(-reach*.67,0,-sign*fan),rot(-reach*.20,sign*fan*.3),rot(-reach*.20),rot(reach*.13)]
            shoulder=absolute['chest'][1]
            tip=Vector((0,0,0))
            q=shoulder
            for k,r in zip(hook,arcs):
                q=q@r
                tip+=q@((bones[k].tail_local-bones[k].head_local)*weight)
            floor=.022-origin(hook[0]).z
            adjustment=Quaternion()
            if tip.z<floor:
                planar=Vector((tip.x,tip.y,0)).normalized()
                goal=planar*sqrt(max(0,tip.length_squared-floor*floor))+Z*floor
                adjustment=tip.rotation_difference(goal)
            add(hook[0],adjustment@shoulder@arcs[0],True)
            for k,r in zip(hook[1:],arcs[1:]):
                add(k,r)
    offset=bones['pelvis'].matrix_local.to_quaternion().inverted()@(shift+start*(weight-1))
    return result, offset, weight

