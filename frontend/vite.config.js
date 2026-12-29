import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig(async ({ mode, command }) => {
  const { DEV_BACKEND_PORT } = loadEnv(mode, process.cwd(), 'DEV_')
  let target = 'http://127.0.0.1:8000'
  if (command === 'serve' && /^\d+$/.test(DEV_BACKEND_PORT)) {
    const candidate = 'http://127.0.0.1:' + DEV_BACKEND_PORT
    try {
      const response = await fetch(candidate + '/openapi.json', { signal: AbortSignal.timeout(2000) })
      if ((await response.json()).paths?.['/api/v1/materials/generate']) target = candidate
    } catch {
      console.warn('Local backend unavailable, using port 8000')
    }
  }
  return {
    plugins: [vue()],
    server: {
      port: 5173,
      proxy: { '/api': { target, ws: true }, '/storage': target },
    },
  }
})
