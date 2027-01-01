import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { Answer } from './Answer'
import { ApiError, ask, listMessages, type Chat, type Message, type Source } from './api'
import type { Session } from './session'
import { Manual } from './Manual'

type Slip = {
  id: number
  question: string
  answer: string
  sources: Source[]
  status: 'waiting' | 'searching' | 'writing' | 'done' | 'stopped' | 'failed' | 'unanswered'
  error?: string
}
type Props = {
  session: Session
  chatId: string | null
  onAsked: (chat: Chat) => void
  onExpired: () => void
}

/** Pair saved questions with their answers. */
function toSlips(messages: Message[]): Slip[] {
  const slips: Slip[] = []
  for (const { producer, content, sources } of messages) {
    const last = slips.at(-1)
    if (producer === 'human') {
      slips.push({ id: slips.length, question: content ?? '', answer: '', sources: [], status: 'unanswered' })
    } else if (last) {
      last.answer += content ?? ''
      last.sources.push(...(sources ?? []))
      last.status = 'done'
    }
  }
  return slips
}

const PROGRESS: Partial<Record<Slip['status'], string>> = {
  waiting: 'Reading your question…',
  searching: 'Searching the documents…',
}

export function Desk({ session, chatId, onAsked, onExpired }: Props) {
  const [loading, setLoading] = useState(chatId !== null)
  const [loadError, setLoadError] = useState('')
  // Only the chat open at first needs loading; a new one is already on screen.
  const savedId = useRef(chatId).current
  const [slips, setSlips] = useState<Slip[]>([])
  const [draft, setDraft] = useState('')
  const running = useRef<AbortController | null>(null)
  const scroller = useRef<HTMLDivElement>(null)
  const following = useRef(true)

  const last = slips.at(-1)
  const answering = !!last && ['waiting', 'searching', 'writing'].includes(last.status)
  const busy = loading || answering

  useEffect(() => () => running.current?.abort(), [])
  useEffect(() => {
    if (!savedId) return
    let current = true
    listMessages(savedId, session)
      .then((messages) => {
        if (!current) return
        setSlips(toSlips(messages))
        setLoading(false)
      })
      .catch((e: unknown) => {
        if (!current) return
        if (e instanceof ApiError && e.status === 401) onExpired()
        else setLoadError((e as Error).message)
      })
    return () => {
      current = false
    }
  }, [savedId, session, onExpired])
  useEffect(() => {
    const el = scroller.current
    if (el && following.current) el.scrollTop = el.scrollHeight
  }, [slips])

  async function submit(question: string) {
    if (!question || busy) return
    const id = Date.now()
    const update = (change: (slip: Slip) => Partial<Slip>) =>
      setSlips((all) => all.map((s) => (s.id === id ? { ...s, ...change(s) } : s)))
    const controller = new AbortController()
    running.current = controller
    following.current = true
    setDraft('')
    setSlips((all) => [...all, { id, question, answer: '', sources: [], status: 'waiting' }])

    try {
      let finished = false
      for await (const { event, data } of ask(question, chatId, session, controller.signal)) {
        if (event === 'chat') onAsked(data as Chat)
        else if (event === 'tool_call') update(() => ({ status: 'searching' }))
        else if (event === 'sources') {
          const { sources } = data as { sources: Source[] }
          update((slip) => ({ sources: [...slip.sources, ...sources] }))
        } else if (event === 'token') {
          const { text } = data as { text: string }
          update((slip) => ({ status: 'writing', answer: slip.answer + text }))
        } else if (event === 'error') throw new Error((data as { message: string }).message)
        else if (event === 'done') finished = true
      }
      if (!finished) throw new Error('The connection dropped before the answer was finished.')
      update(() => ({ status: 'done' }))
    } catch (e) {
      if (controller.signal.aborted) update(() => ({ status: 'stopped' }))
      else if (e instanceof ApiError && e.status === 401) onExpired()
      else update(() => ({ status: 'failed', error: (e as Error).message }))
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    void submit(draft.trim())
  }
  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    // isComposing: Enter also confirms a character in an input method editor.
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      void submit(draft.trim())
    }
  }

  return (
    <main className="pane desk">
      <h2 className="title">answers</h2>
      <div
        className="slips"
        ref={scroller}
        onScroll={(event) => {
          const el = event.currentTarget
          following.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80
        }}
      >
        {!last && !savedId && <Manual keys />}
        {loading && !loadError && (
          <p className="progress" role="status">
            Loading the chat…
          </p>
        )}
        {loadError && (
          <p className="notice" role="alert">
            {loadError}
          </p>
        )}
        {slips.map((slip) => (
          <article key={slip.id} aria-busy={slip === last && answering}>
            <h3 className="question">{slip.question}</h3>
            {slip.answer && (
              <Answer
                text={slip.answer}
                sources={slip.sources}
                session={session}
                onExpired={onExpired}
              />
            )}
            {PROGRESS[slip.status] && (
              <p className="progress" role="status">
                {PROGRESS[slip.status]}
              </p>
            )}
            {slip.status === 'stopped' && <p className="hint">You stopped this answer.</p>}
            {slip.status === 'unanswered' && <p className="hint">This question has no saved answer.</p>}
            {slip.status === 'failed' && (
              <div className="notice" role="alert">
                <p>{slip.error}</p>
                <button className="link" disabled={busy} onClick={() => submit(slip.question)}>
                  Ask again
                </button>
              </div>
            )}
          </article>
        ))}
      </div>
      <form className="ask" onSubmit={onSubmit}>
        <label htmlFor="question">Your question</label>
        <div>
          <textarea
            id="question"
            rows={1}
            maxLength={4000}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={onKeyDown}
            autoFocus
          />
          {answering ? (
            <button type="button" className="primary" onClick={() => running.current?.abort()}>
              Stop
            </button>
          ) : (
            <button className="primary" disabled={busy || !draft.trim()}>
              Ask
            </button>
          )}
        </div>
      </form>
    </main>
  )
}
