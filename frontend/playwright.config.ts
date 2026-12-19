import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig, devices } from '@playwright/test'

// Les parcours tournent contre la vraie API, sur une copie de travail de la vraie base, en mode secours (sans clé d'IA).
const hote = '127.0.0.1'
const portEcrans = 5184
const portApi = 8799
/** RELAIS_URL vise un serveur déjà lancé (RELAIS_DEMO=1), qui sert dist/ : les parcours y remettent la démonstration à zéro. */
const serveurLance = process.env.RELAIS_URL
const ecrans = serveurLance ?? `http://${hote}:${portEcrans}`
const api = `http://${hote}:${portApi}`

/** Un dossier de traces par lancement, transmis aux processus de test : deux suites simultanées s'effaçaient les leurs. */
process.env.RELAIS_TRACES ??= mkdtempSync(join(tmpdir(), 'relais-traces-'))

export default defineConfig({
  testDir: 'e2e',
  outputDir: process.env.RELAIS_TRACES,
  workers: 1,
  reporter: 'list',
  use: { baseURL: ecrans, locale: 'fr-FR', timezoneId: 'Europe/Paris', trace: 'retain-on-failure' },
  projects: [{ name: 'ordinateur', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } }],
  webServer: serveurLance ? undefined : [
    {
      command: `uv run --project backend uvicorn relais.api:app --host ${hote} --port ${portApi}`,
      cwd: '..',
      url: `${api}/api/sante`,
      env: { RELAIS_DB: join(tmpdir(), 'relais-e2e.sqlite'), LLM_API_KEY: '', STRIPE_SECRET_KEY: '', RELAIS_DEMO: '1' },
    },
    { command: `npx vite --host ${hote}`, url: ecrans, env: { RELAIS_API: api, PORT_ECRANS: String(portEcrans) } },
  ],
})
