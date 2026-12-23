import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createHost } from '../dev/fake-host.mjs'
import { lift, restore } from '../hooks/lib/blocks.js'
import { findLosses, findUnreported } from '../hooks/lib/fidelity.js'

const rewrite = (prompt, limits = []) => ({ action: 'rewrite', prompt, limits })
const ROUGH = 'the login thing breaks when lots of people use it, fix it'
const SHARP = 'Fix the login failure that occurs under concurrent load.'

test('a rough prompt is replaced and the original goes along as context', async () => {
  const host = createHost({ replies: [rewrite(SHARP)] })
  const out = await host.submit(ROUGH, { context: ['earlier'] })
  assert.equal(out.text, SHARP)
  assert.equal(out.context[0], 'earlier')
  assert.match(out.context[1], /login thing breaks/)
  assert.equal(host.log.requests[0].model, 'haiku')
})

const untouched = [
  ['a one-word reply', 'yes', {}],
  ['a short go-ahead', 'ok do it please', {}],
  ['two words', 'fix login', {}],
  ['empty text', '', {}],
  ['whitespace', '  \n ', {}],
  ['a slash command', '/review the whole diff now', { command: { name: 'review', args: '' } }],
  ['a notification', ROUGH, { origin: { kind: 'task-notification' } }],
  ['another plugin', ROUGH, { origin: { kind: 'plugin', name: 'x' } }],
  ['a message wrapped by another app', '<wake reason="x">\n' + ROUGH + '\n</wake>', {}],
  ['a hidden prompt', ROUGH, { isMeta: true }],
  ['a huge prompt', 'word '.repeat(5000), {}],
]
for (const [name, text, extra] of untouched) {
  test('passes through without a model call: ' + name, async () => {
    const host = createHost({ replies: [rewrite('WRONG')] })
    const out = await host.submit(text, extra)
    assert.equal(out.text, text)
    assert.equal(out.context, undefined)
    assert.equal(host.log.requests.length, 0)
  })
}

test('raw: skips once and is removed', async () => {
  const host = createHost({ replies: [rewrite('WRONG')] })
  assert.equal((await host.submit('raw: ' + ROUGH)).text, ROUGH)
  assert.equal(host.log.requests.length, 0)
})

test('sharpen: works while the tool is off and on short prompts', async () => {
  const host = createHost({ options: { auto_sharpen: false }, replies: [rewrite(SHARP)] })
  assert.equal((await host.submit(ROUGH)).text, ROUGH)
  assert.equal((await host.submit('sharpen: fix login')).text, SHARP)
})

test('the band shows what Claude received, until it is hidden', async () => {
  const host = createHost({ replies: [rewrite(SHARP), { action: 'unchanged', prompt: '', limits: [] }] })
  assert.equal(await host.band(), undefined)
  await host.submit(ROUGH)
  const band = await host.band()
  assert.equal(band.children[1].children[0], SHARP)
  assert.equal(await host.band({ hasSurvey: true }), undefined)
  band.children.at(-1).props.onPress()
  assert.equal(await host.band(), undefined)
  await host.submit(ROUGH)
  assert.match((await host.band()).children[0].children[0], /already clear/)
  await host.submit('yes')
  assert.equal(await host.band(), undefined)
})

test('/sharpen last shows both wordings', async () => {
  const host = createHost({ replies: [rewrite(SHARP)] })
  assert.match((await host.command('sharpen', 'last')).text, /No prompt/)
  await host.submit(ROUGH)
  const { text } = await host.command('sharpen', 'last')
  assert.ok(text.includes(ROUGH) && text.includes(SHARP))
})

test('a mistyped command is sharpened without its prefix', async () => {
  const host = createHost({ replies: [rewrite(SHARP)] })
  assert.equal((await host.submit('/sharpen-I want the login fixed')).text, SHARP)
  assert.ok(host.log.requests[0].prompt.includes('<message>\nI want the login fixed'))
})

test('/sharpen off and on are remembered', async () => {
  const host = createHost({ replies: [rewrite(SHARP)] })
  assert.match((await host.command('sharpen', 'off')).text, /is off/)
  assert.equal((await host.submit(ROUGH)).text, ROUGH)
  assert.match((await host.command('sharpen')).text, /is off/)
  await host.command('sharpen', 'ON ')
  assert.equal((await host.submit(ROUGH)).text, SHARP)
})

test('/sharpen model switches the model and is remembered', async () => {
  const host = createHost({ replies: [rewrite(SHARP), rewrite(SHARP)] })
  assert.match((await host.command('sharpen', 'model sonnet')).text, /sonnet\.$/)
  await host.submit(ROUGH)
  assert.equal(host.log.requests[0].model, 'sonnet')
  assert.match((await host.command('sharpen')).text, /using sonnet/)
  assert.match((await host.command('sharpen', 'model gpt')).text, /haiku or/)
  await host.submit(ROUGH)
  assert.equal(host.log.requests[1].model, 'sonnet')
  const saved = createHost({ store: { model: 'sonnet' }, replies: [rewrite(SHARP)] })
  await saved.submit(ROUGH)
  assert.equal(saved.log.requests[0].model, 'sonnet')
  const broken = createHost({ deny: { store: true }, replies: [rewrite(SHARP)] })
  assert.match((await broken.command('sharpen', 'model sonnet')).text, /this session only/)
  await broken.submit(ROUGH)
  assert.equal(broken.log.requests[0].model, 'sonnet')
})

test('/sharpen-preview shows the rewrite', async () => {
  const host = createHost({ replies: [rewrite(SHARP)] })
  const { text } = await host.command('sharpen-preview', ROUGH)
  assert.ok(text.startsWith(SHARP + '\n\n'))
  assert.match(text, /\(haiku, \d+\.\d seconds\)$/)
  assert.match((await host.command('sharpen-preview', ' ')).text, /Usage/)
})

for (const [name, replies] of [
  ['no answer', []],
  ['a thrown error', [new Error('blocked')]],
  ['prose in place of JSON', ['Sure, here you go']],
  ['cut-off JSON', ['{"action":"rewrite","prompt":"Fix']],
  ['a padded rewrite', [rewrite('x '.repeat(4000))]],
  ['an unchanged verdict', [{ action: 'unchanged', prompt: '' }]],
]) {
  test('sends the original after ' + name, async () => {
    const host = createHost({ replies })
    const out = await host.submit(ROUGH)
    assert.equal(out.text, ROUGH)
    assert.equal(out.context, undefined)
  })
}

test('a rewrite that loses a detail is retried, then given up', async () => {
  const text = "speed up src/api/users.ts to under 200ms but don't touch the auth part"
  const good = 'Reduce latency of src/api/users.ts to under 200 ms. Do not modify authentication.'
  const retried = createHost({ replies: [rewrite('Reduce API latency.'), rewrite(good, [{ said: "don't touch the auth part", kept: 'Do not modify authentication' }])] })
  assert.equal((await retried.submit(text)).text, good)
  assert.match(retried.log.requests[1].prompt, /src\/api\/users\.ts/)
  const failed = createHost({ replies: [rewrite('Reduce latency.'), rewrite('Reduce latency.')] })
  assert.equal((await failed.submit(text)).text, text)
  assert.match(failed.log.toasts[0], /dropped details/)
})

test('code blocks and pasted text come back byte for byte', async () => {
  const code = '```js\nconst a = "$& $1 [[x]]"\n```'
  const paste = '<pasted_content id="a1">\nTypeError: x\n</pasted_content id="a1">'
  const host = createHost({ replies: [rewrite('Fix the crash in [[BLOCK_1]] now.')] })
  const out = await host.submit('why does this thing crash\n' + code + '\nlog here\n' + paste)
  assert.ok(out.text.startsWith('Fix the crash in'), 'the rewrite is used')
  assert.ok(out.text.includes(code))
  assert.ok(out.text.includes(paste), 'a dropped block is appended')
})

test('lift and restore are inverse when markers stay in place', () => {
  const text = 'a [[BLOCK_1]] b\n~~~\nx\n~~~\nend'
  const { prose, blocks } = lift(text)
  assert.equal(restore(prose, blocks), text)
})

test('fidelity check', () => {
  assert.deepEqual(findLosses('use 2 agents', 'Run two agents'), [])
  assert.deepEqual(findLosses('keep it under 50ms', 'Latency below 50 ms'), [])
  assert.deepEqual(findLosses('my mom is turning 60', 'Plan a 60th birthday'), [])
  assert.deepEqual(findLosses('my mom is turning 60', 'Plan a 61st birthday'), ['60'])
  assert.deepEqual(findLosses('port 8080', 'the port'), ['8080'])
  assert.deepEqual(findLosses('rename getUser to fetch_user', 'Rename the function'), ['getUser', 'fetch_user'])
})

test('good rewrites are not rejected', () => {
  for (const [before, after, limits] of [
    ['the menu is broken.please fix it', 'Repair the menu.'],
    ['PLEASE FIX THE LOGIN PAGE', 'Repair the sign-in page.'],
    ['handle 5000 users', 'Support 5,000 users'],
    ['handle 5k users', 'Support 5,000 users'],
    ['1. fix menu\n2. fix footer', 'Repair the menu and footer.'],
    ['-fix the menu\n-fix footer', 'Repair both.'],
    ["it doesn't load and i don't know why", 'Diagnose the load failure.'],
    ["don’t change the design", 'Preserve the current design.', [{ said: "don't change the design", kept: 'Preserve the current design' }]],
    ['desktop mat chhedna', 'Leave desktop as is.', [{ said: 'desktop mat chhedna', kept: 'Leave desktop as is' }]],
  ]) assert.deepEqual(findLosses(before, after, limits), [], before)
})

test('lost limits are caught', () => {
  const two = "tidy the page, don't touch the css and don't rename files"
  const css = { said: "don't touch the css", kept: 'Leave the CSS as is' }
  assert.equal(findLosses(css.said, 'Fix the css', [{ said: css.said, kept: 'the' }]).length, 1)
  assert.deepEqual(findUnreported(two, [css]), { orders: ["and don't rename files"], maybe: [] })
  assert.equal(findUnreported(two, [{ said: two, kept: css.kept }]).orders.length, 1)
  assert.equal(findUnreported("don't touch the css", []).orders.length, 1)
  for (const [text, orders, maybe] of [
    ['fix the login page and don\'t touch the database', 1, 0],
    ['never log passwords', 1, 0],
    ['fix the login page, it should not use cookies', 1, 0],
    ["it shouldn't crash", 0, 1],
    ['speed it up without changing the api', 1, 0],
    ["i click it and don't see anything", 0, 1],
    ['the page never loads', 0, 1],
    ['it closes without saving my text', 0, 1],
  ]) {
    const found = findUnreported(text, [])
    assert.deepEqual([found.orders.length, found.maybe.length], [orders, maybe], text)
  }
  for (const [text, limits] of [['fix it.dont touch the css', [css]], ["it breaks, don't know why", []]]) {
    assert.deepEqual(findUnreported(text, limits), { orders: [], maybe: [] })
  }
  assert.equal(findLosses("don't touch the css", 'Fix it', [css]).length, 1)
  assert.equal(findLosses('desktop mat chhedna', 'Fix it', [{ said: 'desktop mat chhedna', kept: 'Leave desktop' }]).length, 1)
})

test('an unreported "never" costs one retry, then the rewrite is accepted', async () => {
  const host = createHost({ replies: [rewrite('Fix the orders page load.'), rewrite('Fix the orders page load.')] })
  assert.equal((await host.submit('the orders page spins and never loads')).text, 'Fix the orders page load.')
  assert.match(host.log.requests[1].prompt, /reported no limit[\s\S]*never loads/)
})

test('an answer to a numbered list may name the items instead', async () => {
  const messages = [{ role: 'assistant', text: 'Options:\n1. Cache it\n2. Add an index\n3. Paginate', toolUses: [] }]
  const good = rewrite('Add the index and paginate. Do not add caching.', [{ said: 'skip the first', kept: 'Do not add caching' }])
  const answer = 'ok do 2 and 3, skip the first'
  assert.equal((await createHost({ messages, replies: [good] }).submit(answer)).text, good.prompt)
  assert.equal((await createHost({ replies: [good, good] }).submit(answer)).text, answer)
  const inline = [{ role: 'assistant', text: 'Three options: (1) cache it, (2) add an index, (3) paginate.', toolUses: [] }]
  assert.equal((await createHost({ messages: inline, replies: [good] }).submit(answer)).text, good.prompt)
  const figure = 'do the second one, load in 2 seconds'
  assert.equal((await createHost({ messages, replies: [good, good] }).submit(figure)).text, figure)
})

test('code with no words around it is sent as typed', async () => {
  const text = '```\na\n```\n```\nb\n```\n```\nc\n```'
  const host = createHost({ replies: [rewrite('WRONG')] })
  assert.equal((await host.submit(text)).text, text)
  assert.equal(host.log.requests.length, 0)
})

test('/sharpen off holds for the session when it cannot be saved', async () => {
  const host = createHost({ deny: { store: true }, replies: [rewrite('WRONG')] })
  assert.match((await host.command('sharpen', 'off')).text, /this session only/)
  assert.equal((await host.submit(ROUGH)).text, ROUGH)
})

test('a broken store does not block the prompt', async () => {
  const host = createHost({ deny: { store: true }, replies: [rewrite(SHARP)] })
  assert.equal((await host.submit(ROUGH)).text, SHARP)
})

test('unreadable instructions send the original', async () => {
  const host = createHost({ deny: { fs: true }, replies: [rewrite('WRONG')] })
  assert.equal((await host.submit(ROUGH)).text, ROUGH)
  assert.match(host.log.toasts[0], /instructions/)
})

test('both commands are registered', async () => {
  const host = createHost()
  await host.start()
  assert.deepEqual(host.log.commands.map(c => c.name), ['sharpen', 'sharpen-preview'])
})
