import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', 'API_')
  // The API sends no CORS headers, so the browser reaches it through this origin.
  const proxy = { '/api': env.API_URL || 'http://127.0.0.1:8000' }
  return { plugins: [react()], server: { proxy }, preview: { proxy } }
})
