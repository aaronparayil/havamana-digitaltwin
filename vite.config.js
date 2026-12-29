import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const NOT_RUNNING =
  'The forecasting API is not running. Start the backend, wait until the top bar says “Model active”, then try again.'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // The page asks its own address for /api/..., and Vite passes it to the backend.
      // 127.0.0.1, not "localhost": localhost tries IPv6 first and made every request slow.
      '/api/': {
        target: 'http://127.0.0.1:5005',
        configure: (proxy) => {
          // Runs before Vite's own handler, which would answer with an empty 500.
          proxy.on('error', (_err, _req, res) => {
            if (!res.writeHead || res.headersSent) return
            res.writeHead(502, { 'Content-Type': 'application/json' })
            res.end(JSON.stringify({ error: NOT_RUNNING }))
          })
        },
      },
    },
  },
})
