// Stands in for Claude Code so the mod's real hooks run under plain Node.
import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { register } from '../hooks/register.js'

export function createHost({ options = {}, replies = [], messages = [], store = {}, deny = {} } = {}) {
  const hooks = []
  const log = { requests: [], toasts: [], commands: [], logs: [] }
  const saved = new Map(Object.entries(store))
  const queue = [...replies]

  const $ = {
    plugin: { root: fileURLToPath(new URL('..', import.meta.url)).replace(/\/$/, '') },
    fs: {
      read: async path => {
        if (deny.fs) throw new Error('read refused')
        return readFile(path, 'utf8')
      },
    },
    store: {
      get: async key => {
        if (deny.store) throw new Error('store unavailable')
        return saved.get(key)
      },
      set: async (key, value) => {
        if (deny.store) throw new Error('store unavailable')
        saved.set(key, value)
      },
    },
    session: { messages: async () => messages },
    command: { register: async spec => void log.commands.push(spec) },
    ui: {
      invalidate: () => {},
      resolve: () => Object.fromEntries(
        ['Box', 'Button', 'Text'].map(type => [type, ({ children = [], ...props }) => ({ type, props, children })]),
      ),
      toast: text => void log.toasts.push(text), log: text => void log.logs.push(text),
    },
    model: {
      complete: async request => {
        log.requests.push(request)
        const reply = queue.shift()
        if (reply === undefined) return { isAnswered: false, reason: 'api-error' }
        if (reply instanceof Error) throw reply
        return { isAnswered: true, text: typeof reply === 'string' ? reply : JSON.stringify(reply) }
      },
    },
  }

  const defaults = { auto_sharpen: true, model: 'haiku', min_words: 3 }
  register((event, matcher, hook) => {
    hooks.push(typeof matcher === 'function' ? { event, matcher: {}, hook: matcher } : { event, matcher, hook })
  }, { ...defaults, ...options })

  const fire = async (event, e, core) => {
    const entry = hooks.find(h => h.event === event && Object.entries(h.matcher).every(([k, v]) => e[k] === v))
    return entry ? entry.hook($, e, core) : core(e)
  }

  return {
    log,
    /** What the band above the prompt box draws, or undefined. */
    band: (props = {}) =>
      fire('ui.render', { component: 'AbovePrompt', props: { hasSurvey: false, ...props } }, async () => undefined),
    start: () => fire('session.start', {}, async () => ({ cwd: '/work' })),
    command: (command, args = '') => fire('command.run', { command, args, origin: { kind: 'composer' } }, async () => ({})),
    submit: (text, extra = {}) =>
      fire('prompt.submit', { text, wait: false, origin: { kind: 'composer' }, ...extra }, async e => ({
        text: e.text, context: e.context, origin: e.origin,
      })),
  }
}
