# DocMind site

The web client for the DocMind API, built with Vite, React and TypeScript.

```
npm install
npm run dev      # http://localhost:5173
npm test
npm run build    # type-checks, then writes dist/
```

Start the API first (`make run-backend` from the repo root), and the worker
(`uv run python main.py --worker`) so that added files get indexed.

`/api` is proxied to `http://127.0.0.1:8000`; set `API_URL` in `site/.env.local` to
change it. In production, serve `dist/` and `/api` from the same origin.

## Keys

Press `Esc` to leave the question box, then: `/` writes a question, `j` and `k` move
through files and chats, `Enter` opens one, `p` publishes a file, `a` adds files and `n`
starts a new chat. They are defined in `src/keys.ts`.
