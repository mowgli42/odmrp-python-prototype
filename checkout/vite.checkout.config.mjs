/** Checkout-only override: extends frontend/vite.config.ts with PORT / API_PORT from the pipeline. */
import { createRequire } from 'node:module'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const frontendRoot = path.resolve(here, '../frontend')
const require = createRequire(path.join(frontendRoot, 'package.json'))
const { mergeConfig } = require('vite')

const apiPort = process.env.API_PORT ?? '8001'
const uiPort = Number(process.env.PORT ?? '5173')

const baseConfig = (
  await import(pathToFileURL(path.join(frontendRoot, 'vite.config.ts')).href)
).default

export default mergeConfig(baseConfig, {
  root: frontendRoot,
  server: {
    host: '127.0.0.1',
    strictPort: true,
    port: uiPort,
    proxy: {
      '/api': `http://127.0.0.1:${apiPort}`,
      '/ws': { target: `ws://127.0.0.1:${apiPort}`, ws: true },
      '/health': `http://127.0.0.1:${apiPort}`,
    },
  },
})