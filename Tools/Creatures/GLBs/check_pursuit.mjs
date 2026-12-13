import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { createRequire } from 'node:module'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'

const validator=createRequire(resolve('Saved/Brood/package.json'))('gltf-validator')
const base='Assets/Creatures/Rigged/'
const digest=b=>createHash('sha256').update(b).digest('hex')
function read(folder,name,expected) {
  const data=readFileSync(base+folder+'/'+name+'_motion.glb')
  assert.equal(digest(data),expected)
  const end=20+data.readUInt32LE(12)
  const g=JSON.parse(data.toString('utf8',20,end))
  function bytes(index) {
    const view=g.bufferViews[g.accessors[index].bufferView]
    const start=end+8+view.byteOffset
    return data.subarray(start,start+view.byteLength)
  }
  return {data,g,bytes}
}

for (const name of ['springheel','bulwark','gallnut','matriarch']) {
  const meta=JSON.parse(readFileSync(base+'HeavyRuntime/'+name+'.json'))
  const original=read('HeavyStudies',name,meta.study)
  const {data,g,bytes}=read('HeavyRuntime',name,meta.animated)
  const [action,loop]=g.animations
  assert.deepEqual(action,original.g.animations[0])
  for (const {input,output} of action.samplers) {
    for(const index of [input,output]) assert.deepEqual(bytes(index),original.bytes(index))
  }
  assert.equal(loop.name,'Pursuit')
  let biggest=0, joint=''
  for (const {sampler,target} of loop.channels) {
    const index=loop.samplers[sampler].output
    const count=g.accessors[index].count
    assert.equal(count,meta.clips.Pursuit+1)
    const b=bytes(index)
    const size=b.length/count
    assert.deepEqual(b.subarray(0,size),b.subarray(-size))
    if(target.path!=='rotation') continue
    const q=new Float32Array(b.buffer,b.byteOffset,b.length/4)
    for(let i=4;i<q.length;i+=4) {
      const dot=q.subarray(i,i+4).reduce((s,v,j)=>s+v*q[i+j-4],0)
      const angle=2*Math.acos(Math.min(1,Math.abs(dot)))*180/Math.PI
      if(angle>biggest) { biggest=angle; joint=g.nodes[target.node].name }
    }
  }
  const {issues}=await validator.validateBytes(new Uint8Array(data),{maxIssues:20})
  console.log(name,action.name,'max degrees per 10ms',biggest.toFixed(2),joint,issues.numErrors,'errors',issues.numWarnings,'warnings')
  if (issues.numErrors+issues.numWarnings) console.log(issues.messages.slice(0,3))
  assert.equal(issues.numErrors+issues.numWarnings,0)
}
