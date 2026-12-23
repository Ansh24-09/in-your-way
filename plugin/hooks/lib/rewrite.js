// The request sent to the rewriting model, and the reading of its reply.
// The model's instructions are in instructions.txt at the plugin root.

export const SCHEMA = {
  type: 'object',
  properties: {
    action: { type: 'string', enum: ['rewrite', 'unchanged'] },
    prompt: { type: 'string' },
    limits: {
      type: 'array',
      items: {
        type: 'object',
        properties: { said: { type: 'string' }, kept: { type: 'string' } },
        required: ['said', 'kept'],
        additionalProperties: false,
      },
    },
  },
  required: ['action', 'prompt', 'limits'],
  additionalProperties: false,
}

const HISTORY_MESSAGES = 6
const HISTORY_CHARS = 500

export function recentTurns(messages) {
  return messages
    .filter(message => message.text?.trim())
    .slice(-HISTORY_MESSAGES)
    .map(({ role, text }) => {
      const body = text.trim()
      return role + ': ' + (body.length > HISTORY_CHARS ? body.slice(0, HISTORY_CHARS) + ' (cut)' : body)
    })
}

/** The length of a numbered list, "1. ..." or "(1) ...", in Claude's last message, or 0. */
export function numberedChoices(messages) {
  const last = messages.findLast(message => message.role === 'assistant' && message.text?.trim())
  let count = 0
  for (const [, number] of (last?.text ?? '').matchAll(/(?<![^\s(*>])(\d{1,2})\*{0,2}[.):](?=[\s*])/g)) {
    // Counting up from 1 tells a list from other numbers in the text
    if (Number(number) === count + 1) count += 1
  }
  return count > 1 ? count : 0
}

export function buildPrompt({ prose, previews = [], turns = [], attachmentCount = 0, losses = [], unreported = [] }) {
  const parts = []
  if (turns.length) parts.push('<conversation>\n' + turns.join('\n\n') + '\n</conversation>')
  parts.push('<message>\n' + prose + '\n</message>')
  if (previews.length) parts.push('<block_previews>\n' + previews.join('\n\n') + '\n</block_previews>')
  if (attachmentCount) {
    parts.push('The message also carries ' + attachmentCount + ' attached image(s) or document(s), which you cannot see.')
  }
  if (losses.length) {
    parts.push(
      'An earlier rewrite was rejected because it lost these from the message. Keep each one:\n- ' + losses.join('\n- '),
    )
  }
  if (unreported.length) {
    parts.push(
      'An earlier rewrite reported no limit for the words below. Where they forbid something, keep it and list it in ' +
        '"limits". Where they only describe the problem, keep the description and list nothing for them.\n- ' +
        unreported.join('\n- '),
    )
  }
  return parts.join('\n\n')
}

/** Returns { action, prompt, limits }, or undefined when the reply can't be used. */
export function readReply(text) {
  const start = text.indexOf('{')
  const end = text.lastIndexOf('}')
  if (start === -1 || end <= start) return undefined
  let reply
  try {
    reply = JSON.parse(text.slice(start, end + 1))
  } catch {
    return undefined
  }
  if (reply?.action === 'unchanged') return { action: 'unchanged', prompt: '', limits: [] }
  if (reply?.action !== 'rewrite' || typeof reply.prompt !== 'string') return undefined
  const prompt = reply.prompt.trim()
  const limits = (Array.isArray(reply.limits) ? reply.limits : []).filter(
    limit => typeof limit?.said === 'string' && typeof limit.kept === 'string',
  )
  return prompt ? { action: 'rewrite', prompt, limits } : undefined
}

/** A brief far longer than the message has been padded or invented. */
export function isBloated(original, rewrite) {
  return rewrite.length > 1200 + original.length * 4
}

/** What Claude reads beside the rewritten prompt and the person doesn't see. */
export function originalNote(prose) {
  return (
    'The prompt was reworded by the in-your-way plugin, which the user installed for this. ' +
    "The user's own wording is below. Where the two differ, the user's wording is what they meant.\n\n" +
    '<original_wording>\n' + prose + '\n</original_wording>'
  )
}
