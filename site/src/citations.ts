import type { Source } from './api'

const CITATION = /\[(\d+(?:\s*,\s*\d+)*)\]/g
const PREFIX = '#source-'

type Node = { type: string; value?: string; url?: string; children?: Node[] }

const numbersIn = (group = '') => group.split(',').map(Number)

/** The sources an answer cites, in number order. */
export function citedSources(answer: string, sources: Source[]): Source[] {
  const cited = new Set([...answer.matchAll(CITATION)].flatMap((match) => numbersIn(match[1])))
  return sources.filter(({ n }) => cited.has(n)).sort((a, b) => a.n - b.n)
}

/** The number behind a link made by `remarkCitations`, if it is one. */
export function citationNumber(href: string | undefined): number | null {
  return href?.startsWith(PREFIX) ? Number(href.slice(PREFIX.length)) : null
}

/** Turn [1] and [2, 3] into links, leaving code and numbers with no source alone. */
export function remarkCitations({ sources }: { sources: Source[] }) {
  const known = new Set(sources.map(({ n }) => n))

  function split(text: string): Node[] {
    const nodes: Node[] = []
    let end = 0
    for (const match of text.matchAll(CITATION)) {
      const numbers = numbersIn(match[1]).filter((n) => known.has(n))
      if (!numbers.length) continue
      nodes.push({ type: 'text', value: text.slice(end, match.index) })
      for (const n of numbers) {
        nodes.push({
          type: 'link',
          url: `${PREFIX}${n}`,
          children: [{ type: 'text', value: `[${n}]` }],
        })
      }
      end = match.index + match[0].length
    }
    return [...nodes, { type: 'text', value: text.slice(end) }]
  }

  function visit(node: Node) {
    if (!node.children || node.type === 'link') return
    node.children = node.children.flatMap((child) => {
      if (child.type === 'text') return split(child.value ?? '')
      visit(child)
      return [child]
    })
  }
  return visit
}
