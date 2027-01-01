import { useEffect, useState } from 'react'

const time = () => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })

export function StatusBar({ onSignOut }: { onSignOut: () => void }) {
  const [typing, setTyping] = useState(false)
  const [clock, setClock] = useState(time)

  useEffect(() => {
    const update = () => setTyping(document.activeElement?.id === 'question')
    update()
    document.addEventListener('focusin', update)
    document.addEventListener('focusout', update)
    const timer = setInterval(() => setClock(time()), 1000)
    return () => {
      document.removeEventListener('focusin', update)
      document.removeEventListener('focusout', update)
      clearInterval(timer)
    }
  }, [])

  return (
    <footer className="status-bar">
      <span className={typing ? 'mode insert' : 'mode'} aria-hidden="true">
        {typing ? 'INSERT' : 'NORMAL'}
      </span>
      <span className="hints">
        {typing ? 'Enter ask  Shift+Enter new line  Esc normal mode' : '/ ask  j k move  p publish  a add files  n new chat'}
      </span>
      <span className="clock">{clock}</span>
      <button className="link" onClick={onSignOut}>
        Log out
      </button>
    </footer>
  )
}
