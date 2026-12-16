import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { resolve } from 'node:path'

// ponytail: landing page is plain HTML on the design kit in public/assets; the app is React under /app/.
export default defineConfig({
  plugins: [react()],
  base: './', // relative URLs: works at / locally and under /AmarDesh/ on GitHub Pages
  server: { host: true, port: 5173 },
  build: {
    assetsDir: '_app', // public/assets holds the design kit; keep Vite's bundles out of it
    rollupOptions: {
      input: { main: resolve(import.meta.dirname, 'index.html'), app: resolve(import.meta.dirname, 'app/index.html') },
    },
  },
})
