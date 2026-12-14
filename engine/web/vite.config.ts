import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The frontend calls same-origin /api; in dev, Vite proxies that to the FastAPI backend
// (golem.web.app) on 8000. Run both: `uvicorn golem.web.app:app` in engine/, and `npm run dev` here.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
