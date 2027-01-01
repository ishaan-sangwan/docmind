import { useCallback, useEffect, useState, type DragEvent } from 'react'
import { ApiError, listDocs, publishDoc, uploadDoc, type Doc } from './api'
import { openDoc } from './openDoc'
import type { Session } from './session'

type Props = { session: Session; onExpired: () => void }

const SUPPORTED = /\.(pdf|md)$/i

export function Documents({ session, onExpired }: Props) {
  const [docs, setDocs] = useState<Doc[] | null>(null)
  const [uploading, setUploading] = useState('')
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [publishing, setPublishing] = useState<ReadonlySet<string>>(new Set())
  const [dragging, setDragging] = useState(false)

  const fail = useCallback(
    (e: unknown) => {
      if (e instanceof ApiError && e.status === 401) onExpired()
      else setError((e as Error).message)
    },
    [onExpired],
  )
  const refresh = useCallback(
    () => listDocs(session).then(setDocs).catch(fail),
    [session, fail],
  )
  useEffect(() => void refresh(), [refresh])

  async function add(files: File[]) {
    setNotice('')
    setError('')
    const supported = files.filter((file) => SUPPORTED.test(file.name))
    if (supported.length < files.length) setError('Only PDF and Markdown (.md) files can be added.')
    let added = 0
    try {
      // One at a time: each upload is identified by what appears in the list.
      for (const file of supported) {
        setUploading(file.name)
        await uploadDoc(file, session)
        added += 1
      }
    } catch (e) {
      fail(e)
    }
    setUploading('')
    if (added) setNotice('Added. It can take a few minutes before answers draw on it.')
    await refresh()
  }

  async function publish(doc: Doc) {
    setNotice('')
    setError('')
    setPublishing((all) => new Set(all).add(doc.id))
    try {
      await publishDoc(doc.id, session)
      setDocs((all) => all && all.map((d) => (d.id === doc.id ? { ...d, published: true } : d)))
      setNotice(`${doc.name} is queued. It can take a few minutes before answers draw on it.`)
    } catch (e) {
      fail(e)
    }
    setPublishing((all) => new Set([...all].filter((id) => id !== doc.id)))
  }

  async function open(doc: Doc) {
    setError('')
    await openDoc(doc.id, session).catch(fail)
  }

  function drop(event: DragEvent) {
    event.preventDefault()
    setDragging(false)
    if (!uploading) void add([...event.dataTransfer.files])
  }

  return (
    <aside
      className={dragging ? 'pane list files dragging' : 'pane list files'}
      onDragOver={(event) => {
        event.preventDefault()
        setDragging(true)
      }}
      onDragLeave={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDragging(false)
      }}
      onDrop={drop}
    >
      <h2 className="title">files{docs && ` (${docs.length})`}</h2>
      <label className="add" aria-disabled={!!uploading}>
        {uploading ? `Adding ${uploading}…` : 'Add files'}
        <input
          id="add-files"
          type="file"
          accept=".pdf,.md"
          multiple
          disabled={!!uploading}
          onChange={(event) => {
            const files = [...(event.target.files ?? [])]
            event.target.value = ''
            void add(files)
          }}
        />
      </label>
      <div role="status">{notice && <p className="hint">{notice}</p>}</div>
      {error && (
        <p className="notice" role="alert">
          {error}
        </p>
      )}
      {docs?.length === 0 && (
        <p className="hint">Nothing here yet. Add a PDF or Markdown file, or drop one on this pane.</p>
      )}
      <ul>
        {docs?.map((doc) => (
          <li key={doc.id}>
            <span className="published" title={doc.published ? 'Published' : undefined}>
              {doc.published && <span role="img" aria-label="Published">✓</span>}
            </span>
            <button className="entry" onClick={() => open(doc)} title={`Open ${doc.name}`}>
              {doc.name}
            </button>
            <button
              className="publish"
              aria-label={`${doc.published ? 'Republish' : 'Publish'} ${doc.name}`}
              disabled={publishing.has(doc.id)}
              onClick={() => publish(doc)}
            >
              {doc.published ? 'Republish' : 'Publish'}
            </button>
          </li>
        ))}
      </ul>
    </aside>
  )
}
