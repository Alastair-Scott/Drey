"""Facial anatomy, real fur-card geometry and erupting keratin structures."""
import math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree


def weighted_map(point, weights, transforms):
    return sum(((transforms[bone] @ point) * value for bone, value in weights.items()), V((0,0,0)))


def card(pair, point, normal, direction, length, width, weights, transforms, material, column, collapse=False):
    direction=(direction-normal*normal.dot(direction)).normalized()
    if direction.length<.01:direction=V((0,0,1)).cross(normal).normalized()
    side=direction.cross(normal).normalized();vertices=[]
    for t,w in [(0,.36),(.38,.52),(.75,.38),(1,.09)]:
        center=point+normal*(.0005+length*.33*t*t)+direction*length*t
        for sign in [-1,1]:vertices.append(center+side*width*w*sign)
    target=[]
    for vertex in vertices:
        q=point+(vertex-point)*.01-normal*.002 if collapse else vertex
        target.append(weighted_map(q,weights,transforms))
    u0=(column+.09)/8;u1=(column+.91)/8
    uv=[[(u0,0),(u1,0),(u1,.38),(u0,.38)],[(u0,.38),(u1,.38),(u1,.75),(u0,.75)],[(u0,.75),(u1,.75),(u1,1),(u0,1)]]
    pair.add(vertices,target,[(0,1,3,2),(2,3,5,4),(4,5,7,6)],[weights]*8,material,uv)


def catmull(points,t):
    p=t*(len(points)-1);i=min(int(p),len(points)-2);u=p-i
    a,b,c,d=[V(points[max(0,min(len(points)-1,j))]) for j in [i-1,i,i+1,i+2]]
    return .5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u)


def tail_geometry(pair,base_definition,transforms,hide,fur):
    centers=[base_definition[f'tail_{i+1:02d}'][0] for i in range(8)]+[base_definition['tail_08'][1]]
    radii=[.010,.011,.012,.012,.011,.010,.008,.005,.0015]
    points=[];rs=[];bones=[]
    for ring in range(49):
        t=ring/48;position=t*8;i=min(int(position),7);fraction=position-i
        points.append(catmull(centers,t));rs.append(radii[i]*(1-fraction)+radii[i+1]*fraction)
        current=f'tail_{min(8,i+1):02d}';nxt=f'tail_{min(8,i+2):02d}'
        bones.append({current:1-fraction*.5,nxt:fraction*.5} if current!=nxt else {current:1})
    pair.tube(points,rs,hide,bones,transforms,sides=24,flatten=1.22)
    for _ in range(4500):
        t=pair.rng.uniform(.10,.98);position=t*8;i=min(int(position),7);fraction=position-i
        center=catmull(centers,t);direction=(catmull(centers,min(1,t+.004))-catmull(centers,max(0,t-.004))).normalized()
        axis=direction.cross(V((1,0,0))).normalized();side=direction.cross(axis).normalized()
        angle=pair.rng.random()*math.tau;r=radii[i]*(1-fraction)+radii[i+1]*fraction
        normal=(axis*math.cos(angle)+side*math.sin(angle)/1.22).normalized()
        point=center+r*(axis*math.cos(angle)+side*math.sin(angle)*1.22)
        current=f'tail_{min(8,i+1):02d}';nxt=f'tail_{min(8,i+2):02d}'
        weights={current:1-fraction*.5,nxt:fraction*.5} if current!=nxt else {current:1}
        card(pair,point,normal,direction+normal*.2,pair.rng.uniform(.065,.115),pair.rng.uniform(.004,.008),weights,transforms,fur,pair.rng.choice([0,2,3,5,7]))


def pinnae(pair,base_definition,transforms,ear_mat,fur):
    for sign,side in [(1,'L'),(-1,'R')]:
        bone='ear.'+side;origin=V(base_definition[bone][0]);vertices=[];faces=[];uv=[]
        segments=48;rings=12
        for ring in range(rings+1):
            r=ring/rings
            for k in range(segments):
                angle=math.tau*k/segments
                x=math.cos(angle)*.015*r;z=(math.sin(angle)+1)*.021*r
                y=.008*r*r-.0035+.0008*math.sin(angle*5+.4)*math.sin(math.pi*r)**2
                vertices.append(origin+V((x+sign*.003*r,y,z)))
        for ring in range(rings):
            for k in range(segments):
                faces.append((ring*segments+k,ring*segments+(k+1)%segments,(ring+1)*segments+(k+1)%segments,(ring+1)*segments+k))
                uv.append([(k/segments,ring/rings),((k+1)/segments,ring/rings),((k+1)/segments,(ring+1)/rings),(k/segments,(ring+1)/rings)])
        target=pair.mapped(vertices,bone,transforms)
        for i,p in enumerate(target):
            ring=i//segments;k=i%segments
            if ring>=rings-2:
                edge=max(0,(ring-(rings-2))/2)
                p.z-=.0035*math.sin(k/segments*math.tau*5+.4)**8*edge*edge
        pair.add(vertices,target,faces,[{bone:1}]*len(vertices),ear_mat,uv)
        rim=[]
        for k in range(segments+1):
            a=math.tau*(k%segments)/segments;rim.append(origin+V((.015*math.cos(a)+sign*.003,.0045,(math.sin(a)+1)*.021)))
        pair.tube(rim,[.0012]*len(rim),ear_mat,bone,transforms,sides=6)
        for _ in range(75):
            a=pair.rng.uniform(0,math.pi);r=pair.rng.uniform(.7,1)
            p=origin+V((.015*math.cos(a)*r+sign*.003,.005,(math.sin(a)+1)*.021*r))
            card(pair,p,V((0,-1,.1)).normalized(),V((sign*.2,.1,1)),pair.rng.uniform(.005,.012),.003,{bone:1},transforms,fur,pair.rng.choice([0,2,3,5]))


def facial_detail(pair,transforms,materials):
    dark,eye,iris,ear,horn,flesh,lip,fur=materials
    # An open oral volume is exposed as the lower jaw and cheek tissue separate.
    mouth=[];faces=[];uv=[];rings=14;segments=40
    for j in range(rings+1):
        theta=j/rings*math.pi*.5
        for i in range(segments):
            a=i/segments*math.tau
            mouth.append(V((.057*math.sin(theta)*math.cos(a),-.84+.14*math.cos(theta),.446+.073*math.sin(theta)*math.sin(a))))
    for j in range(rings):
        for i in range(segments):
            faces.append((j*segments+i,(j+1)*segments+i,(j+1)*segments+(i+1)%segments,j*segments+(i+1)%segments))
            uv.append([(i/segments,j/rings),(i/segments,(j+1)/rings),((i+1)/segments,(j+1)/rings),((i+1)/segments,j/rings)])
    anchor=V((0,-.235,.173));base=[anchor+(p-V((0,-.76,.446)))*.001 for p in mouth]
    pair.add(base,mouth,faces,[{'head':1}]*len(mouth),lip,uv,'mutant')
    jaw=[(-.067,-.655,.451),(-.062,-.711,.416),(-.048,-.786,.391),(-.024,-.833,.386),(0,-.845,.386),(.024,-.833,.386),(.048,-.786,.391),(.062,-.711,.416),(.067,-.655,.451)]
    closed=[(x*.20,-.246+(y+.80)*.15,.171) for x,y,z in jaw]
    pair.tube(closed,[.0016]*len(jaw),flesh,'jaw',transforms,jaw,[.012,.012,.011,.010,.010,.010,.011,.012,.012],sides=16)
    pair.sphere('Tongue',(0,-.242,.173),(.008,.012,.001),flesh,'jaw',transforms,(0,-.772,.401),(.022,.044,.005),segments=32,rings=14)
    for sign in [-1,1]:
        upper=[(sign*.057,-.827,.493),(sign*.067,-.785,.490),(sign*.072,-.730,.482),(sign*.067,-.665,.455)]
        pair.mutant_tube(upper,[.005,.007,.008,.010],flesh,'head',(0,-.22,.178),sides=14)
        # Thin buccal tissue bridges the rear of the open mouth rather than a floating jaw.
        vertices=[V((sign*.063,-.665,.480)),V((sign*.066,-.723,.482)),V((sign*.060,-.731,.420)),V((sign*.061,-.660,.446))]
        base=[V((sign*.014,-.232,.174))+(q-V((sign*.063,-.69,.45)))*.001 for q in vertices]
        pair.add(base,vertices,[(0,1,2,3)], [{'head':.5,'jaw':.5}]*4,flesh,[[(0,0),(1,0),(1,1),(0,1)]],'mutant')
    for sign,side in [(1,'L'),(-1,'R')]:
        center=V((sign*.029,-.211,.214))
        pair.sphere('Orbital socket',center,(.009,.0105,.009),dark,'head',transforms,segments=32,rings=18)
        pair.sphere('Cornea',center+V((sign*.002,-.001,.0005)),(.0078,.009,.0078),eye,'head',transforms,segments=40,rings=24)
        pair.sphere('Iris',center+V((sign*.0083,-.003,.0005)),(.0006,.0042,.0042),iris,'head',transforms,segments=32,rings=18)
        pair.sphere('Pupil',center+V((sign*.0089,-.0034,.0005)),(.0005,.0040,.0040),eye,'head',transforms,segments=32,rings=18)
        # Thin eyelid margins make the eye sit within the skull rather than on it.
        lid=[]
        for i in range(23):
            a=math.tau*i/22;lid.append(center+V((sign*.0038,.0102*math.cos(a),.009*math.sin(a))))
        pair.tube(lid,[.0013]*len(lid),dark,'head',transforms,sides=6)
        pair.sphere('Nostril',(sign*.0048,-.276,.184),(.0032,.0025,.0019),dark,'head',transforms,segments=20,rings=12)
        pair.tube([(sign*.004,-.273,.177),(sign*.007,-.266,.174),(sign*.015,-.247,.172),(sign*.020,-.235,.173)],[.0005,.0005,.00055,.0003],lip,'head',transforms,sides=5)
        pair.tube([(sign*.004,-.266,.177),(sign*.004,-.267,.175),(sign*.0035,-.268,.175)],[.0025,.0023,.0016],horn,'head',transforms,
                  [(sign*.021,-.837,.509),(sign*.024,-.857,.467),(sign*.018,-.872,.433)],[.012,.010,.002],sides=12,flatten=.72)
        pair.tube([(sign*.004,-.263,.174),(sign*.004,-.265,.176)],[.002,.0014],horn,'jaw',transforms,
                  [(sign*.020,-.841,.395),(sign*.023,-.875,.423),(sign*.017,-.885,.463)][:2],[.010,.003],sides=12,flatten=.7)
        for k in range(6):
            y=-.256+k*.007
            pair.tube([(sign*.016,y,.170),(sign*.016,y-.001,.173)],[.0013,.0004],horn,'head',transforms,
                      [(sign*(.046+k*.003),-.83+k*.019,.490),(sign*(.048+k*.003),-.836+k*.019,.455)],[.006,.0006],sides=8)
        for k in range(12):
            origin=V((sign*.019,-.255+k*.0014,.178+(k%4)*.002))
            points=[origin,origin+V((sign*.025,-.007,.002)),origin+V((sign*(.045+k*.001),-.003,.005+(k%3)*.002))]
            pair.tube(points,[.000065,.000030,.000004],dark,'head',transforms,sides=4)
    for sign in [-1,1]:
        # The shorter central incisors retain the squirrel's recognisable rodent mouth.
        pair.mutant_tube([(sign*.008,-.841,.503),(sign*.009,-.852,.479),(sign*.008,-.860,.454)], [.0075,.007,.0035],horn,'head',(0,-.25,.175),sides=16,flatten=.72)
    gum=[(-.045,-.832,.500),(-.024,-.839,.505),(0,-.841,.503),(.024,-.839,.505),(.045,-.832,.500)]
    pair.mutant_tube(gum,[.004,.005,.0045,.005,.004],flesh,'head',(0,-.25,.176),sides=12)
    pair.sphere('Nose',(0,-.275,.181),(.008,.005,.0055),dark,'head',transforms,segments=32,rings=20)


def digits(pair,definition,transforms,skin,horn):
    """Splayed fingers with joint volumes, dorsal folds and recurved dark claws."""
    for sign,side in [(1,'L'),(-1,'R')]:
        for chain,count in [('front',4),('hind',5)]:
            bone=f'{chain}_paw.{side}';center=V(definition[bone][1])
            for i in range(count):
                spread=i-(count-1)*.5;offset=spread*.0062
                length=.023+.007*(1-abs(spread)/max(1,count*.5))
                start=center+V((offset*.66,.012,.0015))
                tip=center+V((offset*1.2,-length,.000))
                points=[];radii=[]
                for k in range(13):
                    t=k/12;points.append(start.lerp(tip,t)+V((0,0,.0038*math.sin(math.pi*t))))
                    joint=.0008*math.exp(-((t-.34)/.12)**2)+.00055*math.exp(-((t-.71)/.10)**2)
                    radii.append(.0036*(1-t)+.0017*t+joint)
                pair.tube(points,radii,skin,bone,transforms,sides=14,flatten=.78)
                for t in [.30,.39,.66,.74]:
                    q=start.lerp(tip,t)+V((0,0,.0038*math.sin(math.pi*t)+.0026))
                    crease=[q+V((a*.0027,math.sin(a*math.pi)*.0002,-abs(a)*.0006)) for a in [-1,-.5,0,.5,1]]
                    pair.tube(crease,[.00014,.00018,.0002,.00018,.00014],skin,bone,transforms,sides=5)
                claw=[tip,tip+V((0,-.0035,.0018)),tip+V((0,-.007,.001)),tip+V((0,-.009,-.001))]
                mutated=[transforms[bone]@p for p in claw]
                pair.tube(claw,[.0021,.0018,.0011,.00008],horn,bone,transforms,mutated,[.0065,.005,.0028,.00015],sides=14,flatten=.8)
            pair.sphere('Paw pad',center+V((0,.005,-.0025)),(.0115,.013,.0018),skin,bone,transforms,segments=24,rings=12)


def plate(pair,center,width,length,height,material,bone,anchor,angle=0):
    """Thin swept shield, with a keeled ridge and a hooked rear point."""
    vertices=[];faces=[];uv=[];rows=36;columns=28
    for layer in range(2):
        for row in range(rows+1):
            t=row/rows
            breadth=width*max(.008,math.sin(math.pi*(.15+.85*t)))**1.1
            for column in range(columns+1):
                u=column/columns*2-1
                chip=1-(.06*math.sin(row*3.8+column*2.4)**8+.16*math.exp(-((t-.71)/.045)**2)+.11*math.exp(-((t-.87)/.033)**2))*abs(u)**6
                x=u*breadth*chip
                y=length*(-.65+1.65*t)
                keel=height*(.18+.82*math.sin(t*math.pi*.8))*(1-abs(u)**.6)
                hook=height*.70*t**5
                growth=.0018*math.sin(t*76+abs(u)*11)*abs(u)**.5*math.sin(math.pi*t)
                flutes=.0022*math.cos(u*27+t*9)*math.sin(math.pi*t)*(1-abs(u)**6)
                z=keel+hook+growth+flutes-(.0035 if layer else 0)
                vertices.append(V(center)+V((x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle),z)))
    stride=columns+1;layer_size=(rows+1)*stride
    for layer in range(2):
        for row in range(rows):
            for column in range(columns):
                i=layer*layer_size+row*stride+column
                f=(i,i+1,i+stride+1,i+stride)
                faces.append(f if layer==0 else tuple(reversed(f)))
                uv.append([(column/columns,row/rows),((column+1)/columns,row/rows),((column+1)/columns,(row+1)/rows),(column/columns,(row+1)/rows)])
    perimeter=list(range(stride))+[r*stride+columns for r in range(1,rows+1)]+[rows*stride+c for c in range(columns-1,-1,-1)]+[r*stride for r in range(rows-1,0,-1)]
    for k,a in enumerate(perimeter):
        b=perimeter[(k+1)%len(perimeter)];faces.append((a,b,b+layer_size,a+layer_size));uv.append([(0,0),(1,0),(1,1),(0,1)])
    normal=[V(anchor)+(p-V(center))*.001 for p in vertices]
    pair.add(normal,vertices,faces,[{bone:1}]*len(vertices),material,uv,'mutant')


def mutant_details(pair,base_definition,mutant_definition,core_target,core_faces,transforms,chitin,edge,flesh,horn):
    surface=BVHTree.FromPolygons(core_target,core_faces,all_triangles=False)
    for k,y in enumerate([-.42,-.26,-.08,.10,.28,.43]):
        hit=surface.ray_cast(V((0,y,2)),V((0,0,-1)))
        z=hit[0].z if hit[0] is not None else .55
        bone='chest' if y<-.2 else 'spine' if y<.13 else 'pelvis'
        anchor=base_definition[bone][0]
        plate(pair,(0,y,z-.012),.065 if k<2 else .075,.13,.046,chitin,bone,anchor)
    for sign,side in [(1,'L'),(-1,'R')]:
        names=[f'aux_{part}.{side}' for part in ['upper','lower','blade']]
        for i,bone in enumerate(names):
            head,tail,_=mutant_definition[bone];head,tail=V(head),V(tail)
            points=[head,head.lerp(tail,.35)+V((sign*.018,.006,.012)),head.lerp(tail,.72)+V((sign*.012,-.012,.025)),tail]
            radii=[.033,.045,.030,.022] if i==0 else [.027,.039,.026,.018] if i==1 else [.035,.065,.043,.0002]
            if i==2:points=[head,head.lerp(tail,.35)+V((sign*.075,-.055,.04)),head.lerp(tail,.72)+V((sign*.045,-.065,.005)),tail]
            smooth=[catmull(points,t/18) for t in range(19)]
            sizes=[radii[min(2,int(t/18*3))]*(1-(t/18*3-min(2,int(t/18*3))))+radii[min(3,int(t/18*3)+1)]*(t/18*3-min(2,int(t/18*3))) for t in range(19)]
            pair.mutant_tube(smooth,[r*(1+.045*math.sin(j*2.3)) for j,r in enumerate(sizes)],flesh if i==0 else chitin,bone,base_definition[bone][0],sides=28,flatten=.22 if i==2 else .66)
            if i==2:
                sharpened=[p+V((sign*.022,0,.005)) for p in points]
                pair.mutant_tube(sharpened,[.003,.002,.001,.0001],chitin,bone,base_definition[bone][0],sides=7)
        # Smaller asymmetric hooks emerge around the shoulder and the hock.
        for k in range(3):
            x=sign*(.12+k*.028);y=-.31+k*.11
            hit=surface.find_nearest(V((x,y,.48)))
            if hit[0] is None:continue
            p=hit[0];direction=V((sign*.085,.06,.11))
            pair.mutant_tube([p,p+direction*.55,p+direction],[.022,.015,.0002],chitin,'chest',base_definition['chest'][0],sides=11,flatten=.6)
        # Face fissures frame, rather than replace, the recognizable squirrel eyes.
        eye=transforms['head']@V((sign*.034,-.211,.214))
        arch=[eye+V((sign*.003,-.05,.025)),eye+V((sign*.005,-.025,.044)),eye+V((sign*.006,.025,.045)),eye+V((sign*.003,.058,.016))]
        pair.mutant_tube(arch,[.007,.013,.012,.001],chitin,'head',base_definition['head'][0],sides=12,flatten=.65)
        jawline=[(sign*.057,-.82,.494),(sign*.077,-.74,.516),(sign*.078,-.67,.53)]
        pair.mutant_tube(jawline,[.006,.014,.004],flesh,'head',base_definition['head'][0],sides=10)
        for k in range(4):
            p=V((sign*(.085+k*.018),-.65+k*.043,.52-k*.008))
            pair.mutant_tube([p,p+V((sign*.015,-.005,-.030)),p+V((sign*.012,-.027,-.041))],[.014,.009,.0002],chitin,'head',base_definition['head'][0],sides=10,flatten=.6)
    # Segmented tail spurs remain surrounded by a ragged fur plume.
    for i in range(2,8):
        bone=f'tail_{i:02d}';p=V(mutant_definition[bone][0])
        pair.mutant_tube([p,p+V((0,-.09,.04)),p+V((0,-.17,.12)),p+V((0,-.21,.08))],[.033,.030,.014,.0002],chitin,bone,base_definition[bone][0],sides=12,flatten=.6)


def reference_refinements(pair,base_definition,core_target,core_faces,chitin,edge,flesh):
    surface=BVHTree.FromPolygons(core_target,core_faces,all_triangles=False)
    for sign in [-1,1]:
        for k in range(8):
            y=-.20+k*.075;points=[]
            center=V((0,y,.515))
            for i in range(25):
                a=.24+i/24*1.53;radial=V((sign*math.sin(a),0,math.cos(a)))
                p,n,_,_=surface.ray_cast(center+radial*.6,-radial,.7)
                if p is not None:points.append(p+n*.0018)
            if len(points)>12:
                bone='chest' if y<-.16 else 'spine' if y<.13 else 'pelvis'
                pair.mutant_tube(points,[.0038+.0032*math.sin(i/(len(points)-1)*math.pi) for i in range(len(points))],edge,bone,base_definition[bone][0],sides=10,flatten=.55)
        # Three narrow cranial shields form the split brow seen in the reference.
        for k in range(3):
            start=len(pair.mutant);center=(sign*(.018+k*.019),-.65+k*.032,.64-k*.005)
            plate(pair,center,.020,.14,.018,chitin,'head',base_definition['head'][0],angle=sign*(.14+k*.10))
            for i in range(start,len(pair.mutant)):
                p=pair.mutant[i];hit=surface.ray_cast(V((p.x,p.y,1.5)),V((0,0,-1)),1.3)
                if hit[0] is not None:p.z=max(center[2]-.025,min(center[2]+.010,hit[0].z))+.0015+(p.z-center[2])*.62


def muscle_fibres(pair,base_definition,mutant_definition,target,faces,transforms,flesh,sinew):
    surface=BVHTree.FromPolygons(target,faces,all_triangles=False)
    rng=pair.rng
    for sign,side in [(1,'L'),(-1,'R')]:
        for k in range(84):
            y0=rng.uniform(-.32,.25);length=rng.uniform(.07,.21);z=rng.uniform(.37,.61)
            points=[]
            for i in range(7):
                t=i/6
                query=V((sign*(.18+.03*math.sin(t*math.pi)),y0+length*t,z+.025*math.sin(t*math.pi)))
                p,n,_,_=surface.find_nearest(query)
                if p is not None:points.append(p+n*rng.uniform(.001,.0025))
            if len(points)==7:
                radius=rng.uniform(.0007,.0017)
                pair.mutant_tube(points,[radius*.5,radius,radius,radius,radius,radius*.7,.0002],sinew if k%4==0 else flesh,'spine',base_definition['spine'][0],sides=5,flatten=.6)
        for chain in ['front','hind']:
            for part in ['upper','lower']:
                bone=f'{chain}_{part}.{side}';head,tail,_=mutant_definition[bone];head,tail=V(head),V(tail)
                direction=(tail-head).normalized();axis=direction.cross(V((1,0,0))).normalized();cross=direction.cross(axis).normalized()
                # Half-buried muscle bellies create readable volume, with narrow tendon ends.
                for bundle in range(4):
                    angle=bundle*math.tau/4+.31
                    points=[];sizes=[]
                    for j in range(17):
                        t=.13+.74*j/16;twist=angle+.20*math.sin(t*math.pi)
                        normal=axis*math.cos(twist)+cross*math.sin(twist)
                        query=head.lerp(tail,t)+normal*.13
                        hit,n,_,_=surface.find_nearest(query)
                        if hit is None:continue
                        r=(.008 if part=='upper' else .0045)*math.sin(math.pi*j/16)**.8+.0004
                        points.append(hit-n*r*.48);sizes.append(r)
                    if len(points)==17:pair.mutant_tube(points,sizes,flesh,bone,base_definition[bone][0],sides=14,flatten=.84)
                for k in range(28):
                    angle=rng.uniform(-math.pi,math.pi);normal=axis*math.cos(angle)+cross*math.sin(angle)
                    points=[]
                    for i in range(6):
                        t=.12+i*.14;query=head.lerp(tail,t)+normal*.08
                        p,n,_,_=surface.find_nearest(query)
                        if p is not None:points.append(p+n*.0015)
                    if len(points)==6:
                        r=rng.uniform(.0007,.0015);pair.mutant_tube(points,[.0002,r,r,r,r,.0002],flesh,bone,base_definition[bone][0],sides=5,flatten=.5)
        # Rolled skin and exposed connective tissue at each scythe's emergence.
        bone='aux_upper.'+side;center=V(mutant_definition[bone][0]);points=[]
        for i in range(25):
            angle=math.tau*i/24
            points.append(center+V((sign*.014,.035*math.cos(angle),.032*math.sin(angle))))
        pair.mutant_tube(points,[.0032+.001*math.sin(i*1.7) for i in range(25)],sinew,bone,base_definition[bone][0],sides=7)
