"""Surface, texture and original single-LOD package measurements. Read only, except the report."""
import io,re,struct,json,sys
from geometry import GLB,forms,levels,rigs,stage,out,donor,digest,project,unit,np,Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from fits import FITS

def tags(path,fields):
    with path.open('rb') as f:
        data=f.read(100000)
    result={}
    for key in fields.split():
        tag=struct.pack('<I',len(key)+1)+key.encode()+b'\0'
        i=data.index(tag,data.index(b'[{ "RelativeFilename"'))+len(tag)
        size=struct.unpack_from('<I',data,i)[0]
        result[key]=data[i+4:i+3+size].decode()
        assert data[i+3+size]==0
    return result

def registry(name):
    form=forms[name]
    folder='Nibbler' if name.startswith('nibbler') else 'HeavyPhase2'
    content=stage.parent/folder/'Content'
    root=content/'Brood'/form
    file=next(root.rglob('SK_'+form+'.uasset'))
    mesh=tags(file,'Triangles Vertices Bones MaxBoneInfluences NaniteEnabled LODs LODSettings Materials')
    mesh.update({k.decode():v==b'true' for k,v in re.findall(rb'"(bRecomputeNormals|bRecomputeTangents|bUseMikkTSpace|bComputeWeightedNormals)"\s*:\s*(true|false)',file.read_bytes()[:100000])})
    for role in ['Color','ORM']:
        mesh[role]=tags(root/('T_'+form+'_'+role+'.uasset'),'Dimensions CompressionSettings Format MaxTextureSize LODGroup SRGB NeverStream')
    manifest=json.loads((stage.parent/folder/'installed.json').read_text())
    files=[p for p in manifest if p.startswith('Brood/'+form+'/')]
    assert files and all(digest((content/p).read_bytes())==manifest[p] for p in files)
    mesh['verifiedPackages']=len(files)
    return mesh

def sample(geo,xyz):
    # Draw independent uniform-area samples from the original triangles.
    faces=geo['indices'].reshape(-1,3)
    rng=np.random.default_rng(114)
    area=np.empty(len(faces))
    for i in range(0,len(faces),200000):
        a,b,c=xyz[faces[i:i+200000]].transpose(1,0,2)
        area[i:i+len(a)]=np.linalg.norm(np.cross(b-a,c-a),axis=1)
    rows=rng.choice(len(area),90000,p=area/area.sum())
    r,s=rng.random((2,len(rows)))
    r=np.sqrt(r)
    return faces[rows],np.column_stack((1-r,r*(1-s),r*s))

def interp(values,tri,bary):
    return np.einsum('ijk,ij->ik',values[tri],bary)

def texture(imgdata,uv,face,colour):
    image=Image.open(io.BytesIO(imgdata))
    arr=np.asarray(image)
    assert image.size==(8192,8192)
    x,y=np.floor(8192*uv).astype(int).clip(0,8191).T
    rgb=arr[y,x].astype(float)
    data={'sha256':digest(imgdata),'size':image.size,'rgb_p05_p50_p95':np.percentile(rgb,[5,50,95],axis=0).tolist()}
    # Sample box averages directly at the same source texels, without saving altered images.
    for size in [2,4]:
        values=np.zeros_like(rgb)
        for a in range(size):
            for b in range(size):
                values+=arr[y//size*size+a,x//size*size+b]
        delta=abs(rgb-values/size**2)
        if colour:
            data[str(8192//size)+'_face_mean_abs_rgb']=round(float(delta[face].mean()),3)
        else:
            data[str(8192//size)+'_surface_mean_abs_GB']=np.round(delta[:,1:].mean(0),3).tolist()
    return data

def outline(xyz,faces,length):
    # Vertical extents of actual triangle edges in 1024 side-view columns.
    rows=1024
    low=np.full(rows,np.inf)
    high=-low
    x=(xyz[:,2]/length+.5)*rows-.5
    y=xyz[:,1]
    for i in range(0,len(faces),150000):
        tri=faces[i:i+150000]
        left=tri.reshape(-1)
        right=tri[:,[1,2,0]].reshape(-1)
        reverse=x[left]>x[right]
        left,right=np.where(reverse,right,left),np.where(reverse,left,right)
        ok=(x[left]<x[right])&(np.ceil(x[left])<=np.floor(x[right]))
        a,b=left[ok],right[ok]
        start=np.ceil(x[a]).astype(int)
        n=np.floor(x[b]).astype(int)-start+1
        repeat=np.repeat(np.arange(len(n)),n)
        col=np.arange(len(repeat))+(start+n-np.cumsum(n))[repeat]
        yy=y[a][repeat]+((y[b]-y[a])/(x[b]-x[a]))[repeat]*(col-x[a][repeat])
        np.minimum.at(low,col,yy)
        np.maximum.at(high,col,yy)
    return np.stack((low,high))

def audit(name):
    old=GLB(donor(name))
    src=GLB(rigs.parent/'GLBs'/(name+'.glb'))
    fit=FITS[name]
    length=fit.length
    xyz=src['POSITION']
    lo,hi=xyz.min(0),xyz.max(0)
    center=(lo+hi)*.5
    center[1]=lo[1]
    xyz=(xyz-center)*(length/float(hi[2]-lo[2]))
    source_outline=outline(xyz,src['indices'].reshape(-1,3),length)
    ix,w=sample(src,xyz)
    pts=interp(xyz,ix,w)
    uv=interp(src['TEXCOORD_0'],ix,w)
    source=np.memmap(stage/name/'dense.bin',dtype='<f4',mode='r').reshape(-1,5)
    n=unit(np.einsum('ijk,ij->ik',unit(source[ix,:3].reshape(-1,3)).reshape(-1,3,3),w))
    # Head and ear region around the fitted neck and jaw. Avoid claws and forelegs.
    face=(pts[:,2]/length+.5>=(fit.trunk[4][0]-6)/100)&(pts[:,1]/length>=(fit.jaw[1][1]-3)/100)&(abs(pts[:,0])/length<.15)
    assert face.sum()>1000
    result=dict(source_sha256=digest(src.raw),source_triangles=len(src['indices'])//3,source_vertices=len(xyz),
                source_attributes=list(src.prim['attributes']),donor_sha256=digest(old.raw),installed=registry(name),
                material=old.g['materials'][0],samples=len(pts),face_samples=int(face.sum()))
    for role,index in [('color',0),('orm',1)]:
        i=old.g['images'][index]
        data=old.view(i['bufferView'])
        assert digest(data) in [digest(src.view(img['bufferView'])) for img in src.g['images']]
        result[role]=texture(data,uv,face,role=='color')
    def pct(a,p=95):
        return round(float(np.percentile(a,p)),4)
    for k in ('current',*levels):
        model=old if k=='current' else GLB(out/name/(k+'.glb'))
        assert model.g['nodes']==old.g['nodes'] and model.g['skins']==old.g['skins']
        assert model.g['animations']==old.g['animations']
        assert model.g['materials']==old.g['materials']
        for i in range(len(old.g['bufferViews'])):
            if i not in [old.g['accessors'][j]['bufferView'] for j in old.ids.values()]:
                assert old.view(i)==model.view(i)
        normals=model['NORMAL']
        dist,tri,bary=project(pts,model)
        d=dist*1000
        new=unit(interp(normals,tri,bary))
        angle=np.rad2deg(np.arccos(np.clip((n*new).sum(1),-1,1)))
        sil=outline(model['POSITION'],model['indices'].reshape(-1,3),length)
        valid=np.isfinite(source_outline)&np.isfinite(sil)
        gap=np.abs(source_outline[valid]-sil[valid])*1000
        result[k]=dict(sha256=digest(model.raw),triangles=len(model['indices'])//3,vertices=len(normals),
            worst_normal_length_error=float(abs(np.linalg.norm(normals,axis=1)-1).max()),
            surface_p95_mm=pct(d),surface_p99_mm=pct(d,99),head_p95_mm=pct(d[face]),normal_median_deg=pct(angle,50),
            head_normal_median_deg=pct(angle[face],50),outline_p95_mm=pct(gap),outline_p99_mm=pct(gap,99),
            outline_missing_columns=int((~valid[0]).sum()),max_influences=int((model['WEIGHTS_0']>0).sum(axis=1).max()))
        print(name,k,'mm all/head/outline',pct(d),pct(d[face]),pct(gap),'degrees',pct(angle,50),flush=True)
    (out/name/'audit.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':
    for name in sys.argv[1:] or forms:
        audit(name)
