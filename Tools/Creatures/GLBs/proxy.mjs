import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'

const { MeshoptSimplifier: opt } = await import(pathToFileURL(resolve('Saved/Brood/node_modules/meshoptimizer/index.js')))
await opt.ready
const budgets = { nibbler_base: 70000, nibbler_mutated: 90000, springheel: 90000, bulwark: 110000, gallnut: 95000, matriarch: 170000 }
for (const name of process.argv.length > 2 ? process.argv.slice(2) : Object.keys(budgets)) {
  if (!Object.hasOwn(budgets, name)) throw Error('Unknown creature')
  const dir = 'Saved/Brood/' + name + '/'
  mkdirSync(dir, {recursive:true})
  const source = 'Assets/Creatures/GLBs/' + name + '.glb'
  const file = readFileSync(source)
  const end = 20 + file.readUInt32LE(12)
  const gltf = JSON.parse(file.toString('utf8',20,end))
  function view(index) {
    const {byteOffset=0, byteLength, byteStride} = gltf.bufferViews[index]
    if (byteStride) throw Error('Unexpected interleaving')
    return file.subarray(end+8+byteOffset,end+8+byteOffset+byteLength)
  }
  function channel(id, type, width) {
    const a = gltf.accessors[id], bytes = view(a.bufferView)
    if (a.byteOffset || bytes.length !== 4*a.count*width || a.componentType !== (type === Uint32Array ? 5125 : 5126)) throw Error('Unexpected accessor')
    return new type(bytes.buffer,bytes.byteOffset,a.count*width)
  }
  const [prim] = gltf.meshes[0].primitives
  const pos = channel(prim.attributes.POSITION,Float32Array,3)
  const uv = channel(prim.attributes.TEXCOORD_0,Float32Array,2)
  const faces = channel(prim.indices,Uint32Array,1)
  const pbr = gltf.materials[prim.material].pbrMetallicRoughness
  for (const [map,texture] of Object.entries({color:pbr.baseColorTexture, orm:pbr.metallicRoughnessTexture})) {
    const img = gltf.images[gltf.textures[texture.index].source]
    if (img.mimeType !== 'image/jpeg') throw Error('Expected JPEG')
    writeFileSync(dir + map + '.jpg',view(img.bufferView))
  }
  // Collapse paired seams together. Keep the exact position and UV of each surviving corner.
  const [idx, error] = opt.simplifyWithAttributes(faces,pos,3,uv,2,[0.035,0.035],null,budgets[name]*3,0.02)
  const [remap,count] = opt.compactMesh(idx)
  const points = new Float32Array(count*5)
  for (let i=0;i<remap.length;i++) {
    const j=remap[i]
    if (j>=count) continue
    points.set(pos.subarray(i*3,i*3+3),j*5)
    points.set(uv.subarray(i*2,i*2+2),j*5+3)
  }
  writeFileSync(dir+'points.bin',points)
  writeFileSync(dir+'faces.bin',idx)
  const { min,max } = gltf.accessors[prim.attributes.POSITION]
  const info = {source,sha256:createHash('sha256').update(file).digest('hex'),min,max,vertices:pos.length/3,triangles:faces.length/3,proxyVertices:count,proxyTriangles:idx.length/3,error}
  console.log(name,count,idx.length/3,error)
  writeFileSync(dir+'source.json',JSON.stringify(info,null,2))
}
