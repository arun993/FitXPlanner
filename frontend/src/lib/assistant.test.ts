import { describe, expect, it } from 'vitest'

import { inline, toBlocks } from '@/lib/assistant'

describe('reply text', () => {
  it('splits paragraphs, bullet lists and numbered lists', () => {
    const blocks = toBlocks(
      'Here are two ideas:\n\n- **Soya chunks**, 30 g\n- Moong dal\n\n1. Soak them\n2. Cook\nEnjoy!',
    )
    expect(blocks.map((b) => b.kind)).toEqual(['paragraph', 'list', 'list', 'paragraph'])
    expect(blocks[1]).toEqual({
      kind: 'list',
      ordered: false,
      items: [
        [
          { text: 'Soya chunks', bold: true },
          { text: ', 30 g', bold: false },
        ],
        [{ text: 'Moong dal', bold: false }],
      ],
    })
    expect(blocks[2]).toMatchObject({ kind: 'list', ordered: true })
  })

  it('keeps markup as text', () => {
    expect(toBlocks('<img src=x onerror=alert(1)>')).toEqual([
      { kind: 'paragraph', lines: [[{ text: '<img src=x onerror=alert(1)>', bold: false }]] },
    ])
    expect(inline('a ** b')).toEqual([{ text: 'a ** b', bold: false }])
  })
})
