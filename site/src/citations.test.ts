import { expect, test } from 'vitest'
import type { Source } from './api'
import { citedSources, remarkCitations } from './citations'

const source = (n: number): Source => ({
  n,
  chunk_id: `c${n}`,
  file_id: 'f',
  file_name: 'a.pdf',
  page: n,
})
const sources = [1, 2, 10].map(source)

test('lists only the sources an answer cites', () => {
  expect(citedSources('B [10], A [1]. Not 2 or [7].', sources).map(({ n }) => n)).toEqual([1, 10])
})

test('links known numbers and leaves code and unknown numbers as text', () => {
  const code = { type: 'inlineCode', value: 'a[1]' }
  const tree = {
    type: 'root',
    children: [
      { type: 'paragraph', children: [{ type: 'text', value: 'Yes [1][2, 10], [7].' }, code] },
    ],
  }
  remarkCitations({ sources })(tree)

  const nodes = tree.children[0]!.children as { type: string; url?: string; value?: string }[]
  const links = nodes.filter(({ type }) => type === 'link')
  expect(links.map(({ url }) => url)).toEqual(['#source-1', '#source-2', '#source-10'])
  expect(nodes.at(-2)).toEqual({ type: 'text', value: ', [7].' })
  expect(nodes.at(-1)).toBe(code)
})
