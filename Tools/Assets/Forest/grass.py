"""Tuft ribbons following narrow, opaque UV paths through scanned grass_medium_02 blades."""
import math,random
# Bottom to tip. Atlas centres and available half widths in 1K pixels.
blades=[
    [(43,930,6),(48,700,10),(54,500,11),(54,300,8),(63,200,0)],
    [(955,900,8),(951,750,11),(954,550,18),(953,350,13),(956,250,0)],
    [(382,700,9),(389,600,10),(397,500,8),(404,400,6),(409,350,0)],
    [(161,800,6),(165,600,8),(170,500,9),(176,400,7),(185,300,0)],
    [(829,600,10),(832,550,11),(840,450,10),(846,400,8),(859,300,0)],
]
def tuft(index,far=False):
    rng=random.Random(502+index)
    vertices=[]
    faces=[]
    for i in range((54,46)[index]):
        angle=i*2.39996+rng.uniform(-.28,.28)
        spread=rng.random()**.55
        dx,dy=math.cos(angle),math.sin(angle)
        reach=spread*rng.uniform(.14,.27)
        height=(.43-.23*spread)*rng.uniform(.69,1.08)
        curl=spread**2*rng.uniform(.06,.19)
        lean=index*.08
        angle+=rng.uniform(-1,1)
        width=rng.uniform(.005,.012)
        root=spread*.088
        twist=rng.uniform(-.9,.9)
        blade=rng.choice(blades[:4] if rng.random()<.86 else blades[4:])
        if far and i%3==0:
            continue
        if far:
            width*=1.32
        for j,(u,v,w) in enumerate(blade):
            if far and j in (1,3):
                continue
            t=j/4
            x=dx*(root+reach*(.2*t+.8*t*t))+lean*t
            y=dy*(root+reach*t**1.5)
            z=height*t-curl*t**3-.014*(1-t)
            a=angle+twist*t
            start=len(vertices)
            for side in ([0] if j==4 else [-1,1]):
                offset=width*side*(1-.40*t)
                vertices.append([x-offset*math.sin(a),y+offset*math.cos(a),z,(u+w*side)/1024,1-v/1024])
            if j:
                faces.append([start-2,start-1,start])
                if j!=4:faces.append([start,start-1,start+1])
    return dict(species='Grass',source='tuft '+str(index),original=0,verts=vertices,faces=faces)
