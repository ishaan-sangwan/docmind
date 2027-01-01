import { useCallback, useEffect, useState } from 'react'
import type { Chat } from './api'
import { Auth } from './Auth'
import { Chats } from './Chats'
import { Desk } from './Desk'
import { Documents } from './Documents'
import { useKeys } from './keys'
import { loadSession, saveSession, sessionFromToken, type Session } from './session'
import { StatusBar } from './StatusBar'

export function App() {
  const [session, setSession] = useState<Session | null>(loadSession)
  const [expired, setExpired] = useState(false)
  useKeys()

  const signIn = (token: string) => {
    const next = sessionFromToken(token)
    saveSession(next)
    setExpired(false)
    setSession(next)
  }
  const signOut = useCallback((wasExpired: boolean) => {
    saveSession(null)
    setExpired(wasExpired)
    setSession(null)
  }, [])
  const onExpired = useCallback(() => signOut(true), [signOut])

  useEffect(() => {
    if (!session) return
    const timer = setTimeout(onExpired, session.expiresAt - Date.now())
    return () => clearTimeout(timer)
  }, [session, onExpired])

  if (!session) return <Auth expired={expired} onToken={signIn} />
  return <Workspace session={session} onExpired={onExpired} onSignOut={() => signOut(false)} />
}

type Props = { session: Session; onExpired: () => void; onSignOut: () => void }

function Workspace({ session, onExpired, onSignOut }: Props) {
  const [chats, setChats] = useState<Chat[] | null>(null)
  // The desk is replaced when the key changes. A new chat gets its ID while its first
  // answer is streaming, so that must not change the key.
  const [open, setOpen] = useState<{ key: number; chatId: string | null }>({
    key: 0,
    chatId: null,
  })

  const show = (chatId: string | null) => setOpen(({ key }) => ({ key: key + 1, chatId }))
  const onAsked = (chat: Chat) => {
    setOpen((current) => ({ ...current, chatId: chat.id }))
    setChats((all) => [chat, ...(all ?? []).filter(({ id }) => id !== chat.id)])
  }

  return (
    <div className="layout">
      <Documents session={session} onExpired={onExpired} />
      <Chats
        session={session}
        chats={chats}
        openId={open.chatId}
        onLoaded={setChats}
        onOpen={show}
        onExpired={onExpired}
      />
      <Desk
        key={open.key}
        session={session}
        chatId={open.chatId}
        onAsked={onAsked}
        onExpired={onExpired}
      />
      <StatusBar onSignOut={onSignOut} />
    </div>
  )
}
