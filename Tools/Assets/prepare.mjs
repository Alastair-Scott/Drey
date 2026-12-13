import { readFileSync, openSync, readSync, closeSync, writeFileSync, mkdirSync } from 'node:fs'
import { MeshoptSimplifier as opt } from '../../Saved/Brood/node_modules/meshoptimizer/index.js'
import assert from 'node:assert/strict'

await opt.ready
const root = 'Assets/ThirdParty/PolyHaven/'
const stage = 'Saved/PackImport/'
mkdirSync(stage + 'fbx', {recursive:true})

for (const name of process.argv.slice(2)) {
  const folder = root + name + '/'
  const src = JSON.parse(readFileSync(folder + name + '_2k.gltf'))
  const fd = openSync(folder + src.buffers[0].uri,'r')
  function channel(index) {
    const acc = src.accessors[index]
    const view = src.bufferViews[acc.bufferView]
    assert(!view.byteStride && !acc.byteOffset)
    const bytes = Buffer.allocUnsafeSlow(view.byteLength)
    assert.equal(readSync(fd,bytes,0,view.byteLength,view.byteOffset || 0),view.byteLength)
    if (acc.componentType===5123) return Uint32Array.from(new Uint16Array(bytes.buffer))
    return acc.componentType===5126 ? new Float32Array(bytes.buffer) : new Uint32Array(bytes.buffer)
  }
  const data = []
  let length = 0
  const g = {asset:{version:'2.0'},nodes:src.nodes,scenes:src.scenes,scene:0,materials:[],meshes:[],bufferViews:[],accessors:[]}
  function append(arr, type, width) {
    g.bufferViews.push({buffer:0,byteLength:arr.byteLength,byteOffset:length})
    g.accessors.push({bufferView:data.length,componentType:type==='SCALAR'?5125:5126,count:arr.length/width,type})
    length+=arr.byteLength
    data.push(Buffer.from(arr.buffer,arr.byteOffset,arr.byteLength))
    return data.length-1
  }
  for (const mat of src.materials) {
    const base = mat.pbrMetallicRoughness.baseColorTexture
    const prefix = src.images[src.textures[base.index].source].uri.split('/').pop().replace('_diff_2k.jpg','')
    g.materials.push({name:prefix})
  }
  for (const mesh of src.meshes) {
    const primitives = []
    for (const prim of mesh.primitives) {
      const {POSITION,TEXCOORD_0,NORMAL}=prim.attributes
      const p=channel(POSITION), n=channel(NORMAL)
      const uv=TEXCOORD_0===undefined ? new Float32Array(p.length/3*2) : channel(TEXCOORD_0)
      // Poly Haven fir C has no UVs on its trunk. Wrap bark cylindrically.
      if (TEXCOORD_0===undefined) {
        for(let i=0;i<p.length/3;i++) {
          uv[i*2]=Math.atan2(p[i*3+2],p[i*3])/(2*Math.PI)+.5
          uv[i*2+1]=-p[i*3+1]/2
        }
      }
      const original=channel(prim.indices)
      const transform=src.materials[prim.material].pbrMetallicRoughness.baseColorTexture.extensions?.KHR_texture_transform
      if (transform) {
        assert(!transform.rotation)
        for(let i=0;i<uv.length;i++) uv[i]=uv[i]*(transform.scale?.[i%2]??1)+(transform.offset?.[i%2]??0)
      }
      const twig=g.materials[prim.material].name.includes('twig')
      const budget=twig ? (name==='fir_sapling'?16000:82000) : (name.includes("tree")?12500:20000)
      const reduced=original.length>budget*3 ? opt.simplifyWithAttributes(original,p,3,uv,2,[.012,.012],null,budget*3,.012)[0] : original
      // Collapses can leave slivers with undefined normals or texture tangents.
      let used=0
      const faces=new Set()
      const key=i=>[0,1,2].map(j=>Math.round(p[3*i+j]*1e6)).join(",")
      for(let i=0;i<reduced.length;i+=3) {
        const a=reduced[i], b=reduced[i+1], c=reduced[i+2]
        const du=(uv[2*b]-uv[2*a])*(uv[2*c+1]-uv[2*a+1])-(uv[2*c]-uv[2*a])*(uv[2*b+1]-uv[2*a+1])
        const x=p[3*b]-p[3*a], y=p[3*b+1]-p[3*a+1], z=p[3*b+2]-p[3*a+2]
        const u=p[3*c]-p[3*a], v=p[3*c+1]-p[3*a+1], w=p[3*c+2]-p[3*a+2]
        if(Math.abs(du)<1e-10 || Math.hypot(y*w-z*v,z*u-x*w,x*v-y*u)<1e-7) continue
        if (twig) {
          // Coincident back faces cancel out when rebuilding normals. The foliage shader is two-sided.
          const face=[key(a),key(b),key(c)].sort().join('|')
          if (faces.has(face)) continue
          faces.add(face)
        }
        reduced[used++]=a
        reduced[used++]=b
        reduced[used++]=c
      }
      const idx=reduced.subarray(0,used)
      const [map,count] = opt.compactMesh(idx)
      function collect(values,width) {
        const out=new Float32Array(count*width)
        for (let i=0;i<map.length;i++) {
          if (map[i]>=count) continue
          for(let j=0;j<width;j++) out[map[i]*width+j]=values[i*width+j]
        }
        return out
      }
      console.log(name,prim.material,original.length/3,idx.length/3)
      const points=collect(p,3)
      const position=append(points,'VEC3',3)
      const low=[Infinity,Infinity,Infinity],high=low.map(v=>-v)
      for(let i=0;i<points.length;i++) {
        low[i%3]=Math.min(low[i%3],points[i])
        high[i%3]=Math.max(high[i%3],points[i])
      }
      Object.assign(g.accessors[position],{min:low,max:high})
      primitives.push({material:prim.material,attributes:{POSITION:position,NORMAL:append(collect(n,3),'VEC3',3),TEXCOORD_0:append(collect(uv,2),'VEC2',2)},indices:append(idx,'SCALAR',1)})
    }
    g.meshes.push({primitives})
  }
  closeSync(fd)
  g.buffers=[{byteLength:length,uri:name+'.bin'}]
  writeFileSync(stage+name+'.bin',Buffer.concat(data))
  writeFileSync(stage+name+'.gltf',JSON.stringify(g))
}


