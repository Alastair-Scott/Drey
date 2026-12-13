"""Shared Blender keying and non-destructive glTF animation writer at 100 samples per second."""
from hashlib import sha256
from mathutils import Quaternion,Vector
from pathlib import Path
import json,struct
import numpy as np

root=Path('Assets/Creatures/Rigged').resolve()

def pack(name,actions,out,*,source=None,translations=None):
    path=root/name
    if source is None:
        raw=(path/(name+'.glb')).read_bytes()
        assert sha256(raw).hexdigest()==json.loads((path/'report.json').read_text())['glbSha256']
    else:
        raw=source
    jend=20+struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:jend])
    buf=bytearray(raw[jend+8:])
    nodes={v['name']:i for i,v in enumerate(g['nodes'])}
    g.setdefault('animations',[])
    def accessor(values):
        a=np.asarray(values,dtype='<f4')
        assert np.isfinite(a).all()
        index=len(g['accessors'])
        item=dict(bufferView=len(g['bufferViews']),componentType=5126,count=len(a),
                  type={1:'SCALAR',3:'VEC3',4:'VEC4'}[a.shape[1]])
        if a.shape[1]==1:
            item.update(min=[0],max=[float(a[-1,0])])
        g['accessors'].append(item)
        g['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes))
        buf.extend(a.tobytes())
        return index
    for clip,keys in actions.items():
        anim=dict(name=clip,samplers=[],channels=[])
        g['animations'].append(anim)
        clock=accessor([[i/100] for i in range(len(keys))])
        def track(bone,prop,values):
            anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=nodes[bone],path=prop)))
            anim['samplers'].append(dict(input=clock,output=accessor(values),interpolation='LINEAR'))
        for key in keys[0][0]:
            node=g['nodes'][nodes[key]]
            x,y,z,w=node.get('rotation',[0,0,0,1])
            rest=Quaternion((w,x,y,z))
            values=[]
            for turns,_,_ in keys:
                q=(rest@turns[key]).normalized()
                values.append([q.x,q.y,q.z,q.w])
            track(key,'rotation',values)
        pelvis=g['nodes'][nodes['pelvis']]
        p=Vector(pelvis['translation'])
        x,y,z,w=pelvis['rotation']
        q=Quaternion((w,x,y,z))
        track('pelvis','translation',[list(p+q@off) for _,off,_ in keys])
        track('pelvis','scale',[[s]*3 for _,_,s in keys])
        for key,values in (translations or {}).get(clip,{}).items():
            track(key,'translation',values)
    write_glb(out/(name+'_motion.glb'),g,buf)

def write_glb(path,g,buf):
    g['buffers'][0]['byteLength']=len(buf)
    data=json.dumps(g,separators=(',',':')).encode()
    data+=b' '*(-len(data)%4)
    file=struct.pack('<4sIII4s',b'glTF',2,28+len(data)+len(buf),len(data),b'JSON')+data+struct.pack('<I4s',len(buf),b'BIN\0')+buf
    path.write_bytes(file)

def rig_keys(rig,keys,action):
    rig.animation_data_create()
    rig.animation_data.action=action
    for frame,(angles,offset,scale) in enumerate(keys):
        for k,q in angles.items():
            bone=rig.pose.bones[k]
            bone.rotation_mode='QUATERNION'
            bone.rotation_quaternion=q
            bone.keyframe_insert('rotation_quaternion',frame=frame,group=k)
        p=rig.pose.bones['pelvis']
        p.location=offset
        p.scale=(scale,)*3
        for prop in ['location','scale']:
            p.keyframe_insert(prop,frame=frame,group='pelvis')
    action.use_fake_user=True
    for fc in action.layers[0].strips[0].channelbags[0].fcurves:
        for key in fc.keyframe_points:
            key.interpolation='LINEAR'
