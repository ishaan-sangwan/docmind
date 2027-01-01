import { useState, type FormEvent } from 'react'
import { authenticate } from './api'
import { Manual } from './Manual'

type Props = { expired: boolean; onToken: (token: string) => void }

export function Auth({ expired, onToken }: Props) {
  const [mode, setMode] = useState<'login' | 'signup'>('login')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const signup = mode === 'signup'

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const field = (name: string) => String(form.get(name) ?? '')
    setBusy(true)
    setError('')
    try {
      onToken(
        await authenticate(mode, {
          name: field('name').trim(),
          email: field('email').trim(),
          password: field('password'),
        }),
      )
    } catch (e) {
      setError((e as Error).message)
      setBusy(false)
    }
  }

  return (
    <div className="layout auth">
      <section className="pane">
        <p className="title">man docmind</p>
        <Manual />
      </section>
      <main className="pane">
        <h2 className="title">{signup ? 'create account' : 'log in'}</h2>
        <form onSubmit={submit}>
          {expired && !error && <p className="notice">You were logged out. Log in to continue.</p>}
          {signup && (
            <label>
              Name
              <input name="name" autoComplete="name" required />
            </label>
          )}
          <label>
            Email
            <input name="email" type="email" autoComplete="email" required />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete={signup ? 'new-password' : 'current-password'}
              minLength={signup ? 8 : undefined}
              aria-describedby={signup ? 'password-hint' : undefined}
              required
            />
            {signup && <small id="password-hint">At least 8 characters</small>}
          </label>
          {error && (
            <p className="notice" role="alert">
              {error}
            </p>
          )}
          <button className="primary" disabled={busy}>
            {signup ? 'Create account' : 'Log in'}
          </button>
          <p className="switch">
            {signup ? 'Already have an account?' : 'New to DocMind?'}{' '}
            <button
              type="button"
              className="link"
              onClick={() => {
                setMode(signup ? 'login' : 'signup')
                setError('')
              }}
            >
              {signup ? 'Log in' : 'Create an account'}
            </button>
          </p>
        </form>
      </main>
    </div>
  )
}
