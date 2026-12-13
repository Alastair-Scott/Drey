"""Offline GLB variants. Preserve each animated donor's skeleton, inverse binds and animation buffers."""
import copy, json, struct, sys
from hashlib import sha256
from pathlib import Path
sys.path[:0]=['Saved/Brood/lib','Saved/Brood/Quality/lib']
import numpy as np
import igl

rigs=Path('Assets/Creatures/Rigged')
out=rigs/'Quality'
stage=Path('Saved/Brood/Quality')
forms={'nibbler_base':'Base','nibbler_mutated':'Mutant','springheel':'Springheel',
       'bulwark':'Bulwark','gallnut':'Gallnut','matriarch':'Matriarch'}
levels=('close','standard','mid','far')
def digest(data):
    return sha256(data).hexdigest()

def donor(name):
    return rigs/('FirstTurn' if name.startswith('nibbler') else 'HeavyRuntime')/(name+'_motion.glb')

class GLB:
    def __init__(self,path):
        self.raw=path.read_bytes()
        end=20+struct.unpack_from('<I',self.raw,12)[0]
        self.g=json.loads(self.raw[20:end])
        self.bin=memoryview(self.raw)[end+8:]
        self.prim=self.g['meshes'][0]['primitives'][0]
        self.ids=dict(self.prim['attributes'],indices=self.prim['indices'])
    def view(self,i):
        v=self.g['bufferViews'][i]
        start=v.get('byteOffset',0)
        assert 'byteStride' not in v
        return self.bin[start:start+v['byteLength']]
    def read(self,index):
        a=self.g['accessors'][index]
        d={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        return np.frombuffer(self.view(a['bufferView']),d,offset=a.get('byteOffset',0)).reshape(a['count'],-1)
    def __getitem__(self,key):
        return self.read(self.ids[key])
    def save(self,path,changes):
        g=copy.deepcopy(self.g)
        replacements={}
        for key,arr in changes.items():
            a=g['accessors'][self.ids[key]]
            assert not a.get('byteOffset')
            a['count']=len(arr)
            if key=='indices':
                a['componentType']=5125 if arr.dtype.itemsize==4 else 5123
            if 'min' in a:
                a['min'],a['max']=arr.min(axis=0).tolist(),arr.max(axis=0).tolist()
            replacements[a['bufferView']]=arr.tobytes()
        buf=bytearray()
        for i,v in enumerate(g['bufferViews']):
            chunk=replacements.get(i,self.view(i))
            v.update(byteOffset=len(buf),byteLength=len(chunk))
            buf.extend(chunk)
            buf.extend(bytes(-len(buf)%4))
        g['buffers'][0]['byteLength']=len(buf)
        js=json.dumps(g,separators=(',',':')).encode()
        js+=b' '*(-len(js)%4)
        path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf),len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)

def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-12)

def project(pts,geo):
    v=geo['POSITION'].astype(float)
    f=geo['indices'].reshape(-1,3).astype(np.int64)
    dist,face,nearest=igl.point_mesh_squared_distance(pts.astype(float),v,f)
    tri=f[face]
    a,b,c=v[tri].transpose(1,0,2)
    weights=igl.barycentric_coordinates(nearest,a,b,c)
    weights=np.nan_to_num(weights).clip(0,1)
    weights[weights.sum(axis=1)==0,0]=1
    weights/=weights.sum(axis=1,keepdims=True)
    return np.sqrt(dist),tri,weights

def matrices(geo,clip,t):
    from scipy.spatial.transform import Rotation
    nodes=[dict(n) for n in geo.g['nodes']]
    for ch in clip['channels']:
        target=ch['target']
        samples=geo.read(clip['samplers'][ch['sampler']]['output'])
        nodes[target['node']][target['path']]=samples[round((len(samples)-1)*t)]
    sk=geo.g['skins'][0]
    inv=geo.read(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    world={}
    def visit(idx,parent):
        node=nodes[idx]
        mat=np.eye(4)
        mat[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()*node.get('scale',[1,1,1])
        mat[:3,3]=node.get('translation',[0,0,0])
        world[idx]=parent@mat
        for child in node.get('children',[]):
            visit(child,world[idx])
    visit(sk['skeleton'],np.eye(4))
    return np.asarray([world[j] for j in sk['joints']])@inv

def fit_four(old,points,blend):
    from scipy.optimize import nnls
    # At joint boundaries the projected triangle may have up to 12 contributors.
    # Fit four of them against actual motion instead of dropping the smaller side.
    loss=1-np.partition(blend,-4,axis=1)[:,-4:].sum(1)
    poses=np.array([matrices(old,c,t)[:,:3] for c in old.g['animations'] for t in np.linspace(0,1,9)])
    length=float(np.ptp(old['POSITION'][:,2]))
    for i in np.flatnonzero(loss>.002):
        joints=np.flatnonzero(blend[i]>.00001)
        xyz=points[i]
        moves=(poses[:,joints]@np.append(xyz,1)-xyz)/length
        basis=moves.transpose(0,2,1).reshape(-1,len(joints))
        basis=np.vstack([basis,np.full(len(joints),5.),.002*np.eye(len(joints))])
        target=basis@blend[i,joints]
        active=list(range(len(joints)))
        while len(active)>4:
            options=[]
            for j in active:
                keep=[k for k in active if k!=j]
                weights,error=nnls(basis[:,keep],target)
                options.append((error,keep,weights))
            _,active,weights=min(options,key=lambda entry:entry[0])
        blend[i]=0
        blend[i,joints[active]]=weights/weights.sum()

def skin(points,old):
    # Interpolate on the actual animated surface, including the boss's lower paw fix.
    _,tri,bary=project(points,old)
    joints=old['JOINTS_0'][tri]
    amounts=old['WEIGHTS_0'][tri]*bary[:,:,None]
    blend=np.zeros((len(points),len(old.g['skins'][0]['joints'])),np.float32)
    np.add.at(blend,(np.arange(len(points))[:,None,None],joints),amounts)
    fit_four(old,points,blend)
    strongest=np.argsort(-blend,axis=1)[:,:4]
    w=np.take_along_axis(blend,strongest,axis=1)
    w[w<.0001]=0
    w/=w.sum(axis=1,keepdims=True)
    return np.where(w>0,strongest,0).astype('u1'),w

def compact(ids,raw):
    # Interchange cannot retain duplicate triangles at split texture seams.
    used,idx=np.unique(ids,return_inverse=True)
    _,weld=np.unique(raw[used],axis=0,return_inverse=True)
    faces=weld.ravel()[idx.reshape(-1,3)]
    valid=np.flatnonzero((np.diff(np.sort(faces),axis=1)!=0).all(axis=1))
    _,keep=np.unique(np.sort(faces[valid]),axis=0,return_index=True)
    used,idx=np.unique(ids.reshape(-1,3)[valid[np.sort(keep)]],return_inverse=True)
    return used,idx.reshape(-1,3)

def standard(old,raw,source,scale,pivot,target):
    # The runtime reduction kept source vertices. Recover its tiny re-centring shift
    # from the shared points, then change just NORMAL, including at split seams.
    from scipy.spatial import cKDTree
    tree=cKDTree(raw)
    pos=old['POSITION'].astype(float)/scale
    initial=pos[::13]
    for _ in range(4):
        _,index=tree.query(initial+pivot,workers=2)
        pivot=np.median(raw[index]-initial,axis=0)
    distance,index=tree.query(pos+pivot,workers=2)
    assert distance.max()<1e-6,distance.max()
    old_n=old['NORMAL']
    n=unit(source[index,:3])
    amount=.78*np.clip((old_n*n).sum(1,keepdims=True),0,1)
    old.save(target,{'NORMAL':unit(old_n*(1-amount)+n*amount).astype('<f4')})

def derive(name):
    original=GLB(rigs.parent/'GLBs'/(name+'.glb'))
    old=GLB(donor(name))
    meta=json.loads((rigs/name/'report.json').read_text())
    assert digest(original.raw)==meta['sha256']
    d=stage/name
    folder=out/name
    folder.mkdir(parents=True,exist_ok=True)
    raw=original['POSITION']
    low,high=raw.min(0),raw.max(0)
    pivot=(low+high)*.5
    pivot[1]=low[1]
    scale=meta['sizeMetres'][1]/float(high[2]-low[2])
    source=np.memmap(d/'dense.bin',dtype='<f4',mode='r').reshape(-1,5)
    for level in levels:
        if level=='standard':
            standard(old,raw,source,meta['uniformScale'],pivot,folder/'standard.glb')
            print(name,level,'transferred normals only',flush=True)
            continue
        ids=np.fromfile(d/(level+'.bin'),'<u4')
        used,faces=compact(ids,raw)
        pos=((raw[used]-pivot)*scale).astype('<f4')
        xyz,inv=np.unique(pos,axis=0,return_inverse=True)
        inv=inv.ravel()
        tri=inv[faces]
        a,b,c=xyz[tri].transpose(1,0,2)
        fn=np.cross(b-a,c-a)
        normals=np.zeros_like(xyz)
        for k in range(3):
            np.add.at(normals,tri[:,k],fn)
        smooth=unit(normals)[inv]
        dense=unit(source[used,:3])
        # Damp changes at grazes to avoid a high-res normal facing through a low-res facet.
        amount={'close':.78,'mid':.32,'far':.12}[level]*np.clip((smooth*dense).sum(1,keepdims=True),0,1)
        shading=unit(smooth*(1-amount)+dense*amount)
        weak=np.linalg.norm(shading,axis=1)<.98
        shading[weak]=dense[weak]
        assert np.min(np.linalg.norm(shading,axis=1))>.99
        j,w=skin(xyz,old)
        target=folder/(level+'.glb')
        old.save(target,dict(POSITION=pos,NORMAL=shading.astype('<f4'),TEXCOORD_0=original['TEXCOORD_0'][used],
                JOINTS_0=j[inv],WEIGHTS_0=w[inv],indices=faces.ravel().astype('<u4' if len(pos)>=65535 else '<u2')))
        print(name,level,len(faces),'triangles',len(pos),'corners',len(xyz),'positions',flush=True)

if __name__=='__main__':
    for name in sys.argv[1:] or forms:
        derive(name)
