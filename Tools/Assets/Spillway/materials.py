"""Shared periodic texture, advected in flight time along the drop or radially out from the boil."""
import unreal as ue

edit=ue.MaterialEditingLibrary
assets=ue.EditorAssetLibrary
folder='/Game/Blackpine/Falls'
tools=ue.AssetToolsHelpers.get_asset_tools()


def setprops(obj,**props):
    for key,value in props.items():
        obj.set_editor_property(key,value)


class Material:
    def __init__(self,name):
        path=folder+'/M_'+name
        self.m=(ue.load_asset(path) if assets.does_asset_exist(path) else
                tools.create_asset('M_'+name,folder,ue.Material,ue.MaterialFactoryNew()))
        edit.delete_all_material_expressions(self.m)
        setprops(self.m,two_sided=True)
        self.y=0

    def node(self,kind,x,y,**props):
        n=edit.create_material_expression(self.m,getattr(ue,'MaterialExpression'+kind),x,y)
        setprops(n,**props)
        return n

    def shader(self,desc,size,code,**inputs):
        pins=[]
        for name in inputs:
            pin=ue.CustomInput()
            setprops(pin,input_name=name)
            pins.append(pin)
        x=-1220 if 'Tex' in inputs else -650
        n=self.node('Custom',x,self.y,description=desc,code=code,inputs=pins,
                    output_type=getattr(ue.CustomMaterialOutputType,'CMOT_FLOAT'+str(size)))
        self.y+=125+25*len(pins)
        for name,obj in inputs.items():
            assert edit.connect_material_expressions(obj,'',n,name),name
        return n

    def wire(self,k,val):
        assert edit.connect_material_property(val,'',getattr(ue.MaterialProperty,'MP_'+k)),k

    def save(self):
        errors=edit.recompile_material(self.m)
        assert not errors,list(errors)
        assert assets.save_loaded_asset(self.m,False)
        return self.m


def build(name,tex):
    g=Material(name)
    uv=g.node('TextureCoordinate',-1940,-140)
    t=g.node('Time',-1940,30)
    mask=g.node('VertexColor',-1940,180)
    sample=g.node('TextureObject',-1940,510,texture=tex,sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
    args=dict(Tex=sample,U=uv,T=t,K=mask)
    if name=='Weirs':
        f=g.shader('Rain and mineral tracks',3,"""
float3 a=Texture2DSample(Tex,TexSampler,U*float2(1.7,.24)).rgb;
float3 b=Texture2DSample(Tex,TexSampler,U*4.9).rgb;
return float3(saturate(.38*a.r+.46*a.g+b.r*.23),b.g-.5,b.r-.5);""",**args)
        g.wire('BASE_COLOR',g.shader('Waterlogged steel',3,
               'return lerp(float3(.009,.016,.022),float3(.145,.103,.074),K.r*F.r);',K=mask,F=f))
        g.wire('NORMAL',g.shader('Pitting',3,'return normalize(float3(F.gb*.38,1));',F=f))
        g.wire('ROUGHNESS',g.shader('Wet gloss',1,'return .095+.26*F.r;',F=f))
        g.wire('METALLIC',g.node('Constant',-295,710,r=.53))
        g.wire('EMISSIVE_COLOR',g.shader('Reflected night',3,
               'return float3(.008,.016,.022)*K.r*(.4+F.r);',K=mask,F=f))
        return g.save()

    core=name=='Chutes'
    if core:
        setprops(g.m,blend_mode=ue.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.34)
    else:
        setprops(g.m,blend_mode=ue.BlendMode.BLEND_TRANSLUCENT)
    if name in ('Chutes','Lace'):
        # UV.y tracks time since the lip. Its gradient tightens at the crest and lengthens in freefall.
        f=g.shader('Accelerating aerated flow',4,"""
float2 p=float2(U.x,U.y-T*.52);
float3 warp=Texture2DSample(Tex,TexSampler,p*float2(.61,.56)+float2(.015*T,.05*T)).rgb;
float2 a=p+float2((warp.g-.5)*.064,(warp.r-.5)*.055);
float3 broad=Texture2DSample(Tex,TexSampler,a*float2(1.38,.68)).rgb;
float3 fine=Texture2DSample(Tex,TexSampler,(p+float2(.014*warp.r,.044*warp.g))*float2(4.3,1.43)+float2(.0,-.058*T)).rgb;
float3 fleck=Texture2DSample(Tex,TexSampler,a*float2(2.3,3.55)+float2(.043*T,.39*T)).rgb;
float3 spray=Texture2DSample(Tex,TexSampler,p*float2(3.1,8.5)+warp.gr*.18+float2(.023*T,.18*T)).rgb;
float shear=saturate(1.-K.r);
float lip=exp(-pow(abs(K.g-.044)*14.,2.))*smoothstep(.001,.02,K.g);
float froth=.48*broad.r+.22*warp.g+.18*fine.g+.13*fleck.r+.105*fleck.b;
froth+=.24*shear+.135*K.g+.135*lip-.125+.07*(1.-K.b);
froth+=(spray.g-.45)*(.11+.36*K.g)+spray.b*(.055+.16*K.g);
float broken=.55*broad.g+.26*fine.r+.19*warp.r;
float strength=K.r-.49*shear+.84*(broken-.5)-K.g*(.32+.66*(1.-K.b))+.12+.41*K.g*(spray.g-.54);
return float4(saturate(froth),broad.r+.44*fine.g-.72,warp.g+.56*fleck.r-.78,strength);""",**args)
        if core:
            g.wire('OPACITY_MASK',g.shader('Undercut and thinning edges',1,'return F.a;',F=f))
            g.wire('NORMAL',g.shader('Water facets',3,'return normalize(float3(F.g*1.14,F.b*.91,1));',F=f))
            g.wire('ROUGHNESS',g.shader('Slick crests',1,'return .072+.34*smoothstep(.37,.82,F.r);',F=f))
            g.wire('SPECULAR',g.node('Constant',-270,800,r=.64))
            g.wire('BASE_COLOR',g.shader('Body colour',3,
                   'return lerp(float3(.008,.034,.042),float3(.48,.61,.63),smoothstep(.33,.845,F.r));',F=f))
            g.wire('EMISSIVE_COLOR',g.shader('Sky streaks',3,"""
float crest=smoothstep(.32,.89,F.r);
float high=pow(saturate(.7*F.g+.48*F.b+.48),6.);
float skim=pow(1.-saturate(abs(V.y+F.g*.56+F.b*.18)),4.);
return float3(.009,.033,.05)+float3(.20,.32,.395)*crest*crest+float3(.24,.40,.52)*(high*.57+skim*.19);
""",F=f,V=g.node('CameraVectorWS',-1220,1010)))
        else:
            g.wire('OPACITY',g.shader('Strands separating',1,
                'return K.r*.81*smoothstep(.33,.86,F.r+.16*F.g)*smoothstep(-.47,.40,F.a);',F=f,K=mask))
            g.wire('BASE_COLOR',g.node('Constant3Vector',-340,515,constant=ue.LinearColor(.52,.66,.71,1)))
            g.wire('EMISSIVE_COLOR',g.shader('Silver lining',3,
                'return float3(.34,.48,.57)*(.18+.96*F.r*F.r);',F=f))
        g.wire('WORLD_POSITION_OFFSET',g.shader('Roll and lateral eddies',3,"""
float q=(U.y-T*.52)*19.;
float v=sin(q+U.x*6.)+sin(q*1.73+U.x*27.)*.46;
float w=sin(q*1.32+U.x*37.+v);
return float3(v*5.*K.g,(v*7.+w*4.)*K.g,(v+w)*2.6*(1.-K.g));""",U=uv,K=mask,T=t))
    elif name=='Boil':
        f=g.shader('Rolling hydraulic jump',3,"""
float2 p=float2(U.x,U.y-T*.244);
float3 a=Texture2DSample(Tex,TexSampler,p).rgb;
float3 b=Texture2DSample(Tex,TexSampler,p*float2(3.,2.9)+.081*a.rg+float2(.061,.20)*T).rgb;
float3 c=Texture2DSample(Tex,TexSampler,p*float2(7.,4.6)-.046*b.rg+float2(-.13,.45)*T).rgb;
float f=.45*a.g+.24*b.r+.18*c.g+.26*b.b+.15*c.b+.31*K.g;
return float3(f,a.r,b.g);""",**args)
        g.wire('BASE_COLOR',g.node('Constant3Vector',-250,560,constant=ue.LinearColor(.53,.68,.73,1)))
        g.wire('EMISSIVE_COLOR',g.shader('Boiling foam',3,
               'return float3(.42,.65,.82)*smoothstep(.23,1.,F.r+.12*F.b);',F=f))
        g.wire('OPACITY',g.shader('Floating cells',1,
               'return K.r*K.b*smoothstep(.39,.88,F.r+(K.r-.6)*.47);',K=mask,F=f))
        g.wire('WORLD_POSITION_OFFSET',g.shader('Impact surge',3,"""
float v=sin(U.y*19.-T*6.+sin(U.x*6.283))*sin(U.x*18.85+T*2.5);
return float3(0,0,K.r*(4.+K.g*18.)*v);""",U=uv,K=mask,T=t))
    elif name=='Spindrift':
        f=g.shader('Wind shear and rolling spray',1,"""
float2 p=U*.49+K.rg*2.+float2(-.043,.087)*T;
float3 a=Texture2DSample(Tex,TexSampler,p).rgb;
float3 b=Texture2DSample(Tex,TexSampler,p*1.93+.11*a.rg+float2(.104,-.079)*T).rgb;
float d=length(U-.5)*2.;
return pow(saturate(1.-d*d),2.)*smoothstep(.16,.90,.66*a.g+.34*b.r)*K.b;""",**args)
        g.wire('BASE_COLOR',g.node('Constant3Vector',-320,460,constant=ue.LinearColor(.63,.73,.76,1)))
        g.wire('EMISSIVE_COLOR',g.node('Constant3Vector',-320,670,constant=ue.LinearColor(.225,.341,.434,1)))
        opacity=g.shader('Feathered mist',1,'return .78*F;',F=f)
        fade=g.node('DepthFade',-260,340,fade_distance_default=52.)
        assert edit.connect_material_expressions(opacity,'',fade,'Opacity')
        g.wire('OPACITY',fade)
        g.wire('WORLD_POSITION_OFFSET',g.shader('Gusts',3,"""
float q=T*1.35+K.r*12.;
return float3(29.*sin(q),17.*cos(q*.68),21.*sin(q*1.17));""",K=mask,T=t))
    else:
        g.wire('BASE_COLOR',g.node('Constant3Vector',-270,500,constant=ue.LinearColor(.63,.75,.78,1)))
        g.wire('EMISSIVE_COLOR',g.node('Constant3Vector',-270,690,constant=ue.LinearColor(.69,.94,1.17,1)))
        g.wire('OPACITY',g.shader('Spray feather',1,"""
float q=frac(T/(.48+.82*K.b)+K.r);
return .81*saturate(1.-4.*dot(U-.5,U-.5))*smoothstep(0.,.08,q)*(1.-smoothstep(.74,1.,q));""",U=uv,T=t,K=mask))
        g.wire('WORLD_POSITION_OFFSET',g.shader('Ballistic spray in centimetres',3,"""
float duration=.48+.82*K.b;
float t=frac(T/duration+K.r)*duration;
float theta=(K.g-.5)*4.2;
return float3(185.*sin(theta)*t,212.*cos(theta)*t,490.5*t*(duration-t));""",K=mask,T=t))
    return g.save()
