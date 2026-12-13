import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { createRequire } from 'node:module'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'

const validator = createRequire(resolve('Saved/Brood/package.json'))('gltf-validator')
const root = 'Assets/Creatures/Rigged/'
const digest = data => createHash('sha256').update(data).digest('hex')
const results = {}
for (const [name,clips] of Object.entries({
  nibbler_base:{Forage:240,Flee:34,StopWatch:75,TurnBase:145},
  nibbler_mutated:{TurnMutant:145,Chase:30,Attack:72}
})) {
  const original = readFileSync(root+name+'/'+name+'.glb')
  const file = readFileSync(root+'FirstTurn/'+name+'_motion.glb')
  const bin = file.subarray(28+file.readUInt32LE(12))
  const existing = original.subarray(28+original.readUInt32LE(12))
  assert.ok(bin.subarray(0,existing.length).equals(existing))
  const report = await validator.validateBytes(new Uint8Array(file),{maxIssues:20})
  const {numErrors,numWarnings} = report.issues
  console.log(name,numErrors,'errors',numWarnings,'warnings')
  writeFileSync('Saved/Brood/FirstTurn/'+name+'-validator.json',JSON.stringify(report,null,2))
  assert.equal(numErrors+numWarnings,0)
  const gltf = JSON.parse(file.toString('utf8',20,20+file.readUInt32LE(12)))
  assert.deepEqual(gltf.animations.map(a=>a.name),Object.keys(clips))
  const boundaries = {}
  function read(index,frame) {
    const a=gltf.accessors[index]
    const offset=gltf.bufferViews[a.bufferView].byteOffset
    const n={SCALAR:1,VEC3:3,VEC4:4}[a.type]
    return Array.from({length:n},(_,i)=>bin.readFloatLE(offset+4*(frame*n+i)))
  }
  for (const a of gltf.animations) {
    const end=clips[a.name]
    const first=[],last=[]
    for (const channel of a.channels) {
      const {input,output}=a.samplers[channel.sampler]
      assert.notEqual(gltf.nodes[channel.target.node].name,'root')
      assert.equal(gltf.accessors[output].count,end+1)
      assert.ok(Math.abs(read(input,end)[0]-end/100)<1e-6)
      first.push(...read(output,0))
      last.push(...read(output,end))
    }
    boundaries[a.name]=[first,last]
  }
  const pairs = name==='nibbler_base'
    ? [['Forage','Forage'],['Flee','Flee'],['Forage','StopWatch'],['StopWatch','TurnBase']]
    : [['TurnMutant','Attack'],['Attack','Chase'],['Chase','Chase']]
  for (const [a,b] of pairs) {
    const error=Math.max(...boundaries[a][1].map((v,i)=>Math.abs(v-boundaries[b][0][i])))
    console.log(a,b,error)
    assert.ok(error<1e-5)
  }
  results[name]={original:digest(original),animated:digest(file),clips,numErrors,numWarnings}
}
writeFileSync('Saved/Brood/FirstTurn/motion.json',JSON.stringify(results,null,2))
