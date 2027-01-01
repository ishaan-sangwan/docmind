import type { Session } from './session'
import { readEvents, type ServerEvent } from './sse'

export type Doc = {
  id: string
  name: string
  key: string
  user_id: string
  /** Set once the file is queued, so it doesn't promise that indexing has finished. */
  published: boolean
}

export type Chat = { id: string; title: string }
/** What a citation number in an answer refers to. */
export type Source = {
  n: number
  chunk_id: string
  file_id: string
  file_name: string
  page: number | null
}
export type Message = {
  producer: 'human' | 'ai'
  content: string | null
  sources: Source[] | null
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message)
  }
}

async function request(path: string, init: RequestInit = {}, session?: Session) {
  const headers = new Headers(init.headers)
  if (init.body) headers.set('Content-Type', 'application/json')
  if (session) headers.set('Authorization', `Bearer ${session.token}`)

  let response: Response
  try {
    response = await fetch(`/api/v1${path}`, { ...init, headers })
  } catch (error) {
    if (init.signal?.aborted) throw error
    throw new ApiError(0, 'Can’t reach DocMind. Check your connection and try again.')
  }
  if (!response.ok) throw new ApiError(response.status, await errorMessage(response))
  return response
}

async function errorMessage(response: Response): Promise<string> {
  const detail = await response
    .json()
    .then((body) => body.detail)
    .catch(() => null)
  if (typeof detail === 'string') return `${detail[0]?.toUpperCase()}${detail.slice(1)}.`
  // FastAPI reports validation problems as a list.
  if (Array.isArray(detail) && detail[0]) {
    return `Check the ${detail[0].loc.at(-1)}: ${detail[0].msg}.`
  }
  return 'DocMind isn’t responding properly. Try again in a moment.'
}

export async function authenticate(
  mode: 'login' | 'signup',
  fields: { name: string; email: string; password: string },
): Promise<string> {
  const { name, ...credentials } = fields
  const body = JSON.stringify(mode === 'signup' ? { name, ...credentials } : credentials)
  const response = await request(`/auth/${mode}`, { method: 'POST', body })
  return (await response.json()).access_token
}

export async function listDocs(session: Session): Promise<Doc[]> {
  const docs: Doc[] = await (await request('/files/', {}, session)).json()
  // The API returns every user's files.
  return docs.filter((doc) => doc.user_id === session.userId)
}

export async function docUrl(id: string, session: Session): Promise<string> {
  return (await request(`/files/${id}`, {}, session)).json()
}

/** Queue a stored file to be made searchable. */
export async function publishDoc(id: string, session: Session): Promise<void> {
  await request(`/files/publish?id=${encodeURIComponent(id)}`, { method: 'POST' }, session)
}

/** Store a file, then publish it. */
export async function uploadDoc(file: File, session: Session): Promise<void> {
  const before = new Set((await listDocs(session)).map((doc) => doc.id))
  const created = await request(
    '/upload/',
    { method: 'POST', body: JSON.stringify({ filename: file.name }) },
    session,
  )
  const stored = await fetch(await created.json(), { method: 'PUT', body: file }).catch(
    () => null,
  )
  if (!stored?.ok) throw new ApiError(stored?.status ?? 0, 'The file couldn’t be stored.')

  // The upload endpoint doesn't return the new ID, so look for the file that appeared.
  const added = (await listDocs(session)).find(
    (doc) => !before.has(doc.id) && doc.name === file.name,
  )
  if (!added) throw new ApiError(0, 'The file was stored but couldn’t be queued.')
  await publishDoc(added.id, session)
}

export async function listChats(session: Session): Promise<Chat[]> {
  return (await request('/chat/', {}, session)).json()
}

export async function listMessages(chatId: string, session: Session): Promise<Message[]> {
  return (await request(`/chat/${chatId}/messages`, {}, session)).json()
}

/** Ask within a chat, or start a new one. The first event says which chat it is. */
export async function* ask(
  query: string,
  chatId: string | null,
  session: Session,
  signal: AbortSignal,
): AsyncGenerator<ServerEvent> {
  const response = await request(
    '/chat/stream',
    { method: 'POST', body: JSON.stringify({ query, chat_id: chatId }), signal },
    session,
  )
  if (response.body) yield* readEvents(response.body)
}
