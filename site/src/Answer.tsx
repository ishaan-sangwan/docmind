import { useState } from 'react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { ApiError, type Source } from './api'
import { citationNumber, citedSources, remarkCitations } from './citations'
import { openDoc } from './openDoc'
import type { Session } from './session'

type Props = { text: string; sources: Source[]; session: Session; onExpired: () => void }

const label = ({ file_name, page }: Source) => (page ? `${file_name}, p. ${page}` : file_name)

export function Answer({ text, sources, session, onExpired }: Props) {
  const [error, setError] = useState('')
  const cited = citedSources(text, sources)

  async function open({ file_id, page }: Source) {
    setError('')
    try {
      await openDoc(file_id, session, page)
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) onExpired()
      else setError((e as Error).message)
    }
  }

  return (
    <>
      <div className="answer">
        <Markdown
          remarkPlugins={[remarkGfm, [remarkCitations, { sources }]]}
          components={{
            a({ href, children }) {
              const source = sources.find(({ n }) => n === citationNumber(href))
              if (!source) return <a href={href}>{children}</a>
              return (
                <button className="cite" title={label(source)} onClick={() => open(source)}>
                  {children}
                </button>
              )
            },
          }}
        >
          {text}
        </Markdown>
      </div>
      {cited.length > 0 && (
        <section className="sources" aria-label="Sources">
          <ul>
            {cited.map((source) => (
              <li key={source.n}>
                <span>[{source.n}]</span>
                <button className="link" onClick={() => open(source)}>
                  {label(source)}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
      {error && (
        <p className="notice" role="alert">
          {error}
        </p>
      )}
    </>
  )
}
