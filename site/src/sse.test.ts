import { expect, test } from 'vitest'
import { readEvents, type ServerEvent } from './sse'

async function collect(bytes: Uint8Array, size: number) {
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (let i = 0; i < bytes.length; i += size) {
        controller.enqueue(bytes.slice(i, i + size))
      }
      controller.close()
    },
  })
  const events: ServerEvent[] = []
  for await (const event of readEvents(body)) events.push(event)
  return events
}

const stream = new TextEncoder().encode(
  ': ping\n\n' +
    'event: token\ndata: {"text": "धारा 21\\n\\n“life”"}\n\n' +
    'event: done\ndata: {}\n\n',
)

// One-byte reads split both the event boundaries and the multi-byte characters.
test.each([1, 7, 1000])('parses events read %i bytes at a time', async (size) => {
  expect(await collect(stream, size)).toEqual([
    { event: 'token', data: { text: 'धारा 21\n\n“life”' } },
    { event: 'done', data: {} },
  ])
})
