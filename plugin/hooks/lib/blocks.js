// Code and pasted text must reach Claude byte for byte, so each block is swapped
// for a marker before the rewrite and put back after it.

const BLOCK =
  /<pasted_content id="([^"]*)">[\s\S]*?<\/pasted_content id="\1">|^([ \t]*)(`{3,}|~{3,})[^\n]*\n[\s\S]*?^[ \t]*\3[ \t]*$/gm
const PREVIEW_CHARS = 600

export function lift(text) {
  // A prefix the text doesn't already contain keeps markers unambiguous
  let tag = 'BLOCK'
  while (text.includes('[[' + tag + '_')) tag += 'X'
  const blocks = []
  const prose = text.replace(BLOCK, whole => {
    const marker = '[[' + tag + '_' + (blocks.length + 1) + ']]'
    blocks.push({ marker, content: whole })
    return marker
  })
  return { prose, blocks }
}

/** The person's own words, with the block markers taken out. */
export function wordsOnly(prose, blocks) {
  return blocks.reduce((text, { marker }) => text.replace(marker, ''), prose)
}

/** Puts blocks back. One the rewrite left out goes at the end, so none is lost. */
export function restore(text, blocks) {
  let out = text
  for (const { marker, content } of blocks) {
    const at = out.indexOf(marker)
    if (at === -1) {
      out += '\n\n' + content
      continue
    }
    const before = out.slice(0, at)
    const after = out.slice(at + marker.length).split(marker).join('')
    // Fences and pasted-text tags only work on lines of their own
    out =
      before + (before && !before.endsWith('\n') ? '\n' : '') +
      content + (after && !after.startsWith('\n') ? '\n' : '') + after
  }
  return out
}

export function preview({ marker, content }) {
  const isCut = content.length > PREVIEW_CHARS
  return marker + ':\n' + content.slice(0, PREVIEW_CHARS) + (isCut ? '\n(cut here)' : '')
}
