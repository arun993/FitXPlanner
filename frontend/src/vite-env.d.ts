/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** API base path or URL. Defaults to "/api/v1" (same origin, proxied in development). */
  readonly VITE_API_BASE_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
