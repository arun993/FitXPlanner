/**
 * The assistant's replies are plain text with short "- " lists (the backend's prompt asks
 * for that). They are turned into paragraphs, lists and bold text here, never into HTML,
 * so a reply cannot inject markup.
 */

export type Inline = { text: string; bold: boolean }

export type Block =
  { kind: 'paragraph'; lines: Inline[][] } | { kind: 'list'; ordered: boolean; items: Inline[][] }

const BULLET = /^\s*[-*•]\s+(.*)$/
const NUMBERED = /^\s*\d+[.)]\s+(.*)$/

/** "**Soya chunks** are cheap" -> bold "Soya chunks", then " are cheap". */
export function inline(text: string): Inline[] {
  const parts: Inline[] = []
  const pattern = /\*\*(.+?)\*\*/g
  let last = 0
  for (const match of text.matchAll(pattern)) {
    const start = match.index ?? 0
    if (start > last) parts.push({ text: text.slice(last, start), bold: false })
    parts.push({ text: match[1], bold: true })
    last = start + match[0].length
  }
  if (last < text.length) parts.push({ text: text.slice(last), bold: false })
  return parts.length ? parts : [{ text, bold: false }]
}

export function toBlocks(text: string): Block[] {
  const blocks: Block[] = []
  for (const line of text.replace(/\r\n?/g, '\n').split('\n')) {
    const bullet = BULLET.exec(line)
    const numbered = bullet ? null : NUMBERED.exec(line)
    const item = bullet ?? numbered
    const last = blocks.at(-1)
    if (item) {
      const ordered = numbered !== null
      if (last?.kind === 'list' && last.ordered === ordered) last.items.push(inline(item[1]))
      else blocks.push({ kind: 'list', ordered, items: [inline(item[1])] })
    } else if (!line.trim()) {
      blocks.push({ kind: 'paragraph', lines: [] })
    } else if (last?.kind === 'paragraph') {
      last.lines.push(inline(line.trim()))
    } else {
      blocks.push({ kind: 'paragraph', lines: [inline(line.trim())] })
    }
  }
  return blocks.filter((block) => block.kind === 'list' || block.lines.length > 0)
}

/** Questions from the brief, offered before the first message. */
export const SUGGESTIONS = [
  'How can I complete my protein target within ₹100?',
  'Suggest an alternative to paneer.',
  'Why am I not gaining weight?',
  'How much protein do I need daily?',
  'Suggest a vegetarian high-protein breakfast.',
  'Help me understand my calorie requirements.',
]
