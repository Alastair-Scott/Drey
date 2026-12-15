"""Build original Blackpine blockout meshes in metres, X east and Y south."""
import bpy
import json
import random
from math import cos, sin, pi, hypot, sqrt, atan2
from pathlib import Path
from mathutils import Vector

OUT = Path(__file__).resolve().parents[2] / 'Saved/Blackpine'
random.seed(909)
rand = random.uniform
tau = 2 * pi
scene = dict(meshes=[], trees=[], lights=[], signs=[], starts=[], markers={}, routes={})
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, faces, colours = [], [], []


def tint(c, scale):
    return tuple(min(1, k * scale) for k in c)


def point(p, colour):
    verts.append(p)
    colours.append((*colour, 1))
    return len(verts) - 1


def export(name, collision=True, smooth=False, glow=False, bevel=0):
    mesh = bpy.data.meshes.new(name)
    # Reflect into Blender's right handed coordinates before FBX conversion.
    mesh.from_pydata([(x, -y, z) for x, y, z in verts], [], [f[::-1] for f in faces])
    colour = mesh.color_attributes.new(name='Albedo', type='BYTE_COLOR', domain='POINT')
    colour.data.foreach_set('color', [v for c in colours for v in c])
    if bevel:
        import bmesh
        edit = bmesh.new()
        edit.from_mesh(mesh)
        # Only structural edges. Leave fine fasteners, plates and paint marks intact.
        edges = [e for e in edit.edges if e.is_manifold and e.calc_face_angle() > .6
                 and all(adj.calc_length() > 4 * bevel for vert in e.verts for adj in vert.link_edges)]
        bmesh.ops.bevel(edit,geom=edges,offset=bevel,segments=2,affect='EDGES',clamp_overlap=True)
        edit.to_mesh(mesh)
        edit.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    # Project each face along its dominant normal for stable import tangents.
    uv = mesh.uv_layers.new(name='UVMap')
    for f in mesh.polygons:
        axis = max(range(3),key=lambda k:abs(f.normal[k]))
        for j in f.loop_indices:
            p = mesh.vertices[mesh.loops[j].vertex_index].co
            uv.data[j].uv = (p[(axis+1)%3],p[(axis+2)%3])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(OUT / (name+'.fbx')), use_selection=True,
                             axis_forward='-Y', axis_up='Z', bake_anim=False, mesh_smooth_type='FACE', colors_type='LINEAR')
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    scene['meshes'].append(dict(name=name, collision=collision, glow=glow))
    verts.clear()
    faces.clear()
    colours.clear()


def box(x, y, z, w, d, h, c, yaw=0):
    """Centre, dimensions and yaw in radians."""
    a, b = cos(yaw), sin(yaw)
    i = len(verts)
    for k in (-h/2, h/2):
        for u, v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)):
            point((x+a*u-b*v, y+b*u+a*v, z+k), c)
    for f in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        faces.append(tuple(i+j for j in f))


def pole(start, end, r, c, n=10, top=None):
    a, b = Vector(start), Vector(end)
    norm = (b-a).normalized()
    u = norm.orthogonal().normalized()
    v = norm.cross(u)
    i = len(verts)
    for p, radius in ((a,r), (b,top if top is not None else r)):
        for j in range(n):
            t = j*tau/n
            point(tuple(p+radius*(u*cos(t)+v*sin(t))), c)
    faces.extend([tuple(range(i+n-1,i-1,-1)),tuple(range(i+n,i+2*n))])
    for j in range(n):
        k = (j+1)%n
        faces.append((i+j,i+k,i+n+k,i+n+j))


def drum(x,y,z,r,h,c,n=16,top=None):
    pole((x,y,z),(x,y,z+h),r,c,n,top)


# Waypoints follow the board's valley overlay at about 0.5 metres per pixel.
ridge = [(0,0,0),(12,-10,0),(31,-61,7),(89,-90,14),(117,-123,19),
         (162,-131,20),(200,-129,20),(222,-112,17),(228,-88,12),(244,-70,6),(258,-45,6)]
creek = [(0,0,0),(16,5,0),(49,20,-3),(98,47,-6),(134,52,-6),
         (196,42,-5),(222,32,-3),(248,-3,5),(254,-11,6),(262,-27,6)]
bridge = [(282,-28,6),(346,-28,6)]
ascent = [(346,-28,6),(360,-30,6),(367,-35,7),(388,-73,13),(401,-92,17),
          (437,-103,23),(465,-130,29),(490,-138,33),(500,-148,36),(510,-162,36),(526,-162,36)]
descent = [(550,-151,36),(558,-139,36),(563,-131,36),(578,-108,30),(586,-48,20),
           (612,-23,13),(620,0,10),(620,25,7),(620,65,7)]
routes = scene['routes']
routes['ridge'] = ridge + [(270,-46,6)]
routes['creek'] = creek + [(270,-46,6)]
routes['relays'] = [(270,-46,6),(270,-43,6),(280,-39,6),(289,-33,6),(289,-28,6)]
routes['bridge'] = [(289,-28,6)] + ascent + [(535,-162,36.08)]
routes['lab'] = [(535,-162,36.08),(540,-162,36.08),(550,-162,36.08),(550,-151,36)]
routes['freight'] = descent + [(629.5,65,7.1),(620,65,7.1)]
rock = (.115,.142,.158)
soil = (.068,.084,.052)
snow = (.53,.63,.68)
trail = (.24,.185,.132)
pine = (.028,.088,.069)
steel = (.092,.123,.15)
dark = (.024,.04,.052)
silver = (.38,.46,.5)
rust = (.56,.132,.032)
amber = (.92,.45,.049)
water = (.045,.18,.215)
brass = (.31,.175,.083)
warm, cold, red = (1,.45,.094), (.19,.84,1), (1,.034,.011)
glints = []


def light(x,y,z,c=warm,power=1800,radius=8):
    scene['lights'].append((x,y,z,c,power,radius))


def sign(x,y,z,yaw,text,size=.56):
    scene['signs'].append((x,y,z,yaw,text,size))


# Distance field for one continuous collision surface. The river underpasses the bridge.
segments = []
for path, width in [(ridge,5.8),(creek,4.6),(ascent,5.5),(descent,5.5),
                    ([(0,0,0),(1,0,0)],17), ([(268,-70,6),(268,-27,6)],23),
                    ([(282,-60,6),(282,-28,6)],16), ([(340,-28,6),(352,-28,6)],11),
                    ([(512,-162,36),(551,-162,36)],24), ([(620,64,7),(620,66,7)],40)]:
    for (x,y,z),(u,v,w) in zip(path,path[1:]):
        segments.append((x,y,z,u-x,v-y,w-z,1/((u-x)**2+(v-y)**2),width,path is creek))


def field(x,y):
    dist = 10000
    for a,b,h,dx,dy,dz,inv,width,wet in segments:
        t = max(0,min(1,((x-a)*dx+(y-b)*dy)*inv))
        d = hypot(x-a-t*dx,y-b-t*dy)-width
        if d < dist:
            dist,base,stream = d,h+t*dz,wet
    return dist,base,stream


def ground(x,y):
    d,h,wet = field(x,y)
    ridge_height = 28+8*sin(x*.069+y*.04)+6*sin(y*.12)+3*cos(x*.31)
    h += min(1,max(0,(d-1)/19))**1.4 * ridge_height
    h += max(0,d-42)*.32
    if wet and 32<x<230 and 4<y<65:
        h -= 1.05 * max(0,1-abs(d-1)/2.5)
    if 296<=x<=334:
        h = max(-9,min(h,6-min(x-296,334-x)*2.4))
    return h,d,wet


def terrain():
    xs = range(-90,719,2)
    ys = range(-270,171,2)
    for y in ys:
        for x in xs:
            z,d,wet = ground(x,y)
            c = (trail if not wet else (.144,.13,.105)) if d < -1 else soil if d<5 else rock
            if d>3 and sin(x*.14)*sin(y*.17)+rand(-.3,.3)>.8:
                c = snow
            i = point((x,y,z), tint(c,rand(.64,1.21)))
            if x>xs.start and y>ys.start:
                j = i-len(xs)
                faces.extend([(j-1,j,i),(j-1,i,i-1)])
    export('SM_Valley',smooth=True)


def pine_tree():
    drum(0,0,-1.8,.45,23,(.096,.056,.035),10,.09)
    for layer in range(14):
        h = 4+layer*1.38
        for j in range(9):
            a = j*tau/9+layer*.75
            length = rand(.74,1.2)*(1-(layer/15)**1.5)*3.8
            u,v = cos(a),sin(a)
            i = len(verts)
            c = tint(pine,rand(.56,1.3))
            point((0,0,h+rand(1,2.9)), tint(c,.55))
            for k in range(7):
                b = (k-3)*.16
                r = length * (1-.122*abs(k-3)) * (1 if k%2 else .74)
                point((r*(u-v*b),r*(v+u*b),h-r*.24+rand(-.52,.4)),
                      snow if layer>6 and rand(0,1)>.87 else c)
                if k:
                    faces.append((i,i+k,i+k+1))
    export('SM_BlackFir')


def boulder(x,y,z,r):
    n = 7
    i = len(verts)
    c = tint(rock,rand(.54,1.26))
    for k in range(3):
        for j in range(n):
            t = j*tau/n
            a = r*rand(.72,1.16)*[.84,1,.6][k]
            point((x+a*cos(t), y+a*sin(t), z+r*([-.95,.24,.72][k]+rand(-.14,.14))),
                  snow if k==2 and rand(0,1)>.67 else c)
    for k in (i,i+n):
        for j in range(n):
            l = (j+1)%n
            faces.append((k+j,k+l,k+n+l,k+n+j))
    faces.append(tuple(range(i+n*2,i+n*3)))


def scatter():
    for x in range(-54,689,8):
        for y in range(-221,130,8):
            u,v = x+rand(-3,3),y+rand(-3,3)
            z,d,_ = ground(u,v)
            if 294<u<336 or d<.6 or d>51 or rand(0,1)>.77:
                continue
            scene['trees'].append((u,v,z-.6,rand(.68,1.48),rand(0,360)))
    for _ in range(3900):
        x,y = rand(-40,680), rand(-220,130)
        z,d,_ = ground(x,y)
        if -1.3<d<28 and not 296<x<334:
            boulder(x,y,z,rand(.32, min(7,2+d*.36)))
    for _ in range(85):
        x,y = rand(302,328), rand(-20,110)
        boulder(x,y,-4.5,rand(.6,3))
    export('SM_Outcrops')


if __name__ == '__main__':
    terrain()
    pine_tree()
    scatter()



def crate(x,y,z,w=2):
    box(x,y,z+.6,w,1.3,1.2,steel)
    for s in (-1,1):
        box(x+s*w*.36,y,z+.6,.12,1.39,1.25,amber)
    box(x,y,z+1.22,w+.06,1.34,.08,silver)


def board(x,y,z,yaw,text,c=amber,w=5):
    a = yaw*pi/180
    box(x,y,z+1.5,.16,.16,3,steel)
    box(x,y,z+2.65,.16,w,1.16,dark,a)
    box(x,y,z+3.26,.21,w,.11,c,a)
    sign(x+.11*cos(a),y+.11*sin(a),z+2.68,yaw,text,.49)


def mast(x,y,z,h=6,c=warm):
    drum(x,y,z,.24,.68,steel)
    drum(x,y,z+.6,.094,h-.6,silver)
    box(x,y,z+h,.53,.53,.23,dark)
    glints.append((x,y,z+h-.2,.46,.46,.18,c))
    light(x,y,z+h-.5,c,2300,10)


def hollow(retired_posts=None):
    for idx,y in enumerate((-7.5,-2.5,2.5,7.5)):
        scene['starts'].append((0,y,1.05))
        drum(-6,y,0,2,.45,dark,8)
        drum(-6,y,.45,1.69,3.4,rust,8,1.34)
        drum(-6,y,3.85,1.46,.46,steel,8,1.04)
        drum(-6,y,4.31,.81,.52,rust,8,.6)
        box(-4.52,y,1.76,.38,1.62,2.55,dark)
        for side in (-1,1):
            pole((-5.6,y+side*.9,3.8),(-4,y+side*1.58,.1),.16,steel)
        glints.append((-4.25,y,2.94,.19,1.47,.1,warm))
        light(-3.8,y,2.65,warm,540,4)
    board(14,-4.45,0,165,'< RIDGE   /   CACHE',amber,6.4)
    board(14,1.3,0,-162,'CREEK   >',cold,4.5)
    light(11,-2,4,warm,950,8)
    light(161,-132,23,warm,1200,9)
    for p in [(163,-135,20),(166,-135,20),(164,-133.4,20)]:
        crate(*p)
    board(165,-136,20,134,'SUPPLY  /  01')
    for path,c in [(ridge,amber),(creek,cold),(ascent,amber),(descent,cold)]:
        for (x,y,z),(u,v,w) in zip(path[1:],path[2:]):
            length = hypot(u-x,v-y)
            for j in range(0,int(length),18):
                px,py = x+((u-x)*j+(v-y)*3.55)/length,y+((v-y)*j-(u-x)*3.55)/length
                pz = ground(px,py)[0]
                if retired_posts is not None:
                    retired_posts.append((px,py,pz))
                    continue
                drum(px,py,pz-1,.085,2.3,dark,6)
                glints.append((px,py,pz+1.2,.2,.2,.18,c))
    export('SM_HollowAndTrails')


def streams():
    box(315,-52,-4.4,38,440,.5,water)
    for (x,y,z),(u,v,w) in zip(creek[2:6],creek[3:7]):
        a = atan2(v-y,u-x)
        for j in range(int(hypot(u-x,v-y))):
            t = j/hypot(u-x,v-y)
            px,py = x+(u-x)*t-5.6*sin(a),y+(v-y)*t+5.6*cos(a)
            box(px,py,z+(w-z)*t-.29,1.25,3,.25,tint(water,rand(.85,1.1)),a)
    export('SM_River',False)


def relay(x,y,key):
    box(x,y,7.35,1.2,1.5,2.7,steel)
    box(x,y,8.76,1.44,1.8,.19,amber)
    box(x-.62,y,7.48,.1,1.24,.96,dark)
    glints.append((x-.7,y,7.81,.12,.93,.11,warm))
    sign(x-.7,y,7.38,180,key[-1],.53)
    scene['markers'][key] = (x-.92,y,7.28)
    light(x-1.4,y,8.25)


def fixed_span():
    box(315,-28,5.49,46,9,1.04,steel)
    for x in range(296,335,9):
        box(x,-28,-1,2.8,8.5,13,rock)
        for y in (-32,-24):
            mast(x,y,6,4.7)
    for y in (-32.35,-23.65):
        box(315,y,6.29,46,.38,.56,dark)
        for z in (6.8,7.36):
            box(315,y,z,46,.12,.12,amber)
        for x in range(292,339,2):
            box(x,y,6.7,.12,.12,1.45,amber)
    for x in range(293,338,3):
        for y in (-31.42,-24.58):
            box(x,y,6.025,1.6,.17,.02,amber)


def mill(span=fixed_span, cabinets=((272,-46),(291,-33)), *, open_gates=False, frontier=False, collision=False):
    # Turbine hall faces south across the spillway and the bridge.
    box(295,-67,7,44,23,9,steel)
    box(295,-67,15.3,43,23,8,dark)
    for x in range(274,318,3):
        box(x,-55.3,15.4,.26,.35,8.3,silver)
        for z in (13,15,17):
            glints.append((x+1,-55.48,z,1.66,.12,1.48,tint(warm,rand(.025,.26))))
    for j in range(22):
        a = (j+.5)*pi/22
        x,z = 295+22*cos(a),18+8*sin(a)
        pole((x,-80,z),(x,-54,z),1.59,steel,8)
    for r,d,c in [(6,-54,dark),(5.6,-53,silver),(5.04,-52,steel),(4.4,-51,dark),(1.45,-50,rust)]:
        pole((295,-55,13.5),(295,d,13.5),r,c,36)
    for j in range(12):
        a = j*pi/6
        pole((295,-50.8,13.5),(295+4.54*cos(a),-50.8,13.5+4.54*sin(a)),.29,brass)
    for x in (300,306,312,318,324,330):
        box(x,-49,1.5,1.74,14,17,rock)
        if x<330 and not open_gates:
            box(x+3,-48,2,4.3,10,12,water)
            box(x+3,-42.7,1.6,4.2,.85,12,tint(water,1.8))
    for x in (276,314):
        drum(x,-71,16,1.8,18,steel)
        for z in (27,30,33):
            drum(x,-71,z,1.86,.8,rust)
        glints.append((x,-71,34,.4,.4,.6,red))
    for x,y in [(255,-62),(278,-21),(260,-54),(350,-38)]:
        if frontier or collision:
            if x in (260,350):
                continue
            if x == 255:
                # Clear both panels and the hanging cable at the end of the ridge.
                x = 259.2
        for i in range(4):
            for j in range(4-i):
                h = 6.48+i*.84
                a = y+j+i*.5
                pole((x-4,a,h),(x+4,a,h),.49,brass)
                pole((x-4.03,a,h),(x-4,a,h),.39,trail)
    for y in (-65,-50):
        box(263,y,13,.65,.65,14,amber)
    box(263,-57,20,1.3,21,1,amber)
    box(263,-57,18,2.5,3,2.6,steel)
    board(268,-34,6,180,'SPILLWAY   /   02',amber,6)
    if not frontier:
        relay(*cabinets[0],'Relay_A')
        relay(*cabinets[1],'Relay_B')
    for x,y in [(263,-42),(276,-37),(288,-45),(352,-23)]:
        crate(x,y,6)
    for x in (295,335):
        for y in (-44,-12):
            box(x,y,6.85,.34,23,1.8,steel)
            box(x,y,7.77,.38,23,.12,amber)
    span()
    board(349,-32,6,175,'STATION   09   >')
    for x,y in [(268,-48),(287,-39),(278,-51),(339,-31)]:
        mast(x,y,6)
    if collision:
        # Two saw houses, narrower roller beds and the logger on the east bank.
        for x in (257.6,261.6):
            box(x,-53.64,6.75,3.19,2.37,1.5,steel)
            box(x,-51.72,6.33,1.52,1.52,.66,steel)
        box(350,-36.5,7.53,6.98,3.81,3.1,steel,-.105)
        export('SM_MillCollider')
    else:
        export('SM_SpillwayMill',bevel=.018 if frontier else 0)


if __name__ == '__main__':
    hollow()
    streams()
    mill()


def lab(*, frontier=False):
    box(537,-162,35.57,36,23,1,steel)
    box(537,-162,43,36,23,.7,steel)
    for x,y,w,d in [(537,-173,36,.7),(554.5,-162,.8,22),
                    (519.5,-168.5,.8,9),(519.5,-155.5,.8,9),
                    (533.5,-151,29,.8),(553.5,-151,3,.8)]:
        box(x,y,39.2,w,d,6.8,silver)
        for z in (37,41.5):
            box(x,y,z,w+.14,d+.14,.54,dark)
    for x in (520,528,536,544,553):
        for y in (-172,-152):
            box(x,y,39.5,.55,.66,7,steel)
        box(x,-162,42.4,.6,21,.69,dark)
        for y in (-156,-168):
            glints.append((x,y,41.97,.28,5,.12,cold))
            light(x,y,41.65,cold,2200,9)
    for y in (-164.22,-159.78):
        box(519,y,38.6,1.5,.49,5.2,rust)
        glints.append((518.2,y,38.6,.11,.28,4.45,warm))
    box(519,-162,41.4,1.5,5.5,2.4,dark)
    sign(518.21,-162,41.4,180,'STATION    09',.81)
    sign(518.96,-168.1,39.5,180,'09',3)
    sign(549.94,-151.62,40.67,-90,'EXIT   /   PAD',.63)
    box(550,-151,41.15,4.5,.86,3,dark)
    for x in (547.7,552.3):
        glints.append((x,-151.57,38.23,.22,.19,4.3,cold))
    for y in (-169,-155):
        for x in (527,533,539,545):
            drum(x,y,36,1.49,.55,dark)
            if not frontier:
                drum(x,y,36.55,1.33,3.83,water)
                drum(x,y,40.38,1.48,.42,silver)
                glints.append((x,y,40,2.9,2.9,.12,tint(cold,.35)))
        if not frontier:
            for x in (529,545):
                crate(x,y+(-3 if y==-155 else 3),36.08,3.4)
    drum(539,-164,36,1.3,1.12,dark)
    drum(539,-164,37.12,1.42,.16,silver)
    if not frontier:
        box(539,-164,37.56,1.2,.72,.54,rust)
        glints.append((539,-164,37.75,1.26,.8,.12,cold))
    drum(539,-164,41.1,1.7,.76,steel)
    glints.append((539,-164,41,2.14,2.14,.16,cold))
    light(539,-164,39.8,cold,3400)
    light(550,-153,39,cold)
    light(523,-162,39,red,900)
    scene['markers']['ArchiveCore'] = (539,-164,37.94)
    for x in (525,544):
        box(x,-167,45,9,9,3,silver)
        for y in range(-170,-163):
            box(x,y,46.6,7,.55,.28,dark)
    mast(512,-168,36,8)
    mast(512,-156,36,8)
    drum(545,-167,46,1,15,dark,8,.35)
    for h in (48,53,58):
        drum(545,-167,h,.94,1,rust)
    glints.append((545,-167,61,.7,.7,1,red))
    board(554,-142,36,-100,'FREIGHT   >',cold)
    export('SM_Station09',bevel=.018 if frontier else 0)


def pad(*, frontier=False):
    drum(620,65,6.25,31,.84,steel,80)
    for r,c in [(15,silver),(29,amber)]:
        for j in range(80):
            a = j*tau/80
            x,y = 620+r*cos(a),65+r*sin(a)
            box(x,y,7.105,.44,r*.073,.026,c,a)
            if r==29 and j%4==0:
                glints.append((x,y,7.13,.42,.42,.05,warm))
    for j in range(16):
        a = j*tau/16
        x,y = 620+26*cos(a),65+26*sin(a)
        if j not in (0,4,8,12):
            box(x,y,7.77,1.2,5.8,1.34,rock,a)
            box(x,y,8.45,1.25,5.88,.11,amber,a)
        if j%4==2:
            mast(x,y,7,12,cold)
            box(x,y,18.43,3,1,1,steel,a)
            light(x,y,16,cold,14000,23)
    for x,y in [(602,65),(610,48),(630,83),(638,65)]:
        crate(x,y,7.1,3)
    for x in (617,623):
        box(x,65,7.11,.82,8,.023,silver)
    box(620,65,7.11,6,.86,.023,silver)
    drum(632,65,7,1.64,.65,dark,8)
    if not frontier:
        drum(632,65,7.65,.93,4.5,rust,8,.44)
        glints.append((632,65,12.43,.92,.92,1.6,red))
        for i in range(4):
            a = i*pi/2+.785
            pole((632+2.15*cos(a),65+2.15*sin(a),7.2),(632,65,11),.135,steel)
    light(632,65,12,red,4300)
    scene['markers'].update(Beacon=(630.9,65,8.15),Matriarch=(620,99,8.3),Shuttle=(620,65,7.22))
    board(626,35,7,-90,'FREIGHT   /   04',amber,6)
    export('SM_FreightPad',bevel=.012 if frontier else 0)


if __name__ == '__main__':
    lab()
    pad()
    for x,y,z,w,d,h,c in glints:
        box(x,y,z,w,d,h,c)
    export('SM_Beacons',False,glow=True)
    (OUT/'scene.json').write_text(json.dumps(scene,indent=2))
    print('Generated',len(scene['trees']),'fir transforms')




