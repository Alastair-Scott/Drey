"""UE 5.9 commandlet for the isolated Brood coat project only."""
from pathlib import Path
import hashlib, json, os, sys
import unreal as ue

tools=Path(__file__).resolve().parent
stage=Path(ue.Paths.project_dir()).resolve()
assert stage==tools.parents[3]/'Saved/Brood/BroodCoats01',stage
sys.path.insert(0,str(tools))
from palette import coat, forms, chroma, gold, epsilon, luma

edit=ue.MaterialEditingLibrary
mode=os.environ['BROOD_COATS']
baseline=json.loads((stage/'baseline.json').read_text())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def add_coat(mat,form,source,orm):
    red,matte,strength,response=coat[form]
    def node(kind,x,y,**props):
        n=edit.create_material_expression(mat,getattr(ue,'MaterialExpression'+kind),x,y)
        for key,value in props.items():
            n.set_editor_property(key,value)
        return n
    def wire(out,n,pin='',channel=''):
        assert edit.connect_material_expressions(out,channel,n,pin),(out,n,pin)
        return n
    def pair(kind,a,b,x,y):
        n=node(kind,x,y)
        wire(a,n,'A')
        return wire(b,n,'B')
    def smooth(a,limits,x,y,channel=''):
        return wire(a,node('SmoothStep',x,y,const_min=limits[0],const_max=limits[1]),'Value',channel)
    def guard(a,x,y):
        return wire(a,node('Max',x,y,const_b=epsilon),'A')
    def vec(values,x,y):
        return node('Constant3Vector',x,y,constant=ue.LinearColor(*values,1))

    # A perceptual hue proxy separates copper fur from red tissue even in dark strands.
    root=wire(source,node('SquareRoot',-2770,-1330))
    r,g,b=[wire(root,node('ComponentMask',-2560,-1500+i*165,r=i==0,g=i==1,b=i==2,a=False)) for i in range(3)]
    delta=pair('Subtract',r,b,-2340,-1450)
    hue=pair('Divide',pair('Subtract',g,b,-2340,-1190),guard(delta,-2110,-1370),-1880,-1230)
    sat=pair('Divide',delta,guard(r,-2340,-1650),-1850,-1580)
    warm=pair('Multiply',smooth(hue,red,-1640,-1270),
              wire(smooth(hue,gold,-1640,-1020),node('OneMinus',-1420,-1020)),-1200,-1190)
    mask=pair('Multiply',warm,smooth(sat,chroma,-1440,-1570),-980,-1360)
    mask=pair('Multiply',mask,smooth(orm,matte,-1200,-800,'G'),-760,-1190)
    weight=wire(mask,node('Multiply',-545,-1180,const_b=strength),'A')
    # Keep the original strand contrast and let a little russet show through.
    y=pair('DotProduct',source,vec(luma,-1260,-1950),-1030,-1780)
    grey=pair('Multiply',y,vec(response,-1030,-2020),-770,-1750)
    result=pair('LinearInterpolate',source,grey,-280,-1120)
    wire(weight,result,'Alpha')
    assert edit.connect_material_property(result,'',ue.MaterialProperty.MP_BASE_COLOR)
    edit.layout_material_expressions(mat)
    errors=edit.recompile_material(mat)
    assert not errors,list(errors)
    assert ue.EditorAssetLibrary.save_loaded_asset(mat,False)

report={}
for form in forms:
    base='/Game/Brood/'+form+'/'
    rel=f'Brood/{form}/M_{form}.uasset'
    filename=stage/'Content'/rel
    mat=ue.load_asset(base+'M_'+form)
    def prop(name):
        return edit.get_material_property_input_node(mat,getattr(ue.MaterialProperty,'MP_'+name))
    def inputs(n):
        return edit.get_inputs_for_material_expression(mat,n)
    color=prop('BASE_COLOR')
    orm=prop('ROUGHNESS')
    assert orm.get_editor_property('texture')==ue.load_asset(base+'T_'+form+'_ORM')
    assert prop('METALLIC') and mat.get_editor_property('used_with_skeletal_mesh')
    if form=='Mutant':
        assert mat.get_editor_property('blend_mode')==ue.BlendMode.BLEND_MASKED
        assert prop('OPACITY_MASK') and prop('EMISSIVE_COLOR')
        assert 'RevealCM' in [str(n) for n in edit.get_scalar_parameter_names(mat)]
    else:
        assert mat.get_editor_property('blend_mode')==ue.BlendMode.BLEND_OPAQUE
    if mode=='Write':
        if sha(filename)==baseline[rel]:
            assert isinstance(color,ue.MaterialExpressionMultiply)
            add_coat(mat,form,color,orm)
        color=prop('BASE_COLOR')
    assert isinstance(color,ue.MaterialExpressionLinearInterpolate)
    original,grey,weight=inputs(color)
    assert isinstance(original,ue.MaterialExpressionMultiply)
    assert inputs(original)[0].get_editor_property('texture')==ue.load_asset(base+'T_'+form+'_Color')
    assert abs(weight.get_editor_property('const_b')-coat[form][2])<1e-5
    assert inputs(inputs(inputs(weight)[0])[1])[2]==orm
    assert inputs(inputs(grey)[0])[0]==original
    if mode=='Check':
        # Recompile only in memory on the fresh load, checking the active RHI.
        errors=edit.recompile_material(mat)
        assert not errors,list(errors)
        stats=edit.get_statistics(mat)
        ue.log(f'COATS {form} shader {stats}')
        roughness_mask=inputs(inputs(weight)[0])[1]
        assert edit.get_input_node_output_names_for_material_expression(roughness_mask)[2]=='G'
    mesh=ue.load_asset(base+f'SK_{form}/SkeletalMeshes/SK_{form}')
    assert mesh.get_editor_property('materials')[0].get_editor_property('material_interface')==mat
    report[rel]=sha(filename)
    assert report[rel]!=baseline[rel]
    ue.log(f'COATS {form} {mode} {edit.get_num_material_expressions(mat)} expressions {report[rel]}')
(stage/(mode+'.json')).write_text(json.dumps(report,indent=2))
ue.log('COATS DONE '+mode)
