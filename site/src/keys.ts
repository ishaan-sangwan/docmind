import { useEffect } from 'react'

export const KEYS = [
  ['/', 'write a question'],
  ['Esc', 'leave the question box'],
  ['j k', 'move through files and chats'],
  ['Enter', 'open the selected one'],
  ['p', 'publish the selected file'],
  ['a', 'add files'],
  ['n', 'start a new chat'],
] as const

const find = <T extends HTMLElement>(selector: string) => document.querySelector<T>(selector)

function moveThroughEntries(step: 1 | -1) {
  const entries = [...document.querySelectorAll<HTMLElement>('.entry')]
  const row = document.activeElement?.closest('li')
  const current = entries.findIndex((entry) => entry.closest('li') === row)
  const next = current < 0 ? (step > 0 ? 0 : entries.length - 1) : current + step
  entries[Math.max(0, Math.min(next, entries.length - 1))]?.focus()
}

/** Single-key commands, which only apply while nothing is being typed. */
export function useKeys() {
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return
      const target = event.target as HTMLElement
      if (target.matches('textarea, input:not([type="file"])')) {
        if (event.key === 'Escape') target.blur()
        return
      }
      if (event.key === '/') find('#question')?.focus()
      else if (event.key === 'j') moveThroughEntries(1)
      else if (event.key === 'k') moveThroughEntries(-1)
      else if (event.key === 'p') {
        document.activeElement?.closest('li')?.querySelector<HTMLElement>('.publish')?.click()
      } else if (event.key === 'a') find('#add-files')?.click()
      else if (event.key === 'n') find('#new-chat')?.click()
      else return
      // Keeps the "/" that focuses the question box from being typed into it.
      event.preventDefault()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [])
}
