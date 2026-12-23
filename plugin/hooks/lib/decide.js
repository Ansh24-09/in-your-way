// Decides, without any model call, whether a submitted prompt should be rewritten.

export const RAW_PREFIX = /^\s*raw:[ \t]*/i
export const FORCE_PREFIX = /^\s*sharpen:[ \t]*/i
export const MAX_PROSE_CHARS = 8000

// Prompts from these places are a person's own words. Notifications, schedules,
// other sessions and other plugins are left alone. The desktop app and `claude -p`
// arrive as "sdk".
const PERSON_ORIGINS = new Set(['composer', 'bridge', 'sdk'])

const REPLY_WORDS = new Set(
  ('yes yeah yep yup no nope nah ok okay k sure fine good great nice cool perfect thanks thank you ' +
    'please go ahead do it that this continue proceed stop wait cancel undo retry again next done ' +
    'looks lgtm right correct exactly agreed approved ship hi hello hey').split(' '),
)

export function countWords(text) {
  // Chinese, Japanese and Thai don't put spaces between words, so count roughly
  // one word for every two characters.
  const unspaced = text.match(/[\u0e00-\u0e7f\u3040-\u30ff\u3400-\u9fff]/g)?.length ?? 0
  const rest = text.replace(/[\u0e00-\u0e7f\u3040-\u30ff\u3400-\u9fff]/g, ' ')
  const spaced = rest.match(/[\p{L}\p{N}][\p{L}\p{N}\p{M}'’_./-]*/gu)?.length ?? 0
  return spaced + Math.ceil(unspaced / 2)
}

export function isPlainReply(text) {
  const words = text.toLowerCase().match(/[\p{L}\p{N}']+/gu) ?? []
  return words.length > 0 && words.length <= 8 && words.every(word => REPLY_WORDS.has(word))
}

/**
 * Returns { action: 'sharpen' | 'pass', reason, text }.
 * `text` is the prompt without a raw: or sharpen: prefix.
 */
export function decide({ text, command, isMeta, origin, prose = text }, { enabled, minWords }) {
  const pass = (reason, out = text) => ({ action: 'pass', reason, text: out })
  if (command) return pass('command')
  if (isMeta || !PERSON_ORIGINS.has(origin)) return pass('not-typed')

  if (RAW_PREFIX.test(text)) {
    const bare = text.replace(RAW_PREFIX, '')
    return bare.trim() ? pass('raw', bare) : pass('empty')
  }
  const isForced = FORCE_PREFIX.test(text)
  const bare = isForced ? text.replace(FORCE_PREFIX, '') : text
  if (!bare.trim()) return pass('empty')
  if (prose.length > MAX_PROSE_CHARS) return pass('too-long', bare)
  if (isForced) return { action: 'sharpen', reason: 'forced', text: bare }

  if (!enabled) return pass('off')
  if (isPlainReply(prose)) return pass('reply')
  if (countWords(prose) < minWords) return pass('short')
  return { action: 'sharpen', reason: 'auto', text: bare }
}
