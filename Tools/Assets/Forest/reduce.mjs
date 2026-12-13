// Keep source UVs and normals. Select individual plants from each collection.
import {readFileSync, writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {MeshoptSimplifier as opt} from '../../../Saved/Brood/node_modules/meshoptimizer/index.js'
await opt.ready
const stage='Saved/PackImport/Forest/'
const catalog=JSON.parse(readFileSync('Assets/ThirdParty/PolyHaven/Forest/source.json'))
const plan={
  Fern:[ [0,460], [1,392] ],
  Shrub:[ [1,1080], [3,980] ],
  Log:[ [0,2800] ],
}
const result={}
for(const [species,entries] of Object.entries(plan)) {
  const read=role=>readFileSync(stage+'raw/'+species+'/'+catalog[species].files[role].url.split('/').at(-1))
  const src=JSON.parse(read('Scene'))
  const bin=read('Buffer')
  function channel(index) {
    const a=src.accessors[index], v=src.bufferViews[a.bufferView]
    assert(!v.byteStride && !a.byteOffset)
    const type={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
    return new type(bin.buffer,bin.byteOffset+(v.byteOffset??0),v.byteLength/type.BYTES_PER_ELEMENT)
  }
  for(const [variant,[id,fullBudget]] of entries.entries()) for(const far of [false,true]) {
    const budget=far ? Math.round(fullBudget*(species==='Log' ? .19 : .41)) : fullBudget
    const node=src.nodes[id],mesh=src.meshes[node.mesh]
    assert.equal(mesh.primitives.length,1)
    const pr=mesh.primitives[0]
    const p=channel(pr.attributes.POSITION),uv=channel(pr.attributes.TEXCOORD_0),n=channel(pr.attributes.NORMAL)
    const indices=Uint32Array.from(channel(pr.indices))
    const [reduced,err]=opt.simplifyWithAttributes(indices,p,3,uv,2,[.05,.05],null,budget*3,.04,species==='Shrub'?['PreserveFolds']:[])
    const key='SM_'+species+'_'+('AB'[variant])+(far?'_Far':'')
    const verts=[],faces=[],remap=new Map()
    function vert(i) {
      if(!remap.has(i)) {
        remap.set(i,verts.length)
        verts.push([...p.slice(i*3,i*3+3),...n.slice(i*3,i*3+3),uv[2*i],1-uv[2*i+1]])
      }
      return remap.get(i)
    }
    const triangles=new Set()
    for(let i=0;i<reduced.length;i+=3) {
      const [a,b,c]=reduced.subarray(i,i+3)
      const du=(uv[2*b]-uv[2*a])*(uv[2*c+1]-uv[2*a+1])-(uv[2*c]-uv[2*a])*(uv[2*b+1]-uv[2*a+1])
      const x=p[3*b]-p[3*a], y=p[3*b+1]-p[3*a+1], z=p[3*b+2]-p[3*a+2]
      const u=p[3*c]-p[3*a], v=p[3*c+1]-p[3*a+1], w=p[3*c+2]-p[3*a+2]
      if(Math.abs(du)<1e-10 || Math.hypot(y*w-z*v,z*u-x*w,x*v-y*u)<1e-8) continue
      // Thin twigs can collapse onto a reversed copy and cancel the tangent basis.
      const face=[a,b,c].map(j=>p.slice(j*3,j*3+3).join(',')).sort().join('|')
      if(triangles.has(face)) continue
      triangles.add(face)
      faces.push([vert(a),vert(b),vert(c)])
    }
    result[key]={species,source:node.name,rotation:node.rotation,verts,faces,original:indices.length/3}
    console.log(key,node.name,indices.length/3,faces.length,err)
  }
}
writeFileSync(stage+'geometry.json',JSON.stringify(result))
