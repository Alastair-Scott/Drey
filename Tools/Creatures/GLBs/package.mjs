import { readFileSync, writeFileSync, copyFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { createRequire } from 'node:module'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'

const validator = createRequire(resolve('Saved/Brood/package.json'))('gltf-validator')
const digest = data => createHash('sha256').update(data).digest('hex')
function uint(value) {
  const bytes = Buffer.alloc(4)
  bytes.writeUInt32LE(value)
  return bytes
}

function chunk(type, bytes, padding = 0) {
  const size = (bytes.length + 3) & ~3
  return Buffer.concat([uint(size), Buffer.from(type), bytes, Buffer.alloc(size - bytes.length, padding)])
}

for (const name of process.argv.slice(2)) {
  const dir = 'Saved/Brood/' + name + '/'
  const out = 'Assets/Creatures/Rigged/' + name + '/'
  const stats = JSON.parse(readFileSync(dir+'build.json'))
  assert.equal(digest(readFileSync(stats.source)), stats.sha256)
  const file = readFileSync(dir+'skin.glb')
  const end = 20 + file.readUInt32LE(12)
  const g = JSON.parse(file.toString('utf8',20,end))
  const primitive = g.meshes[0].primitives[0]
  const attrs = primitive.attributes
  for (const key of ['POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0']) assert.ok(key in attrs)
  assert.equal(g.skins.length, 1)
  assert.equal(g.skins[0].joints.length, stats.bones)
  assert.equal(g.accessors[primitive.indices].count, stats.exportTriangles*3)
  const pos = g.accessors[attrs.POSITION]
  const span = pos.max.map((x,i)=>x-pos.min[i])
  assert.ok(Math.abs(pos.min[1]) < 1e-5)
  assert.ok([span[0],span[2],span[1]].every((n,i)=>Math.abs(n-stats.sizeMetres[i]) < 1e-5))
  for (const probe of Object.values(stats.probes_12deg)) {
    assert.ok(probe.target_median_mm > 1 && probe.control_max_mm < 0.1, JSON.stringify(probe))
  }
  // Blender puts both the mesh and the root joint under an identity armature
  // object. Lift them together so importers see one skeleton root and a sibling mesh.
  const scene = g.scenes[g.scene]
  const wrapper = scene.nodes[0]
  const armature = g.nodes[wrapper]
  assert.deepEqual(Object.keys(armature).sort(), ['children','name'])
  assert.equal(wrapper,g.nodes.length-1)
  assert.equal(scene.nodes.length,1)
  scene.nodes=armature.children
  g.nodes.pop()
  const root = scene.nodes.find(i=>g.nodes[i].name==='root')
  assert.ok(g.skins[0].joints.includes(root))
  g.skins[0].skeleton = root
  let bin = file.subarray(end+8)
  g.images = []
  g.textures = []
  stats.imageHashes = {}
  for (const stem of ['color','orm']) {
    const img = readFileSync(dir+stem+'.jpg')
    stats.imageHashes[stem] = digest(img)
    g.textures.push({source:g.images.length})
    g.images.push({bufferView:g.bufferViews.length,mimeType:'image/jpeg',name:name+'_'+stem})
    g.bufferViews.push({buffer:0,byteOffset:bin.length,byteLength:img.length})
    bin = Buffer.concat([bin,img,Buffer.alloc((4-img.length%4)%4)])
  }
  g.buffers[0].byteLength=bin.length
  primitive.material=0
  g.materials=[{name:'M_'+name,pbrMetallicRoughness:{
    baseColorFactor:[...stats.baseColorFactor,1],baseColorTexture:{index:0},
    metallicRoughnessTexture:{index:1},metallicFactor:stats.metallicFactor,roughnessFactor:1
  }}]
  const json = chunk('JSON',Buffer.from(JSON.stringify(g)),32)
  const binary = chunk('BIN\0',bin)
  const glb = Buffer.concat([Buffer.from('glTF'),uint(2),uint(12+json.length+binary.length),json,binary])
  const report = await validator.validateBytes(new Uint8Array(glb),{maxIssues:20})
  writeFileSync(dir+'validator.json',JSON.stringify(report,null,2))
  const {numErrors,numWarnings} = report.issues
  console.log(name,stats.exportTriangles,stats.bones,numErrors,'errors',numWarnings,'warnings')
  assert.equal(numErrors+numWarnings,0)
  stats.validation={version:report.validatorVersion,numErrors,numWarnings}
  stats.glbSha256 = digest(glb)
  writeFileSync(out+name+'.glb',glb)
  writeFileSync(out+'report.json',JSON.stringify(stats,null,2)+'\n')
  for (const frame of ['rest','flex']) copyFileSync(dir+frame+'.png',out+frame+'.png')
}

