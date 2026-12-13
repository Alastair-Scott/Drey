// Run serially from the project root. Export indices into each ORIGINAL corner array.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { MeshoptSimplifier as opt } from '../../../../Saved/Brood/node_modules/meshoptimizer/index.js'
await opt.ready
const budgets = {
  nibbler_base:[165000,30500,15500], nibbler_mutated:[195000,28500,7500],
  springheel:[190000,32000,9000], bulwark:[235000,42500,12000],
  gallnut:[180000,30000,9000], matriarch:[340000,82000,24000]
}
function build(name) {
  const dir='Saved/Brood/Quality/'+name+'/'
  mkdirSync(dir,{recursive:true})
  const raw=readFileSync('Assets/Creatures/GLBs/'+name+'.glb')
  const meta=JSON.parse(readFileSync('Assets/Creatures/Rigged/'+name+'/report.json'))
  if(createHash('sha256').update(raw).digest('hex')!==meta.sha256) throw Error(name)
  const end=20+raw.readUInt32LE(12)
  const g=JSON.parse(raw.toString('utf8',20,end))
  const p=g.meshes[0].primitives[0]
  function array(id,type,size) {
    const a=g.accessors[id],v=g.bufferViews[a.bufferView]
    if(v.byteStride||a.byteOffset||v.byteLength!==4*a.count*size) throw Error('layout')
    return new type(raw.buffer,raw.byteOffset+end+8+(v.byteOffset||0),a.count*size)
  }
  const xyz=array(p.attributes.POSITION,Float32Array,3)
  const uv=array(p.attributes.TEXCOORD_0,Float32Array,2)
  const idx=array(p.indices,Uint32Array,1)
  const count=xyz.length/3, weld=opt.generatePositionRemap(xyz,3)
  const normal=new Float32Array(xyz.length)
  // Area-weighted normals on the dense surface, smoothed across duplicate UV corners.
  for(let i=0;i<idx.length;i+=3) {
    const a=3*idx[i],b=3*idx[i+1],c=3*idx[i+2]
    const bx=xyz[b]-xyz[a], by=xyz[b+1]-xyz[a+1], bz=xyz[b+2]-xyz[a+2]
    const cx=xyz[c]-xyz[a], cy=xyz[c+1]-xyz[a+1], cz=xyz[c+2]-xyz[a+2]
    for(let k=0;k<3;k++) {
      const j=3*weld[idx[i+k]]
      normal[j]+=by*cz-bz*cy
      normal[j+1]+=bz*cx-bx*cz
      normal[j+2]+=bx*cy-by*cx
    }
  }
  const attr=new Float32Array(count*5),lock=new Uint8Array(count)
  const {min,max}=g.accessors[p.attributes.POSITION]
  const extrema=new Set()
  for(let i=0;i<count;i++) {
    const j=3*weld[i]
    const inv=1/(Math.hypot(normal[j],normal[j+1],normal[j+2])||1)
    const f=(xyz[3*i+2]-min[2])/(max[2]-min[2])
    const h=(xyz[3*i+1]-min[1])/(max[2]-min[2])
    const face=Math.min(1,Math.max(0,(f-.70)*10))*Math.min(1,Math.max(0,(h-.08)*10))
    const boost=1+1.8*face+.45*Math.max(0,1-3*f)
    for(let d=0;d<3;d++) {
      attr[5*i+d]=normal[j+d]*inv*boost
      const v=xyz[3*i+d]
      if((v===min[d]||v===max[d])&&!extrema.has(d+':'+v)) {
        lock[i]=1
        extrema.add(d+':'+v)
      }
    }
    attr[5*i+3]=uv[2*i]
    attr[5*i+4]=uv[2*i+1]
  }
  writeFileSync(dir+'dense.bin',attr)
  const [near,mid,far]=budgets[name]
  const [close,err]=opt.simplifyWithAttributes(idx,xyz,3,attr,5,[.14,.14,.14,.08,.08],lock,near*3,.02,['RegularizeLight'])
  writeFileSync(dir+'close.bin',close)
  console.log(name,'close',close.length/3,err)
  for(const [level,target] of [['mid',mid],['far',far]]) {
    const [indices,error]=opt.simplifyWithAttributes(close,xyz,3,uv,2,[.035,.035],lock,target*3,.011,['Sparse','RegularizeLight','Prune'])
    writeFileSync(dir+level+'.bin',indices)
    console.log(name,level,indices.length/3,error)
  }
}
for(const name of process.argv.length>2?process.argv.slice(2):Object.keys(budgets))build(name)
