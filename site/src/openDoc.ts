import { docUrl } from './api'
import type { Session } from './session'

/** Open a file in a new tab, at a page if it has them. */
export async function openDoc(id: string, session: Session, page?: number | null) {
  // Opened before the request, because browsers block pop-ups after an await.
  const tab = window.open('', '_blank')
  try {
    const url = await docUrl(id, session)
    if (tab) {
      tab.opener = null
      // Browsers' built-in PDF viewers understand this fragment.
      tab.location.href = page ? `${url}#page=${page}` : url
    }
  } catch (e) {
    tab?.close()
    throw e
  }
}
