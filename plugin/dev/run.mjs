#!/usr/bin/env node
// Text in, text out, with no Claude session. Reads one JSON object on stdin:
//   { "text": "...", "replies": [...], "options": {...}, "store": {...}, "messages": [...], "event": {...} }
// Each entry of "replies" is what the rewriting model answers, in order: an object
// { "action", "prompt" } or a raw string. With none, the model call fails.
import { createHost } from './fake-host.mjs'

let input = ''
for await (const chunk of process.stdin) input += chunk
let given
try {
  given = JSON.parse(input)
  if (typeof given?.text !== 'string') throw new Error('"text" must be a string')
} catch (error) {
  console.error('run.mjs: ' + error.message)
  process.exit(2)
}
const { text, event, ...host } = given
const session = createHost(host)
const result = await session.submit(text, event)
console.log(JSON.stringify({ text: result.text, context: result.context ?? [], ...session.log }, null, 2))
