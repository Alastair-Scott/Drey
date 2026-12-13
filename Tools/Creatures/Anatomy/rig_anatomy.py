"""Skin the rebuilt anatomy and derive matched normal/mutant mutation topology."""
from pathlib import Path
import sys, math, json
import bpy, numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];DEST=ROOT/'Assets/Creatures/NibblerAnatomy'
sys.path.insert(0,str(HERE));import surface_finish as finish
sys.path.insert(0,str(HERE.parent/'Refined'));import geometry as geo, animate, groom


def definition(mutant):
    d={'root':((0,0,0),(0,0,.04),None)}
    if mutant:
        centers=[(0,.33,.50),(0,.12,.515),(0,-.12,.56),(0,-.43,.635),(0,-.55,.665),(0,-.897,.657)]
        jaw=[(0,-.67,.633),(0,-.844,.492)]
        tail=[(0,.425,.47),(0,.58,.52),(0,.73,.72),(0,.83,.96),(0,.99,1.20),(0,1.20,1.31),(0,1.40,1.22),(0,1.48,1.04),(0,1.44,.88)]
    else:
        centers=[(0,.105,.15),(0,.035,.16),(0,-.055,.177),(0,-.128,.192),(0,-.165,.208),(0,-.266,.188)]
        jaw=[(0,-.186,.192),(0,-.261,.187)]
        tail=[(0,.13,.16),(0,.185,.17),(0,.235,.23),(0,.27,.30),(0,.31,.37),(0,.38,.41),(0,.44,.38),(0,.465,.325),(0,.452,.275)]
    for i,name in enumerate(['pelvis','spine','chest','neck','head']):d[name]=(centers[i],centers[i+1],'root' if i==0 else ['pelvis','spine','chest','neck'][i-1])
    d['jaw']=(*jaw,'head')
    for i in range(8):d[f'tail_{i+1:02d}']=(tail[i],tail[i+1],'pelvis' if i==0 else f'tail_{i:02d}')
    for sign,side in [(1,'L'),(-1,'R')]:
        chains={'front':[(sign*.128,-.295,.535),(sign*.18,-.305,.285),(sign*.185,-.41,.065),(sign*.185,-.515,.025)],'hind':[(sign*.113,.335,.50),(sign*.19,.16,.275),(sign*.19,.43,.135),(sign*.18,.20,.025)],'aux':[(sign*.145,-.265,.535),(sign*.295,-.32,.415),(sign*.34,-.50,.428),(sign*.32,-.75,.105)]} if mutant else {'front':[(sign*.043,-.115,.173),(sign*.050,-.124,.089),(sign*.052,-.151,.028),(sign*.053,-.188,.011)],'hind':[(sign*.049,.084,.15),(sign*.071,.029,.079),(sign*.067,.127,.038),(sign*.062,.060,.011)],'aux':[(sign*.035,-.075,.176),(sign*.037,-.066,.171),(sign*.038,-.075,.166),(sign*.036,-.083,.165)]}
        for chain,points in chains.items():
            names=['upper','lower','blade' if chain=='aux' else 'paw']
            for i,name in enumerate(names):d[f'{chain}_{name}.{side}']=(points[i],points[i+1],('pelvis' if chain=='hind' else 'chest') if i==0 else f'{chain}_{names[i-1]}.{side}')
        ear=(sign*.057,-.60,.741) if mutant else (sign*.026,-.164,.232)
        tip=(sign*.083,-.535,.908) if mutant else (sign*.037,-.144,.292)
        d['ear.'+side]=(ear,tip,'head')
    return d


def coords(vertices):
    a=np.empty(len(vertices)*3,dtype=np.float32);vertices.foreach_get('co',a);return a.reshape(-1,3)


def distances(points,a,b):
    a=np.asarray(a);b=np.asarray(b);axis=b-a;t=np.clip((points-a)@axis/np.dot(axis,axis),0,1)
    return np.linalg.norm(points-a-t[:,None]*axis,axis=1)


def weights(points,definitions,forced=None):
    names=list(definitions);w=np.zeros((len(points),len(names)),dtype=np.float32);lookup={n:i for i,n in enumerate(names)}
    if forced:
        w[:,lookup[forced]]=1;return w
    candidates=[n for n in names if n in {'pelvis','spine','chest','neck'} or n.startswith(('front_','hind_','aux_'))]
    scores=[]
    for name in candidates:
        a,b,_=definitions[name];dist=distances(points,a,b)
        if name.startswith('aux_'):dist+=np.maximum(0,.18-np.abs(points[:,0]))*4
        scores.append(dist)
    d=np.asarray(scores).T;closest=np.argpartition(d,2,axis=1)[:,:3];values=np.take_along_axis(d,closest,axis=1);value=1/(values+.018)**4;value/=value.sum(axis=1)[:,None]
    for j,name in enumerate(candidates):w[:,lookup[name]]=np.sum(np.where(closest==j,value,0),axis=1)
    # Cranial and mandibular territories are separated by the actual open oral cavity.
    head=(points[:,1]<-.46)&(points[:,2]>.42)&(np.abs(points[:,0])<.14)
    cranial=np.clip((-.46-points[:,1])/.13,0,1);cranial=cranial*cranial*(3-2*cranial);cranial*=head
    w*=1-cranial[:,None];w[:,lookup['head']]+=cranial
    original_y=-.60+(points[:,1]+.60)/.86
    floor=np.interp(original_y,[-.955,-.925,-.875,-.815,-.752,-.705,-.661],[.508,.507,.516,.551,.588,.616,.633])
    jaw=np.clip((floor+.014-points[:,2])/.028,0,1);jaw=jaw*jaw*(3-2*jaw);jaw*=np.clip((-.645-original_y)/.067,0,1);jaw*=head
    w[head]*=(1-jaw[head,None]);w[head,lookup['jaw']]+=jaw[head]
    for sign,side in [(1,'L'),(-1,'R')]:
        mask=head&(points[:,0]*sign>0)&(points[:,2]>.75)&(points[:,1]>-.65)
        strength=np.clip((points[:,2]-.75)/.035,0,1);strength=strength*strength*(3-2*strength)
        w[mask]*=(1-strength[mask,None]);w[mask,lookup['ear.'+side]]+=strength[mask]
    tail=points[:,1]>.505
    if tail.any():
        tn=[f'tail_{i+1:02d}' for i in range(8)];td=np.asarray([distances(points[tail],*definitions[n][:2]) for n in tn]).T
        ix=np.argpartition(td,1,axis=1)[:,:2];val=1/(np.take_along_axis(td,ix,axis=1)+.014)**4;val/=val.sum(axis=1)[:,None];w[tail]=0
        indices=np.flatnonzero(tail)
        for i,n in enumerate(tn):w[indices,lookup[n]]=np.sum(np.where(ix==i,val,0),axis=1)
    w[w<.008]=0;w/=w.sum(axis=1)[:,None]
    return w


def mapping(base,mutant):
    transforms={}
    for name in mutant.data.bones.keys():
        m=mutant.data.bones[name];b=base.data.bones[name]
        width=.32
        if name.startswith('hind_'):width=.36
        elif name.startswith('tail_'):width=.31
        elif name.startswith('ear.'):width=.34
        elif name.startswith('aux_'):width=.014
        elif name=='head':width=.34
        elif name=='jaw':width=.26
        transforms[name]=b.matrix_local@Matrix.Diagonal((width,b.length/m.length,width,1))@m.matrix_local.inverted()
    return transforms


def map_points(p,w,names,transforms):
    result=np.zeros_like(p)
    for j,name in enumerate(names):
        mask=w[:,j]>.00001
        if not mask.any():continue
        m=np.asarray(transforms[name]);result[mask]+=((p[mask]@m[:3,:3].T)+m[:3,3])*w[mask,j,None]
    return result


def assign(obj,w,names):
    groups=[obj.vertex_groups.new(name=n) for n in names]
    for index,row in enumerate(w):
        for j in np.flatnonzero(row):groups[j].add([index],float(row[j]),'REPLACE')


def normal_material():
    mat=finish.shader('SOURCE_NormalCoat',(.16,.046,.012),.85);bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Specular IOR Level'].default_value=.19
    tex=finish.node(mat,'ShaderNodeTexImage');tex.image=bpy.data.images.load(str(finish.TEXTURES/'T_Undercoat_Source.png'));tex.projection='BOX';tex.projection_blend=.4
    xyz=finish.node(mat,'ShaderNodeTexCoord');scale=finish.node(mat,'ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=13;links=mat.node_tree.links;links.new(xyz.outputs['Object'],scale.inputs[0]);links.new(scale.outputs[0],tex.inputs['Vector'])
    attr=finish.node(mat,'ShaderNodeAttribute');attr.attribute_name='NormalCream';mix=finish.node(mat,'ShaderNodeMixRGB');mix.inputs[2].default_value=(.35,.27,.17,1);links.new(attr.outputs['Fac'],mix.inputs[0]);links.new(tex.outputs['Color'],mix.inputs[1]);links.new(mix.outputs[0],bs.inputs['Base Color'])
    return mat


def prepare_meshes(base_rig,mutant_rig):
    defs=definition(True);names=list(defs);transforms=mapping(base_rig,mutant_rig);objects=[]
    body=bpy.data.objects['Nibbler_Mutant_Continuous_Anatomy']
    bpy.context.view_layer.objects.active=body;mod=body.modifiers.new('Preserve form game topology','DECIMATE');mod.ratio=.30;bpy.ops.object.modifier_apply(modifier=mod.name)
    for obj in list(bpy.data.objects):
        if obj.type!='MESH' or obj.name.startswith(('STUDIO_','Tail_Fur_Envelope')):continue
        obj.hide_set(False);bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        p=coords(obj.data.vertices);forced=None
        if obj.name.startswith(('Eye','Amber iris','Black pupil','Nose','Eyelid','Orbital','Zygomatic','Overlapping','Maxillary')):forced='head'
        elif obj.name.startswith(('Lower tooth','Mandibular','Tongue')):forced='jaw'
        elif obj.name.startswith(('Scythe','Scythe proximal')):forced='aux_blade.'+('L' if p[:,0].mean()>0 else 'R')
        w=weights(p,defs,forced);normal=map_points(p,w,names,transforms)
        if obj==body:
            edges=np.asarray([tuple(e.vertices) for e in obj.data.edges],dtype=np.int32);degree=np.bincount(edges.ravel(),minlength=len(normal)).astype(np.float32)
            for _ in range(10):
                sums=np.zeros_like(normal);np.add.at(sums,edges[:,0],normal[edges[:,1]]);np.add.at(sums,edges[:,1],normal[edges[:,0]]);normal=.64*normal+.36*sums/np.maximum(degree[:,None],1)
        if obj.name.startswith(('Maxillary tooth','Lower tooth','Mandibular side tooth','Tongue')):
            center=normal.mean(axis=0);normal=center+(normal-center)*.1;normal[:,2]=np.minimum(normal[:,2],.190)
        mutant_only=obj.name.startswith(('Embedded','Scapular blade','Overlapping','Orbital brow','Zygomatic','Dorsal','Scythe'))
        if mutant_only:
            center=p.mean(axis=0);anchor=map_points(center[None,:],weights(center[None,:],defs,forced),names,transforms)[0]
            normal=anchor+(normal-anchor)*.001
        attr=obj.data.attributes.new('NormalRest','FLOAT_VECTOR','POINT');attr.data.foreach_set('vector',normal.ravel());assign(obj,w,names);objects.append(obj)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:obj.select_set(True)
    bpy.context.view_layer.objects.active=body;bpy.ops.object.join();body.name='SK_Nibbler_Transform'
    target=coords(body.data.vertices);normal=np.empty_like(target);body.data.attributes['NormalRest'].data.foreach_get('vector',normal.ravel())
    body.data.vertices.foreach_set('co',normal.ravel());body.shape_key_add(name='Basis');key=body.shape_key_add(name='Mutation');key.data.foreach_set('co',target.ravel())
    convulsion=body.shape_key_add(name='Convulsion');pulse=normal.copy();mask=np.exp(-((normal[:,1]+.01)/.12)**4);pulse[:,0]+=normal[:,0]*.065*mask;pulse[:,2]+=.004*mask;convulsion.data.foreach_set('co',pulse.ravel())
    body.data.attributes.remove(body.data.attributes['NormalRest'])
    # Shared UVs are created once and retained at both mutation endpoints.
    bpy.context.view_layer.objects.active=body;bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.1,island_margin=.008);bpy.ops.object.mode_set(mode='OBJECT')
    if body.data.uv_layers.active:body.data.uv_layers.active.name='UVMap'
    # Cream bib, belly and muzzle coordinates belong to the normal endpoint.
    values=[]
    for x,y,z in normal:
        bib=finish.smooth((.055-abs(x))/.025)*finish.smooth((-.05-y)/.09)*finish.smooth((.22-z)/.06)
        belly=finish.smooth((.060-abs(x))/.03)*finish.smooth((.15-z)/.04)
        muzzle=finish.smooth((-.238-y)/.025)*finish.smooth((.209-z)/.024)
        values.append(max(bib,belly,muzzle))
    attr=body.data.attributes.new('NormalCream','FLOAT','POINT');attr.data.foreach_set('value',np.asarray(values,dtype=np.float32))
    # Static meshes have their own rest skeletons, while the transition is driven by morphs.
    static=[]
    for state,rig,points in [('Base',base_rig,normal),('Mutant',mutant_rig,target)]:
        obj=body.copy();obj.data=body.data.copy();bpy.context.collection.objects.link(obj);obj.name='SK_Nibbler_'+state;obj.shape_key_clear();obj.data.vertices.foreach_set('co',points.ravel());obj.data.update()
        if state=='Base':obj.data.materials[0]=normal_material()
        mod=obj.modifiers.new('Anatomical skinning','ARMATURE');mod.object=rig;obj.parent=rig;static.append(obj)
    return body,static,transforms,names


def mutation_keys(obj):
    keys=obj.data.shape_keys;keys.animation_data_create()
    for frame,value in [(1,0),(9,0),(23,.12),(39,.48),(57,.88),(73,1)]:keys.key_blocks['Mutation'].value=value;keys.key_blocks['Mutation'].keyframe_insert('value',frame=frame)
    for frame,value in [(1,0),(9,0),(15,.55),(20,.1),(26,.9),(33,.08),(40,.4),(51,.15),(62,0),(73,0)]:keys.key_blocks['Convulsion'].value=value;keys.key_blocks['Convulsion'].keyframe_insert('value',frame=frame)
    keys.animation_data.action.name='A_Nibbler_Transformation_Morphs'
    for curve in animate._fcurves(keys.animation_data.action):
        for key in curve.keyframe_points:key.interpolation='LINEAR'


def render_static(base,mutant,transition):
    scene=bpy.context.scene;camera=scene.camera;prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='HIP';prefs.get_devices()
    for device in prefs.devices:device.use='7900 XTX' in device.name
    scene.cycles.device='GPU';scene.cycles.samples=64;scene.render.resolution_x=1200;scene.render.resolution_y=900
    for rig in [base.parent,mutant.parent]:
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis.identity()
    for obj in bpy.data.objects:
        if obj.type=='CURVES':obj.hide_render=True
    base.hide_render=True;mutant.hide_render=True;transition.hide_render=True
    for obj,label,location,target,scale in [(base,'normal-rest',(3,-3,1.4),(0,.03,.20),.95),(mutant,'mutant-rest',(4,-3,1.65),(0,.20,.70),2.75)]:
        obj.hide_render=False;camera.location=location;camera.data.ortho_scale=scale;finish.anatomy.aim(camera,target);scene.render.filepath=str(DEST/'Previews'/(label+'.png'));bpy.ops.render.render(write_still=True);obj.hide_render=True
    for frame in [1,25,49,73]:
        transition.hide_render=False;scene.frame_set(frame);camera.location=(4,-3,1.65);camera.data.ortho_scale=2.75;finish.anatomy.aim(camera,(0,.20,.70));scene.render.filepath=str(DEST/'Previews'/f'mutation-clay-{frame:02d}.png');bpy.ops.render.render(write_still=True)
    transition.hide_render=True;mutant.hide_render=False
    scene.frame_set(1);scene.cycles.device='CPU'


def main():
    bpy.ops.wm.open_mainfile(filepath=str(DEST/'NibblerSculpt.blend'))
    base=geo.make_rig('Nibbler_Base',definition(False));mutant=geo.make_rig('Nibbler_Mutant',definition(True))
    transition,meshes,transforms,names=prepare_meshes(base,mutant);mutation_keys(transition)
    root=geo.make_rig('Nibbler_Transform',{'root':((0,0,0),(0,0,.04),None)});root.data.bones['root'].use_deform=True
    transition.vertex_groups.clear();group=transition.vertex_groups.new(name='root');group.add(list(range(len(transition.data.vertices))),1,'REPLACE');mod=transition.modifiers.new('Morph root','ARMATURE');mod.object=root;transition.parent=root
    report={'stage':'rebuilt normal/mutant meshes and mutation keys; groom transfer pending','meshes':{o.name:len(o.data.vertices) for o in [transition,*meshes]},'rigs':{r.name:len(r.data.bones) for r in [base,mutant,root]},'uv_layers':[u.name for u in transition.data.uv_layers]}
    print('ANATOMY_RIG_BUILT',json.dumps(report),flush=True)
    clips={}
    for state,rig in [('base',base),('mutant',mutant)]:
        result=animate.animate_rig(rig,state);clips[state]=[{**item,'action':item['action'].name} for item in result]
    (DEST/'animation_manifest.json').write_text(json.dumps(clips,indent=2));(DEST/'rig_manifest.json').write_text(json.dumps(report,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'NibblerRigged.blend'));render_static(*meshes,transition);bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'NibblerRigged.blend'))

if __name__=='__main__':main()

