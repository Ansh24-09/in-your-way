// node code_check.mjs replies.json  -- runs the plugin's own checks on model replies: would the rewrite be sent or rejected?
import { readFileSync } from 'node:fs'
import { findLosses } from '../plugin/hooks/lib/fidelity.js'
import { isBloated, numberedChoices } from '../plugin/hooks/lib/rewrite.js'
const samples = Object.fromEntries(JSON.parse(readFileSync(new URL('./samples.json', import.meta.url))).map(s => [s.id, s]))
// "user: ...\n\nassistant: ..." as the message list the plugin gets from Claude Code
const turns = text => text.split(/\n\n(?=(?:user|assistant): )/).filter(Boolean)
  .map(t => ({ role: t.slice(0, t.indexOf(':')), text: t.slice(t.indexOf(':') + 2) }))
let bad = 0, n = 0
for (const [id, r] of Object.entries(JSON.parse(readFileSync(process.argv[2])))) {
  if (r.action !== 'rewrite') continue
  n++
  const losses = findLosses(samples[id].input, r.prompt, r.limits ?? [], numberedChoices(turns(samples[id].conversation)))
  if (losses.length || isBloated(samples[id].input, r.prompt)) { bad++; console.log(id, 'rejected:', losses) }
}
console.log(`${n - bad}/${n} rewrites pass the plugin's own checks`)
