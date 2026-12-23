import { lift, preview, restore, wordsOnly } from './lib/blocks.js'
import { FORCE_PREFIX, decide } from './lib/decide.js'
import { findLosses, findUnreported } from './lib/fidelity.js'
import {
  SCHEMA, buildPrompt, isBloated, numberedChoices, originalNote, readReply, recentTurns,
} from './lib/rewrite.js'

const FIRST_TRY_MS = 20000
const RETRY_MS = 12000

// The models /sharpen model can switch to
const MODELS = ['haiku', 'sonnet']

// Longer briefs are cut in the band above the prompt box; /sharpen last has it all
const BAND_CHARS = 700

const USAGE = [
  '/sharpen last: show the last prompt as you typed it and as Claude received it',
  '/sharpen on: rewrite every prompt',
  '/sharpen off: send prompts as typed',
  '/sharpen model sonnet: rewrite more carefully; /sharpen model haiku: rewrite faster',
  '/sharpen-preview <text>: show the rewrite without sending it',
  'Start a prompt with raw: to skip the rewrite once, or sharpen: to force it once.',
].join('\n')

// Why a prompt that should have been rewritten went out as typed
const FAILURES = {
  'no-instructions': 'instructions.txt could not be read',
  'no-answer': 'the rewriting model did not answer',
  'bad-reply': 'the rewriting model gave an unusable reply',
  'lost-details': 'the rewrite dropped details you gave',
  bloated: 'the rewrite was padded',
}

async function isEnabled($, options, session) {
  if (session.choice !== undefined) return session.choice
  try {
    const saved = await $.store.get('enabled')
    if (typeof saved === 'boolean') return saved
  } catch {
    // An unreadable store falls back to the configured default
  }
  return options.auto_sharpen !== false
}

async function chosenModel($, options, session) {
  if (session.model !== undefined) return session.model
  try {
    const saved = await $.store.get('model')
    if (MODELS.includes(saved)) return saved
  } catch {
    // An unreadable store falls back to the configured model
  }
  return String(options.model || '').trim() || 'haiku'
}

/** Remembers a choice across sessions. Returns words to add to the answer if it could only be kept for this one. */
async function remember($, session, sessionKey, storeKey, value) {
  session[sessionKey] = value
  try {
    await $.store.set(storeKey, value)
    // Saved, so read it from the store and follow changes made in other sessions
    session[sessionKey] = undefined
    return ''
  } catch {
    return ' for this session only, because the choice could not be saved'
  }
}

async function readMessages($) {
  try {
    const messages = await $.session.messages()
    return Array.isArray(messages) ? messages : []
  } catch {
    return []
  }
}

async function readInstructions($) {
  try {
    return (await $.fs.read(`${$.plugin.root}/instructions.txt`)).trim()
  } catch {
    return ''
  }
}

/** Resolves to { status: 'rewritten', text, note }, { status: 'unchanged' } or { status: 'failed', reason }. */
async function sharpen($, text, { model, attachmentCount }) {
  const system = await readInstructions($)
  if (!system) return { status: 'failed', reason: 'no-instructions' }
  const { prose, blocks } = lift(text)
  const words = wordsOnly(prose, blocks)
  const messages = await readMessages($)
  const turns = recentTurns(messages)
  const choiceCount = numberedChoices(messages)
  const previews = blocks.map(preview)
  let losses = []
  let unreported = []
  let isRetry = false

  for (const timeoutMs of [FIRST_TRY_MS, RETRY_MS]) {
    let answer
    try {
      answer = await $.model.complete({
        model,
        system,
        prompt: buildPrompt({ prose, previews, turns, attachmentCount, losses, unreported }),
        schema: SCHEMA,
        maxTokens: 4096,
        effort: 'low',
        timeoutMs,
      })
    } catch {
      return { status: 'failed', reason: 'no-answer' }
    }
    if (!answer.isAnswered) return { status: 'failed', reason: 'no-answer' }

    const reply = readReply(answer.text)
    if (!reply) return { status: 'failed', reason: 'bad-reply' }
    if (reply.action === 'unchanged') return { status: 'unchanged' }
    if (isBloated(prose, reply.prompt)) return { status: 'failed', reason: 'bloated' }

    const { orders, maybe } = findUnreported(words, reply.limits)
    losses = [...findLosses(words, reply.prompt, reply.limits, choiceCount), ...orders]
    unreported = maybe
    // Asked twice, the model stands by its reading that nothing was forbidden there
    if (losses.length === 0 && (unreported.length === 0 || isRetry)) {
      return { status: 'rewritten', text: restore(reply.prompt, blocks), note: originalNote(prose) }
    }
    isRetry = true
  }
  return { status: 'failed', reason: 'lost-details' }
}

export function register(on, options) {
  // Holds the /sharpen choices for this session when they can't be saved
  const session = { choice: undefined, model: undefined }
  // What the band above the prompt box says about the latest prompt, and the last rewrite.
  // The app can go on showing a message as typed, so the band is where the rewrite is seen.
  let band
  let last
  const minWords = Number(options.min_words) || 3

  on('session.start', async ($, e, next) => {
    try {
      await $.command.register({
        name: 'sharpen',
        description: 'Turn prompt sharpening on or off, pick its model, or show the last rewrite',
        argumentHint: '[on|off|last|model haiku|model sonnet]',
      })
      await $.command.register({
        name: 'sharpen-preview',
        description: 'Show how a prompt would be rewritten, without sending it',
        argumentHint: '<rough prompt>',
      })
    } catch (error) {
      $.ui.log('Could not add the sharpen commands: ' + error.message)
    }
    return next(e)
  })

  on('prompt.submit', async ($, e, next) => {
    const { prose, blocks } = lift(e.text)
    const choice = decide(
      { text: e.text, command: e.command, isMeta: e.isMeta, origin: e.origin?.kind, prose: wordsOnly(prose, blocks) },
      { enabled: await isEnabled($, options, session), minWords },
    )
    if (choice.action === 'pass') {
      if (band && choice.reason !== 'not-typed') {
        band = undefined
        $.ui.invalidate('ui.render')
      }
      return next(choice.text === e.text ? e : { ...e, text: choice.text })
    }

    band = { title: 'Sharpening your prompt…' }
    $.ui.invalidate('ui.render')
    const model = await chosenModel($, options, session)
    const result = await sharpen($, choice.text, { model, attachmentCount: e.attachments?.length ?? 0 })
    if (result.status === 'rewritten') {
      last = { typed: choice.text, sent: result.text }
      band = { title: 'Claude received this in place of your message:', body: result.text }
    } else {
      band = {
        title: 'Sent as typed: ' + (result.status === 'failed' ? FAILURES[result.reason] : 'it was already clear') + '.',
      }
    }
    $.ui.invalidate('ui.render')
    if (result.status === 'rewritten') {
      return next({ ...e, text: result.text, context: [...(e.context ?? []), result.note] })
    }
    if (result.status === 'failed') $.ui.toast('Sent as typed: ' + FAILURES[result.reason] + '.')
    return next(choice.text === e.text ? e : { ...e, text: choice.text })
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (!band || e.props.hasSurvey) return next(e)
    const { Box, Button, Text } = $.ui.resolve(e)
    const { title, body } = band
    const children = [Text({ bold: true, children: [title] })]
    if (body) {
      const isCut = body.length > BAND_CHARS
      children.push(Text({ children: [isCut ? body.slice(0, BAND_CHARS) + '… (/sharpen last shows all of it)' : body] }))
    }
    children.push(Button({
      key: 'hide',
      label: 'Hide',
      onPress: () => {
        band = undefined
        $.ui.invalidate('ui.render')
      },
    }))
    return Box({ flexDirection: 'column', children })
  })

  on('command.run', { command: 'sharpen' }, async ($, e) => {
    const word = e.args.trim().toLowerCase()
    if (word === 'last') {
      const text = last
        ? 'You typed:\n' + last.typed + '\n\nClaude received:\n' + last.sent
        : 'No prompt has been rewritten in this session yet.'
      return { text, isTextDisplayOnly: true }
    }
    if (word === 'on' || word === 'off') {
      const scope = await remember($, session, 'choice', 'enabled', word === 'on')
      return { text: 'Prompt sharpening is ' + word + scope + '.', isTextDisplayOnly: true }
    }
    if (/^model\b/.test(word)) {
      const name = word.slice('model'.length).trim()
      if (!MODELS.includes(name)) {
        return { text: 'Choose /sharpen model haiku or /sharpen model sonnet.', isTextDisplayOnly: true }
      }
      const scope = await remember($, session, 'model', 'model', name)
      return { text: 'Prompts are now rewritten with ' + name + scope + '.', isTextDisplayOnly: true }
    }
    const state = (await isEnabled($, options, session)) ? 'on' : 'off'
    return { text: 'Prompt sharpening is ' + state + ', using ' + (await chosenModel($, options, session)) + '.\n' + USAGE, isTextDisplayOnly: true }
  })

  on('command.run', { command: 'sharpen-preview' }, async ($, e) => {
    const text = e.args.replace(FORCE_PREFIX, '').trim()
    if (!text) return { text: 'Usage: /sharpen-preview <rough prompt>', isTextDisplayOnly: true }
    const model = await chosenModel($, options, session)
    const startedAt = Date.now()
    const result = await sharpen($, text, { model, attachmentCount: 0 })
    const timing = '\n\n(' + model + ', ' + ((Date.now() - startedAt) / 1000).toFixed(1) + ' seconds)'
    if (result.status === 'rewritten') return { text: result.text + timing, isTextDisplayOnly: true }
    if (result.status === 'unchanged') {
      return { text: 'This prompt is already clear, so it would be sent as typed.' + timing, isTextDisplayOnly: true }
    }
    return { text: 'No rewrite: ' + FAILURES[result.reason] + '. It would be sent as typed.' + timing, isTextDisplayOnly: true }
  })
}
