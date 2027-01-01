export type Session = { token: string; userId: string; expiresAt: number }

const KEY = 'docmind.session'

export function sessionFromToken(token: string): Session {
  const part = token.split('.')[1] ?? ''
  const claims = JSON.parse(atob(part.replace(/-/g, '+').replace(/_/g, '/')))
  return { token, userId: claims.id, expiresAt: claims.exp * 1000 }
}

export function loadSession(): Session | null {
  const token = localStorage.getItem(KEY)
  if (!token) return null
  try {
    const session = sessionFromToken(token)
    if (session.expiresAt > Date.now()) return session
  } catch {
    // An unreadable token is as good as none.
  }
  localStorage.removeItem(KEY)
  return null
}

export function saveSession(session: Session | null) {
  if (session) localStorage.setItem(KEY, session.token)
  else localStorage.removeItem(KEY)
}
