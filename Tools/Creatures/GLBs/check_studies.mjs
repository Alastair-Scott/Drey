import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'

const validator=createRequire(resolve('Saved/Brood/package.json'))('gltf-validator')
const base='Assets/Creatures/Rigged/HeavyStudies/'
for (const name of ['springheel','bulwark','gallnut','matriarch']) {
  const data=readFileSync(base+name+'_motion.glb')
  const meta=JSON.parse(readFileSync(base+name+'.json'))
  const json=JSON.parse(data.toString('utf8',20,20+data.readUInt32LE(12)))
  const [action]=json.animations
  assert.equal(action.name,meta.clip)
  assert.ok(action.samplers.every(s=>json.accessors[s.output].count===meta.ticks+1))
  assert.ok(meta.min_mm>=-5, `${name} ground penetration ${meta.min_mm} mm`)
  const {issues}=await validator.validateBytes(new Uint8Array(data),{maxIssues:20})
  console.log(name,meta.clip,meta.min_mm,issues.numErrors,'errors',issues.numWarnings,'warnings')
  if (issues.numErrors+issues.numWarnings) console.log(issues.messages.slice(0,3))
  assert.equal(issues.numErrors+issues.numWarnings,0)
}
