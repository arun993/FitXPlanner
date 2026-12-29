/// <reference types="vitest/config" />
import { fileURLToPath, URL } from 'node:url'

import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  // Not prefixed with VITE_, so it stays out of the browser bundle.
  const env = loadEnv(mode, process.cwd(), '')
  const apiTarget = env.DEV_API_PROXY_TARGET || 'http://localhost:8000'

  return {
    plugins: [react(), tailwindcss()],
    resolve: {
      alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
    },
    server: {
      port: 5173,
      // The browser only ever talks to the Vite origin; /api is forwarded to FastAPI.
      proxy: { '/api': { target: apiTarget, changeOrigin: true } },
    },
    build: {
      rollupOptions: {
        onwarn(warning, defaultHandler) {
          // Zod 4 ships /*#__PURE__*/ comments in positions Rollup ignores. Harmless.
          if (warning.code === 'INVALID_ANNOTATION' && warning.id?.includes('/node_modules/zod/')) {
            return
          }
          defaultHandler(warning)
        },
      },
    },
    test: {
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.ts'],
      css: false,
      restoreMocks: true,
      unstubGlobals: true,
      // Long page tests (many clicks, lazy pages) can pass 5 s on a busy machine.
      testTimeout: 15_000,
    },
  }
})
