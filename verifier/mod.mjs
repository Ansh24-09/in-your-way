// Drives a mod's prompt.submit hook with a stand-in for Claude Code and prints
// one JSON result per line. Usage: node mod.mjs PLUGIN_DIR MODULE CASES_JSON
// The model's answers are scripted here, so this tests the code, not Claude.
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const [root, modulePath, casesPath] = process.argv.slice(2).map(p => resolve(p))
const { register } = await import(pathToFileURL(modulePath))
const cases = JSON.parse(await readFile(casesPath, 'utf8'))
const rows = []
const add = (level, message) => rows.push({ level, area: 'mod', message })

function host(replies, { store = new Map(), options = {}, fail = {}, messages = [] } = {}) {
  const hooks = [], requests = [], toasts = []
  const guard = (name, value) => async (...a) => {
    if (fail[name]) throw new Error(name + ' refused')
    return value(...a)
  }
  const $ = {
    plugin: { root, name: 'under-test' },
    fs: { read: guard('fs', p => readFile(p, 'utf8')) },
    store: { get: guard('store', k => store.get(k)), set: guard('store', (k, v) => void store.set(k, v)) },
    session: { messages: guard('session', () => messages) },
    command: { register: async () => {} },
    ui: { toast: t => void toasts.push(t), log() {}, status() {}, invalidate() {} },
    clock: { now: async () => Date.now() },
    model: { complete: async r => {
      requests.push(r)
      const next = replies[requests.length - 1]
      if (next === undefined) return { isAnswered: false, reason: 'api-error' }
      if (next instanceof Error) throw next
      return { isAnswered: true, text: typeof next === 'string' ? next : JSON.stringify(next) }
    } },
  }
  const on = (event, m, h) => {
    hooks.push(typeof m === 'function' ? { event, m: {}, h: m } : { event, m, h })
    return { catch() {} }
  }
  register(on, { auto_sharpen: true, model: 'haiku', min_words: 3, ...options })
  const fire = async (event, e, core) => {
    const list = hooks.filter(x => x.event === event && Object.entries(x.m).every(([k, v]) => e[k] === v))
    const step = i => async ev => (i < list.length ? list[i].h($, ev, step(i + 1)) : core(ev))
    return step(0)(e)
  }
  return {
    requests, toasts,
    send: (text, extra = {}) => fire('prompt.submit', { text, wait: false, origin: { kind: 'composer' }, ...extra }, async e => ({ text: e.text, context: e.context })),
    command: (command, args) => fire('command.run', { command, args, origin: { kind: 'composer' } }, async () => ({})),
  }
}
// `limits` is the add-on's reply field: the user's words, and the words that keep them.
const say = (prompt, limits = []) => ({ action: 'rewrite', prompt, limits: limits.map(([said, kept]) => ({ said, kept })) })

async function probe(name, body, level = 'fail') {
  try {
    const problem = await body()
    add(problem ? level : 'pass', problem ? `${name}: ${problem}` : name)
  } catch (e) {
    add('fail', `${name}: the hook threw ${e.message}`)
  }
}

// Must reach Claude exactly as typed, with no model call.
for (const [label, text, extra] of [
  ['"yes"', 'yes'], ['"ok go ahead"', 'ok go ahead'], ['empty text', ''], ['blank text', ' \n '],
  ['a slash command', '/review everything in this diff', { command: { name: 'review', args: '' } }],
  ['a scheduled prompt', 'check the build and report back', { origin: { kind: 'scheduled-trigger' } }],
  ['a very long prompt', 'please fix the orders page '.repeat(8000)],
]) {
  await probe(`Leaves ${label} alone`, async () => {
    const h = host([say('WRONG')])
    const out = await h.send(text, extra)
    return out.text !== text ? 'it was changed' : h.requests.length ? 'it still called the model' : ''
  })
}

// Whatever breaks, the typed prompt must go out unchanged.
const ROUGH = cases[0].prompt
for (const [label, replies, opts] of [
  ['the model does not answer', []], ['the model call throws', [new Error('x')]], ['the reply is prose', ['Sure!']],
  ['the reply is cut off', ['{"action":"rewrite","prompt":"Fi']], ['the reply is null', ['null']],
  ['the prompt is not text', ['{"action":"rewrite","prompt":5}']], ['the rewrite is empty', [say('  ')]],
  ['the rewrite is huge', [say('x '.repeat(9000))]], ['files cannot be read', [say('x')], { fail: { fs: true } }],
]) {
  await probe(`Sends the original when ${label}`, async () => {
    const out = await host(replies, opts).send(ROUGH)
    return out.text === ROUGH ? '' : 'something else was sent'
  })
}
await probe('Works when storage is unavailable', async () => {
  const out = await host([], { fail: { store: true, session: true } }).send(ROUGH)
  return out.text === ROUGH ? '' : 'something else was sent'
})

// Good rewrites that must be accepted.
const accept = [
  ['a missing space after a full stop', 'the menu is broken.please fix it on phones', 'Fix the broken navigation menu on mobile devices.'],
  ['a prompt typed in capitals', 'PLEASE FIX THE LOGIN PAGE IT IS BROKEN', 'Fix the broken login page.'],
  ['a thousands separator', 'the list has 5000 orders and is slow', 'Reduce load time of the order list, which holds 5,000 orders.'],
  ['"60" written as "60th"', 'make a page for my mom, she is turning 60 soon', "Build a page for my mom's 60th birthday."],
  ['a plural acronym', 'our APIS are slow, speed them up', 'Reduce the latency of our APIs.'],
  ['smart quotes', 'change the button text to “Buy now” please', 'Change the button label to "Buy now".'],
  ['"don\'t" reworded as "leave as is"', "speed up the orders page but don't change the design", 'Improve orders page load time. Leave the design as is.', [["don't change the design", 'Leave the design as is']]],
  ['"don\'t" reworded as "preserve"', "speed up the orders page but don't change the design", 'Improve orders page load time and preserve the current design.', [["don't change the design", 'preserve the current design']]],
  ['a Hindi limit', 'mobile menu theek karo, desktop mat chhedna', 'Mobile menu theek karo. Desktop layout unchanged rahe.', [['desktop mat chhedna', 'Desktop layout unchanged rahe']]],
  // The model tidies the quote it was asked to copy
  ['"dont" quoted back as "don\'t"', 'speed up the orders page but dont change the design', 'Improve orders page load time. Do not change the design.', [["don't change the design", 'Do not change the design']]],
  ['"and don\'t see anything"', "fix the menu, i click it and don't see anything", 'Fix the menu, which shows nothing when it is clicked.'],
  // These describe a problem, so a model has no limit to report
  ['", don\'t know why"', "the login page breaks on phones, don't know why", 'Find out why the login page breaks on mobile devices and fix it.'],
  ['"and never loads"', 'the orders page spins and never loads, fix it', 'Fix the orders page, which shows a loading indicator indefinitely.'],
  ['"without saving"', 'the form closes without saving my text, fix it', 'Fix the form so that it persists the entered text before it closes.'],
]
for (const [label, rough, good, limits] of accept) {
  await probe(`Accepts a faithful rewrite with ${label}`, async () => {
    const h = host([say(good, limits), say(good, limits)])
    const out = await h.send(rough)
    return out.text === good ? '' : `it was rejected after ${h.requests.length} model calls, so the rough text was sent (${h.toasts.join(' ')})`
  }, 'fail')
}

// Rewrites that lost something and must not be sent.
const reject = [
  ['a number', 'keep the page under 200 ms please', 'Reduce page latency.'],
  ['a file path', 'fix the crash in src/auth/session.js for me', 'Fix the crash in the session module.'],
  ['the only "don\'t"', "fix the login page but don't touch the database", 'Fix the login page.'],
  ['one of two "don\'t"s', "fix the login page, don't touch the database and don't add new libraries", 'Fix the login page. Do not add new libraries.'],
  ['a limit after "and"', "fix the login page and don't touch the database", 'Fix the login page.'],
  ['a "don\'t" hidden by "only"', "fix the login page, don't touch the database", 'Fix only the login page.'],
  ['a limit the model claims it kept', "fix the login page, don't touch the database", 'Fix the login page.', [["don't touch the database", 'Do not modify the database']]],
  ['a Hindi limit the model claims it kept', 'mobile menu theek karo, desktop mat chhedna', 'Mobile menu theek karo.', [['desktop mat chhedna', 'desktop unchanged']]],
  ['a decimal point', 'set the timeout to 1.5 seconds for uploads', 'Set the upload timeout to 15 seconds.'],
]
for (const [label, rough, bad, limits] of reject) {
  await probe(`Rejects a rewrite that lost ${label}`, async () => {
    const out = await host([say(bad, limits), say(bad, limits)]).send(rough)
    return out.text === bad ? 'it was sent to Claude' : ''
  })
}

// Gaps that code alone may not be able to close.
for (const [label, rough, bad, limits] of [
  ['a Hindi limit the model never reported', 'mobile menu theek karo, desktop mat chhedna', 'Mobile menu theek karo.', []],
  ['a limit "kept" by an unrelated word', "fix the login page, don't touch the database", 'Fix the login page.', [["don't touch the database", 'the']]],
]) {
  await probe(`Rejects a rewrite that lost ${label}`, async () => {
    const out = await host([say(bad, limits), say(bad, limits)]).send(rough)
    return out.text === bad ? 'it was sent to Claude' : ''
  }, 'warn')
}

// Code and pasted text.
const code = '```js\nconst a = "$& $1 $`"\n```'
await probe('Keeps a code block byte for byte', async () => {
  const out = await host([say('Fix the crash in this code:\n[[BLOCK_1]]')]).send('why does this thing crash\n' + code)
  return out.text.includes(code) && !out.text.includes('[[BLOCK') && out.text.startsWith('Fix') ? '' : 'the block was changed or the rewrite was not used'
})
await probe('Puts back a code block that the rewrite left out', async () => {
  const good = 'Fix the crash in the attached code.'
  const h = host([say(good), say(good)])
  const out = await h.send('why does this thing crash\n' + code)
  return out.text.startsWith(good) && out.text.includes(code) ? '' : `the rewrite was thrown away after ${h.requests.length} model calls instead`
})
await probe('Leaves a message that is only code blocks alone', async () => {
  const text = [code, code, code].join('\n')
  const h = host([say('WRONG [[BLOCK_1]] [[BLOCK_2]] [[BLOCK_3]]')])
  const out = await h.send(text)
  return out.text === text && !h.requests.length ? '' : 'it called the model although there are no words to sharpen'
})

// Controls.
await probe('Turning it off lasts into a new session', async () => {
  const store = new Map()
  await host([], { store }).command('sharpen', 'off')
  const h = host([say('WRONG')], { store })
  return (await h.send(ROUGH)).text === ROUGH && !h.requests.length ? '' : 'it was still on'
})
await probe('"raw:" skips one prompt', async () => {
  const h = host([say('WRONG')])
  return (await h.send('raw: ' + ROUGH)).text === ROUGH && !h.requests.length ? '' : 'it was rewritten'
})
await probe('"off" still holds, and says so, when it cannot be saved', async () => {
  const h = host([say('WRONG')], { fail: { store: true } })
  const out = await h.command('sharpen', 'off')
  if ((await h.send(ROUGH)).text !== ROUGH || h.requests.length) return 'prompts are still rewritten'
  return /could not be saved|this session only/i.test(out.text ?? '') ? '' : 'the user is not told it was not saved'
})

await probe('Turning it off and on again works, in any letter case', async () => {
  const store = new Map()
  const h = host([say('Fix the login page.')], { store })
  await h.command('sharpen', ' OFF ')
  if ((await h.send('fix the login page')).text !== 'fix the login page' || h.requests.length) return 'off did not hold'
  await h.command('sharpen', 'On')
  return (await h.send('fix the login page')).text === 'Fix the login page.' ? '' : 'it stayed off'
})

// Choosing the rewriting model.
const used = async (h, i = 0) => { await h.send('fix the login page'); return h.requests[i]?.model }
await probe('A chosen model is used, and lasts into a new session', async () => {
  const store = new Map()
  const h = host([], { store })
  await h.command('sharpen', 'model  SONNET')
  const [now, later] = [await used(h), await used(host([], { store }))]
  return now === 'sonnet' && later === 'sonnet' ? '' : `it used ${now}, then ${later}`
})
await probe('Switching back to haiku works, over a sonnet setting', async () => {
  const store = new Map()
  const h = host([], { store, options: { model: 'sonnet' } })
  await h.command('sharpen', 'model haiku')
  const now = await used(h)
  return now === 'haiku' ? '' : `it used ${now}`
})
for (const args of ['model', 'model gpt', 'model sonnet please']) {
  await probe(`"/sharpen ${args}" changes nothing`, async () => {
    const h = host([])
    const out = await h.command('sharpen', args)
    if (/now rewritten/i.test(out.text ?? '')) return 'it claims to have switched'
    const now = await used(h)
    return now === 'haiku' ? '' : `it switched to ${now}`
  })
}
await probe('Model and on/off choices do not disturb each other', async () => {
  const store = new Map()
  const h = host([], { store })
  await h.command('sharpen', 'off')
  await h.command('sharpen', 'model sonnet')
  await h.send(ROUGH)
  if (h.requests.length) return 'choosing a model turned it back on'
  await h.command('sharpen', 'on')
  const now = await used(h)
  return now === 'sonnet' ? '' : `turning it on switched to ${now}`
})
await probe('A damaged saved model falls back to the default', async () => {
  const now = await used(host([], { store: new Map([['model', { x: 1 }]]) }))
  return now === 'haiku' ? '' : `it used ${now}`
})
await probe('A choice that cannot be saved holds for the session, and a later one replaces it', async () => {
  const fail = { store: true }
  const h = host([], { fail })
  const out = await h.command('sharpen', 'model sonnet')
  if (!/this session only/i.test(out.text ?? '')) return 'the user is not told it was not saved'
  if ((await used(h)) !== 'sonnet') return 'it did not hold'
  fail.store = false
  await h.command('sharpen', 'model haiku')
  const now = await used(h, 1)
  return now === 'haiku' ? '' : `it stayed on ${now}`
})

// Preview.
await probe('A preview names the model and the time, and that line never reaches Claude', async () => {
  const h = host([say('Fix the login page.'), say('Fix the login page.')], { store: new Map([['model', 'sonnet']]) })
  const shown = await h.command('sharpen-preview', 'login page is broken fix it')
  if (!/\(sonnet, \d+\.\d seconds\)$/.test(shown.text ?? '')) return 'the line is missing'
  const out = await h.send('login page is broken fix it')
  return out.text === 'Fix the login page.' ? '' : 'the sent prompt differs from the rewrite'
})
await probe('A failed preview also shows the time', async () => {
  const shown = await host([]).command('sharpen-preview', 'login page is broken fix it')
  return /No rewrite/.test(shown.text ?? '') && /seconds\)$/.test(shown.text) ? '' : 'it does not'
})

// Own overhead, without the model's time.
const h = host(Array(200).fill(say('Reduce orders list load time for 5000 orders. Do not change the design.', [['dont change how it looks', 'Do not change the design']])))
const long = 'fix the orders page and ' .repeat(330)
await h.send(ROUGH)
const time = async text => { const t = performance.now(); for (let i = 0; i < 20; i++) await h.send(text); return (performance.now() - t) / 20 }
const [short, big] = [await time(ROUGH), await time(long)]
add(big > 50 ? 'warn' : 'pass', `The tool's own code takes ${short.toFixed(1)} ms per prompt, ${big.toFixed(1)} ms for a very long one (the model's time comes on top)`)
const r = h.requests[0]
add('info', `Each rewrite sends about ${Math.round((r.system.length + r.prompt.length) / 4)} tokens to ${r.model}, and the user waits up to ${h.requests[0].timeoutMs / 1000} s for the first try`)

console.log(JSON.stringify(rows))
