import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// En production, FastAPI sert dist/ et /api sur le même port : ce relais ne sert qu'au développement.
const api = process.env.RELAIS_API ?? 'http://127.0.0.1:8765'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: Number(process.env.PORT_ECRANS ?? 5183),
    strictPort: true,
    proxy: { '/api': api },
  },
})
