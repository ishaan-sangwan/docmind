import { KEYS } from './keys'

/** The introduction, set as a man page. */
export function Manual({ keys = false }: { keys?: boolean }) {
  return (
    <div className="manual">
      <p className="running-head" aria-hidden="true">
        <span>DOCMIND(1)</span>
        <span>User Commands</span>
        <span>DOCMIND(1)</span>
      </p>
      <h2>NAME</h2>
      <h1>docmind - ask your documents a question</h1>
      <h2>DESCRIPTION</h2>
      <p>Add files, then get answers drawn from what they say.</p>
      <p>Questions in a chat build on each other. Start a new chat to change the subject.</p>
      <h2>FILES</h2>
      <dl>
        <dt>*.pdf</dt>
        <dd>PDF documents</dd>
        <dt>*.md</dt>
        <dd>Markdown</dd>
      </dl>
      {keys && (
        <div className="keys">
          <h2>KEYS</h2>
          <dl>
            {KEYS.map(([key, action]) => (
              <div key={key}>
                <dt>
                  <kbd>{key}</kbd>
                </dt>
                <dd>{action}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}
    </div>
  )
}
