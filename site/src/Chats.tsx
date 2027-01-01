import { useEffect, useState } from 'react'
import { ApiError, listChats, type Chat } from './api'
import type { Session } from './session'

type Props = {
  session: Session
  chats: Chat[] | null
  openId: string | null
  onLoaded: (chats: Chat[]) => void
  onOpen: (id: string | null) => void
  onExpired: () => void
}

export function Chats({ session, chats, openId, onLoaded, onOpen, onExpired }: Props) {
  const [error, setError] = useState('')

  useEffect(() => {
    listChats(session)
      .then(onLoaded)
      .catch((e: unknown) => {
        if (e instanceof ApiError && e.status === 401) onExpired()
        else setError((e as Error).message)
      })
  }, [session, onLoaded, onExpired])

  return (
    <nav className="pane list chats" aria-labelledby="chats-title">
      <h2 className="title" id="chats-title">
        chats{chats && ` (${chats.length})`}
      </h2>
      <button className="add" id="new-chat" onClick={() => onOpen(null)}>
        New chat
      </button>
      {error && (
        <p className="notice" role="alert">
          {error}
        </p>
      )}
      {chats?.length === 0 && <p className="hint">Your chats are saved here once you ask something.</p>}
      <ul>
        {chats?.map((chat) => (
          <li key={chat.id}>
            <button
              className="entry"
              aria-current={chat.id === openId || undefined}
              title={chat.title}
              onClick={() => onOpen(chat.id)}
            >
              {chat.title}
            </button>
          </li>
        ))}
      </ul>
    </nav>
  )
}
