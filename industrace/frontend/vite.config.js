import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
      'vue-i18n': 'vue-i18n/dist/vue-i18n.esm-bundler.js'
    }
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    allowedHosts: ['industrace.local', 'www.industrace.local', 'localhost'],
    hmr: false,
    // Atomic editor writes briefly create a hidden temp directory; watching it
    // can crash the dev server on Windows with EBUSY.
    watch: {
      ignored: ['**/.*.tmpdir/**', '**/*.tmp']
    },
    proxy: {
      '/api': {
        // `backend` is the compose-network hostname. Set VITE_DEV_API when
        // running Vite outside Docker (e.g. https://localhost for the local stack).
        // The Docker backend mounts routes at root, while the nginx edge keeps
        // the /api prefix — only strip it for the in-network target.
        target: process.env.VITE_DEV_API || 'http://backend:8000',
        changeOrigin: true,
        secure: false,
        rewrite: process.env.VITE_DEV_API
          ? undefined
          : (path) => path.replace(/^\/api/, '')
      }
    }
  },
  build: {
    chunkSizeWarningLimit: 1000,
    assetsDir: 'static'
  },
  optimizeDeps: {
    include: ['vis-network']
  }
})

