import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Mentre es programa: les pantalles les serveix Vite i les dades, scripts/serveix.py.
  server: { proxy: { '/api': 'http://127.0.0.1:8770' } },
})
