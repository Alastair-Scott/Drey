import { readFileSync,writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'
const validator=createRequire(resolve('Saved/Brood/package.json'))('gltf-validator')
const base='Assets/Creatures/Rigged/Quality/'
const results={}
for (const name of ['nibbler_base','nibbler_mutated','springheel','bulwark','gallnut','matriarch']) {
  for(const level of ['close','standard','mid','far']) {
    const path=name+'/'+level+'.glb'
    const {issues}=await validator.validateBytes(new Uint8Array(readFileSync(base+path)),{maxIssues:100})
    results[path]=[issues.numErrors,issues.numWarnings]
    console.log(path,issues.numErrors,issues.numWarnings)
    if(issues.numErrors+issues.numWarnings) console.log(issues.messages.slice(0,2))
  }
}
assert.ok(Object.values(results).flat().every(n=>n===0))
writeFileSync(base+'validation.json',JSON.stringify(results,null,2))
