import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')

  return {
    plugins: [react()],
    server: {
      port: 5174,
      proxy: {
        '/api': {
          target: env.VITE_DEV_BACKEND_URL || 'http://127.0.0.1:8000',
          changeOrigin: true,
        }
      }
    },
    build: {
      rollupOptions: {
        output: {
          manualChunks(id) {
            if (id.includes('node_modules')) {
              if (id.includes('/recharts/')) {
                return 'charts'
              }
              if (/node_modules\/(react|react-dom|react-router-dom)\//.test(id)) {
                return 'vendor'
              }
              if (id.includes('/axios/')) {
                return 'http'
              }
            }
          }
        }
      },
      chunkSizeWarningLimit: 1000
    }
  }
})
