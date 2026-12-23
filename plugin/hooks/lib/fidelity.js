// Checks that a rewrite kept what the person said. It can't judge meaning, so it
// looks for what is costly to lose: exact names, numbers, and limits. A wrong
// rejection costs the person a second model call, so each pattern stays narrow.

const FILE_TYPES =
  'c|cc|cfg|conf|cpp|cs|css|csv|db|doc|docx|env|gif|go|gz|h|hpp|html?|ini|ipynb|java|jpe?g|js|json|jsx|kt|lock|log|' +
  'lua|md|mjs|cjs|pdf|php|plist|png|pptx?|proto|ps1|py|rb|rs|sass|scala|scss|sh|sql|sqlite|svelte|svg|swift|tex|tf|' +
  'toml|tsx?|txt|vue|wasm|webp|xlsx?|xml|ya?ml|zip'

const LITERALS = [
  /`[^`\n]+`/g, // inline code
  /"[^"\n]{1,200}"/g, // quoted text
  /https?:\/\/[^\s<>"')\]]+/g, // links
  /(?<![\w/.])@[\w./~-]+/g, // @file mentions
  /(?<![\w-])--[a-zA-Z][\w-]*/g, // long flags
  /(?<=[^\s][ \t])-[a-zA-Z]\b(?!-)/g, // short flags, but not list bullets
  /(?<![\w:/.])(?:~|\.{1,2})?\/[\w.@-]+(?:\/[\w.@-]+)*/g, // absolute and dotted paths
  new RegExp('(?<![\\w/])(?:[\\w.@-]+\\/)*[\\w.-]*\\w\\.(?:' + FILE_TYPES + ')\\b', 'gi'), // files
  /\b[a-z]+[A-Z]\w*\b/g, // camelCase
  /\b\w*[a-zA-Z0-9]_[a-zA-Z0-9]\w*\b/g, // snake_case
  /\b(?=[A-Z0-9]*[A-Z])(?=[A-Z0-9]*\d)[A-Z][A-Z0-9]+\b/g, // S3, SHA256
]

const NUMBER = /(?<![\w.])\d+(?:[.:]\d+)*(?!\d|st\b|nd\b|rd\b|th\b)/g
const NUMBER_WORDS =
  'zero one two three four five six seven eight nine ten eleven twelve'.split(' ')

const DONT = "(?:don'?t|do not)(?! (?:know|think|understand|remember|get why|see why))\\b"

// Things people tell Claude not to do. "And don't touch it" is an order, while
// "click and don't see it" and "never loads" describe a bug.
const ACTION =
  '(?:touch|change|edit|modify|alter|add|remove|delete|drop|use|break|move|rename|replace|rewrite|refactor|' +
  'install|upgrade|commit|push|merge|deploy|publish|log|store|send|expose|overwrite|create|include|make|put|run|mess|let)\\b'
const ACTING =
  '(?:touch|chang|edit|modify|alter|add|remov|delet|dropp|us|break|mov|renam|replac|rewrit|refactor|' +
  'install|upgrad|committ|push|merg|deploy|publish|expos|overwrit|creat|mess)ing\\b'

const ORDER = new RegExp(
  '(?:^|[.,;:!?()\\n-]\\s*|\\b(?:but|please|pls|also|so|just|you)\\s+)' + DONT +
    `|\\b(?:and|then|or)\\s+${DONT}\\s+(?:ever\\s+)?${ACTION}|\\b(?:never|should not|shouldn'?t)\\s+${ACTION}|\\bwithout\\s+${ACTING}` +
    "|\\b(?:must|may) not\\b|\\bmustn'?t\\b|\\bavoid\\b",
  'gi',
)
const MAYBE_ORDER = new RegExp(
  `\\b(?:and|then|or)\\s+${DONT}(?!\\s+(?:ever\\s+)?${ACTION})|\\b(?:never|should not|shouldn'?t)\\b(?!\\s+${ACTION})` +
    `|\\bwithout\\s+(?!${ACTING})\\w+ing\\b`,
  'gi',
)

const straighten = text => text.replace(/[’‘]/g, "'").replace(/[“”]/g, '"')
// For comparing quotes: models tidy apostrophes and punctuation when they copy
const fold = text => straighten(text).toLowerCase().replace(/'/g, '').replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ').trim()
const bare = literal => literal.replace(/^[`"]|[`"]$/g, '').replace(/[.,;:!?]+$/, '').trim()

export function literals(text) {
  const found = new Set()
  for (const pattern of LITERALS) {
    for (const match of text.match(pattern) ?? []) if (bare(match)) found.add(bare(match))
  }
  return [...found]
}

function numbers(text) {
  const plain = text
    .replace(/^[ \t]*\d+[.)][ \t]+/gm, '') // list numbering
    .replace(/(?<=\d),(?=\d{3}\b)/g, '') // 5,000
    .replace(/\b(\d+(?:\.\d+)?)k\b/gi, (_, amount) => String(Math.round(Number(amount) * 1000))) // 5k
  return new Set(plain.match(NUMBER) ?? [])
}

// "Do 2 and 3" may answer a numbered list, and a good rewrite then names the items.
// "2 seconds" or "3 users" still counts as a figure to keep.
const FOLLOWS_AS_CHOICE = /^\s*(?:$|[.,;:!?)&+\n-]|(?:and|or|but|then|first|please|skip|only|too|also|not|don'?t|is|are|looks?|sounds?)\b)/i

function isChoice(number, text, choiceCount) {
  if (!/^\d+$/.test(number) || Number(number) < 1 || Number(number) > choiceCount) return false
  const uses = [...text.matchAll(new RegExp('(?<![\\w.])' + number + '(?![\\d.]\\d|\\d)', 'g'))]
  return uses.every(use => FOLLOWS_AS_CHOICE.test(text.slice(use.index + number.length)))
}

function lostNumbers(original, rewrite, choiceCount) {
  const kept = numbers(rewrite.replace(/(\d)(?:st|nd|rd|th)\b/gi, '$1')) // "turning 60" may become "60th birthday"
  return [...numbers(original)].filter(number => {
    if (isChoice(number, original, choiceCount)) return false
    const word = NUMBER_WORDS[Number(number)]
    const isSpelled = word !== undefined && new RegExp('\\b' + word + '\\b', 'i').test(rewrite)
    return !kept.has(number) && !isSpelled
  })
}

/** A `kept` such as "the" proves nothing, so ask for two words, or six letters where words aren't spaced. */
const isPhrase = folded => folded.includes(' ') || folded.length >= 6

/**
 * The model reports each limit as { said, kept }: the person's words, and the words
 * that carry the limit in the rewrite. That lets "don't change the design" become
 * "preserve the design", in any language, while the quotes are still checked here.
 */
function lostLimits(original, rewrite, limits) {
  const before = fold(original)
  const after = fold(rewrite)
  return limits
    .filter(({ said, kept }) => {
      const phrase = fold(kept)
      return fold(said) && before.includes(fold(said)) && !(isPhrase(phrase) && after.includes(phrase))
    })
    .map(({ said }) => said)
}

/**
 * Prohibitions in the message that the model reported no limit for. `orders` are
 * losses. `maybe` holds wordings that can also describe a bug, so they are worth
 * asking the model about once.
 */
export function findUnreported(original, limits) {
  const text = straighten(original)
  const folded = fold(text)
  const covered = []
  for (const { said } of limits) {
    const words = fold(said)
    const start = words ? folded.indexOf(words) : -1
    if (start !== -1) covered.push({ start, end: start + words.length })
  }
  const missing = pattern => [...text.matchAll(pattern)].flatMap(match => {
    const stop = match.index + match[0].length
    const end = fold(text.slice(0, stop)).length
    // One entry answers for one prohibition, so two can't hide behind a single quote
    const at = covered.findIndex(span => span.start < end && span.end >= end)
    if (at !== -1) {
      covered.splice(at, 1)
      return []
    }
    return [text.slice(match.index, stop + 60).replace(/^[^\p{L}]+/u, '').split(/[.;!?\n]/)[0].trim()]
  })
  return { orders: missing(ORDER), maybe: missing(MAYBE_ORDER) }
}

/**
 * Returns what the rewrite lost, as short descriptions. Empty means it passed.
 * `choiceCount` is the length of a numbered list the message may be answering.
 */
export function findLosses(original, rewrite, limits = [], choiceCount = 0) {
  const before = straighten(original)
  const after = straighten(rewrite)
  const afterLower = after.toLowerCase()
  return [
    ...new Set([
      ...literals(before).filter(item => !afterLower.includes(item.toLowerCase())),
      ...lostNumbers(before, after, choiceCount),
      ...lostLimits(before, after, limits),
    ]),
  ]
}
