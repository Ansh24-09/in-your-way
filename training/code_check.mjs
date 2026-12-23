// node code_check.mjs replies.json  -- runs the plugin's own checks on model replies: would the rewrite be sent or rejected?
import { readFileSync } from 'node:fs'
import { findLosses } from '../plugin/hooks/lib/fidelity.js'
import { isBloated } from '../plugin/hooks/lib/rewrite.js'
const samples = Object.fromEntries(JSON.parse(readFileSync(new URL('./samples.json', import.meta.url))).map(s => [s.id, s.input]))
let bad = 0, n = 0
for (const [id, r] of Object.entries(JSON.parse(readFileSync(process.argv[2])))) {
  if (r.action !== 'rewrite') continue
  n++
  const losses = findLosses(samples[id], r.prompt, r.limits ?? [])
  if (losses.length || isBloated(samples[id], r.prompt)) { bad++; console.log(id, 'rejected:', losses) }
}
console.log(`${n - bad}/${n} rewrites pass the plugin's own checks`)
