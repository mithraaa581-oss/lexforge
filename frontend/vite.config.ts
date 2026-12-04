import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // "@/..." means "src/..." (shadcn/ui expects this)
  resolve: { alias: { '@': path.resolve(import.meta.dirname, './src') } },
  // In development, send /api calls to the FastAPI server on port 8000
  server: { proxy: { '/api': 'http://localhost:8000' } },
})
