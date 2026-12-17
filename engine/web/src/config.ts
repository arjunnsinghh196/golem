// Where the workbench API lives. Empty string means same origin: in dev that's Vite's /api proxy
// to the FastAPI backend; in a combined deploy it's the host that serves both the SPA and /api.
// Set VITE_API_BASE at build time (see .env.example) to point a statically-hosted frontend at an
// API on another origin, e.g. VITE_API_BASE=https://api.example.com. A trailing slash is trimmed.
export const API_BASE = (import.meta.env.VITE_API_BASE ?? '').replace(/\/+$/, '')
