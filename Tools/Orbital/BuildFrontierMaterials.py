"""Build Orbital's self-contained UE 5.9 material graphs. Run with -run=pythonscript."""
import unreal as ue

folder = "/Game/Orbital/Art"
edit = ue.MaterialEditingLibrary
assets = ue.EditorAssetLibrary


class Graph:
    def __init__(self, name, additive=False, lit=False):
        path = f"{folder}/M_Orbit{name}"
        self.mat = (assets.load_asset(path) if assets.does_asset_exist(path) else
                    ue.AssetToolsHelpers.get_asset_tools().create_asset(
                        f"M_Orbit{name}", folder, ue.Material, ue.MaterialFactoryNew()))
        edit.delete_all_material_expressions(self.mat)
        self.mat.set_editor_property("two_sided", True)
        self.mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_DEFAULT_LIT if lit else
                                     ue.MaterialShadingModel.MSM_UNLIT)
        if additive:
            self.mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_ADDITIVE)
            self.feed("OPACITY", self.node("Constant", -400, 340, r=1.0))

    def node(self, kind, x, y, **attrs):
        n = edit.create_material_expression(self.mat, getattr(ue, "MaterialExpression" + kind), x, y)
        for key, value in attrs.items():
            n.set_editor_property(key, value)
        return n

    def code(self, name, code, width=3, y=0, **inputs):
        pins = []
        for label in inputs:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name", label)
            pins.append(pin)
        n = self.node("Custom", -400, y, description=name, inputs=pins, preamble=NOISE,
                      output_type=getattr(ue.CustomMaterialOutputType, f"CMOT_FLOAT{width}"), code=code)
        for label, source in inputs.items():
            assert edit.connect_material_expressions(source, "", n, label), label
        return n

    def local(self):
        space = ue.MaterialPositionTransformSource
        pos = self.node("WorldPosition", -1290, -140)
        local = self.node("TransformPosition", -980, -140,
                          transform_source_type=space.TRANSFORMPOSSOURCE_WORLD,
                          transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
        assert edit.connect_material_expressions(pos, "", local, "")
        return local

    def feed(self, key, source):
        assert edit.connect_material_property(source, "", getattr(ue.MaterialProperty, "MP_" + key)), key

    def save(self, result, channel="EMISSIVE_COLOR"):
        self.feed(channel, result)
        errors = edit.recompile_material(self.mat)
        assert not errors, list(errors)
        assert assets.save_loaded_asset(self.mat, only_if_is_dirty=False)


# Hash isolated lattice corners and interpolate with a cubic kernel. Use cm in the scene,
# normalized object space in the effects. A single scalar clock drives the projection layers.
NOISE = """
#ifndef DREY_ORBIT_NOISE
#define DREY_ORBIT_NOISE
float orbitHash(float2 p)
{
    float3 h = frac(p.xyx * float3(.1031, .1030, .0973));
    h += dot(h, h.yzx + 33.33);
    return frac((h.x + h.y) * h.z);
}
float orbitField(float2 p)
{
    float2 g = floor(p), f = frac(p);
    f = f*f*(3.0 - 2.0*f);
    return lerp(lerp(orbitHash(g), orbitHash(g + float2(1,0)), f.x),
                lerp(orbitHash(g + float2(0,1)), orbitHash(g + 1), f.x), f.y);
}
float orbitMist(float2 p)
{
    float v = 0, w = .53;
    [unroll] for (int i = 0; i < 5; ++i)
    {
        v += w * orbitField(p);
        p = mul(float2x2(1.65, 1.21, -1.21, 1.65), p) + 18.42;
        w *= .5;
    }
    return v;
}
float orbitStars(float2 p, float threshold)
{
    float2 cell = floor(p);
    float id = orbitHash(cell);
    float2 centre = .2 + .6 * float2(orbitHash(cell + 1), orbitHash(cell - 1));
    float2 delta = frac(p) - centre;
    return step(threshold, id) * exp2(-dot(delta,delta) * 190);
}
#endif
"""

# Analytic ray/sphere intersection keeps the curvature and thin atmosphere smooth at 4K.
HORIZON = """
float3 d = normalize(-V);
float2 sky = d.yz / max(.05, d.x);
float3 c = float3(1.95, .45, -2.0);
float b = dot(d,c), det = b*b - dot(c,c) + 2.4*2.4;
float3 blue = float3(.18,.64,1.0);
float3 stars = float3(.004,.012,.021) + blue*(.03*orbitMist(sky*8) +
               1.9*orbitStars(sky*164,.942) + .36*orbitStars(sky*269,.88));
float3 glow = blue * (exp(-abs(det)*15)*.46 + exp(-abs(det)*64)*1.55);
if (det < 0) return stars + glow;
float3 n = (d*(b - sqrt(det)) - c) / 2.4;
float2 x = float2(n.y, n.x) * 19 + float2(T*.0018, 0);
float land = orbitMist(x * 2.05);
float ridges = 1 - 2 * abs(orbitMist(x*9 + land) - .5);
float3 soil = lerp(float3(.007,.04,.067), float3(.025,.102,.111),smoothstep(.35,.6,land));
soil += float3(.27,.48,.61) * smoothstep(.97,1.32,land + .66*ridges);
float2 wind = x*float2(.98,1.9) + float2(T*.006,-T*.001);
float cloud = orbitMist(wind*2 + 2*orbitMist(wind));
float3 ground = lerp(soil, float3(.45,.68,.79)*cloud, smoothstep(.50,.78,cloud));
return lerp(ground, float3(.68,1.35,1.75),exp(-sqrt(det)*5.0)) + glow;
"""

GALAXY = """
float2 p = L.xy * .02;
float r = max(.0001,length(p));
float a = atan2(p.y,p.x) - .025*T;
float2 xy = float2(cos(a),sin(a))*r;
float azimuth = a - 3.85*log(r+.19) + .28*orbitMist(xy*11);
float2 arm = r * float2(cos(azimuth),sin(azimuth));
float lanes = pow(.5 + .5*cos(4*azimuth + 1.4*orbitMist(arm*9)), 3);
float dust = orbitMist(arm*16) * orbitMist(xy*52 + 2);
float clumps = (.085 + 1.26*lanes) * (.038 + 3.95*dust*dust);
float3 cold = float3(.19,.53,.89), warm = float3(1,.56,.23);
float3 hue = lerp(warm,cold,smoothstep(.21,.69,r));
float3 milky = hue * clumps * 1.34 + float3(1,.75,.43) * (3.8*exp(-r*10) + 10*exp(-r*34));
float flecks = orbitStars(xy*89,.72) + 2.2*orbitStars(xy*39,.85);
milky += flecks * (hue+float3(.37,.35,.19)) * (1+lanes*5);
return milky * (1 - smoothstep(.73,1,r));
"""

# Orbit paths are intersected in separate, independently tilted planes.
TRACK = """
float2 p = L.xy * .02;
float r = length(p);
float band = abs(r-.88);
float w = max(fwidth(r), .002);
float ring = 1-smoothstep(.0003, w, band);
float phase = atan2(p.y,p.x) + T*.073;
float node = 1-smoothstep(0,.019,length(float2(band,sin(phase*2.5)*.32)));
return float3(1,.53,.2) * (.004*ring/w + 5*node);
"""

MOON = """
float3 n = normalize(L);
float2 p = float2(atan2(n.y,n.x), n.z*1.92);
float land = orbitMist(6*p);
float3 base = lerp(float3(.02,.095,.14),float3(.72,1.12,1.29),smoothstep(.36,.68,land));
float light = saturate(dot(normalize(float3(-.4,.36,.85)),normalize(N)));
float rim = 1-saturate(dot(normalize(N),normalize(V)));
return base*(.09+1.5*light) + float3(1.8,.82,.21)*pow(rim,3);
"""

# The wake begins at the heat shield and breaks into turbulent filaments after the capsule.
WAKE = """
float2 p = float2(.5+.01*L.x,L.y*.02);
float flare = exp(-p.x * 11);
float2 drift = float2(p.x*3.4-T*2.6, p.y*3.9);
float gust = orbitMist(drift);
float y = abs(p.y+.36*(gust-.5)*p.x);
float envelope = .45*sqrt(saturate(p.x*27)) + p.x*.23;
float edge = abs(y-envelope);
float shock = exp(-edge*64) * (.22+14*flare)*(.51+gust);
float heat = smoothstep(.31,.71,gust)*exp(-edge*10);
float3 plasma = float3(1.4,.245,.027)*(shock + 1.92*heat + .13*flare);
return (plasma + float3(.32,.41,.52)*gust*exp(-y*3)) *
       smoothstep(.0,.009,p.x)*(1-smoothstep(.42,1,p.x))*(1-smoothstep(.7,.95,y));
"""

VAPOUR = """
float2 p = L.xy*.02;
float2 wind = p*float2(5.4,2.9)-float2(T*.08,T*.13);
float curl = orbitMist(wind*.7);
float stream = orbitMist(wind+2.4*float2(curl,orbitMist(wind-12.1)));
float fade = saturate(1 - dot(p,p));
return float3(.109,.153,.186)*smoothstep(.34,.78,stream)*fade*fade;
"""

# Smoked enamel on interior panels. Joints, milled ledges, bolt heads and scuffs
# are measured in world centimetres to avoid stretching on the bulkhead braces.
HULL = """
float3 n = abs(normalize(cross(ddx(P),ddy(P))));
float2 uv = n.z >= max(n.x,n.y) ? P.xy : (n.x > n.y ? P.yz : P.xz);
float2 span = n.z > .7 ? float2(79,116) : float2(107,66);
float2 cell = uv/span;
float2 edge = (.5-abs(frac(cell)-.5))*span;
float gap = min(min(edge.x,edge.y),.70*(edge.x+edge.y)-1.7);
float lip = smoothstep(.34,1.18,gap)*(1-smoothstep(1.18,1.76,gap));
float stud = length(edge-float2(4.2,3.8));
float rivet = 1-smoothstep(.69,.94,stud);
float paint = orbitHash(floor(cell))*.28 + .75;
float wear = orbitField(uv*.21);
float abrasion = orbitField(uv*float2(1.6,.11))*wear;
float tread = 1;
if(n.z > .8 && edge.y < 12 && edge.y > 3)
    tread = .16 + .84*smoothstep(.06,.22,abs(frac(uv.x*.25)-.5));
float3 steel = float3(.018,.029,.034)*(paint+.24*abrasion);
steel *= smoothstep(.18,.64,gap)*tread;
steel += float3(.13,.15,.16)*(.5*rivet + lip*(.12+.43*wear));
return steel;
"""

SATIN = """
float2 p = float2(P.x+.73*P.z,P.y+.29*P.z);
float v = orbitField(p*.043) + .43*orbitField(p*float2(1,.036));
return .36+.17*v;
"""

g = Graph("Hull", lit=True)
pos = g.node("WorldPosition", -860, -100)
g.feed("METALLIC", g.node("Constant", -400, 310, r=.52))
g.feed("SPECULAR", g.node("Constant", -400, 465, r=.27))
g.feed("ROUGHNESS", g.code("Brushed enamel", SATIN, width=1, y=165, P=pos))
g.save(g.code("Bulkhead joints", HULL, P=pos), "BASE_COLOR")

g = Graph("Horizon")
g.save(g.code("High orbit", HORIZON, V=g.node("CameraVectorWS", -850, -60), T=g.node("Time", -850, 160)))
for label, shader in (("Galaxy", GALAXY), ("Track", TRACK), ("Wake", WAKE), ("Vapour", VAPOUR)):
    g = Graph(label, additive=True)
    g.save(g.code(label, shader, L=g.local(), T=g.node("Time", -850, 200)))
g = Graph("Moon")
g.save(g.code("Forest moon", MOON, L=g.local(), V=g.node("CameraVectorWS", -850, 140),
              N=g.node("PixelNormalWS", -850, 350)))

# Frame just the distant valley from the board. The pods, heat wakes, drifting cloud
# banks and pursuing camera are separate 3D elements in front of this far backdrop.
g = Graph("Valley")
pin = ue.CustomInput()
pin.set_editor_property("input_name", "L")
uv = g.node("Custom", -690, -100, description="Distant valley",
            inputs=[pin],
            code="return .54*float2(.5+.01*L.x,.5-.01*L.y) + float2(.45,.108);",
            output_type=ue.CustomMaterialOutputType.CMOT_FLOAT2)
tex = g.node("TextureSample", -450, -100, texture=assets.load_asset(f"{folder}/descent"))
assert edit.connect_material_expressions(g.local(), "", uv, "L")
assert edit.connect_material_expressions(uv, "", tex, "UVs")
g.save(tex)
ue.log("ORBITAL_MATERIALS_OK")
