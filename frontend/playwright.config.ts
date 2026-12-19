import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig, devices } from '@playwright/test'

// Les parcours tournent contre la vraie API, sur une copie de travail de la vraie base, en mode secours (sans clé d'IA).
const hote = '127.0.0.1'
/** Un décalage différent par suite permet d'en lancer plusieurs à la fois : RELAIS_DECALAGE=1, 2, 3… */
const decalage = Number(process.env.RELAIS_DECALAGE ?? 0)
const portEcrans = 5184 + decalage
const portApi = 8799 + decalage
/** RELAIS_URL vise un serveur déjà lancé (RELAIS_DEMO=1), qui sert dist/ : les parcours y remettent la démonstration à zéro. */
const serveurLance = process.env.RELAIS_URL
const ecrans = serveurLance ?? `http://${hote}:${portEcrans}`
const api = `http://${hote}:${portApi}`

/** Un dossier par lancement, pour les traces et la base, transmis aux processus de test : deux suites simultanées s'effaçaient les leurs. */
const dossier = (process.env.RELAIS_TRACES ??= mkdtempSync(join(tmpdir(), 'relais-e2e-')))
const dist = join(dossier, 'dist')

export default defineConfig({
  testDir: 'e2e',
  outputDir: join(dossier, 'traces'),
  workers: 1,
  reporter: 'list',
  use: { baseURL: ecrans, locale: 'fr-FR', timezoneId: 'Europe/Paris', trace: 'retain-on-failure' },
  projects: [{ name: 'ordinateur', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } }],
  webServer: serveurLance ? undefined : [
    {
      command: `uv run --project backend uvicorn relais.api:app --host ${hote} --port ${portApi}`,
      cwd: '..',
      url: `${api}/api/sante`,
      env: { RELAIS_DB: join(dossier, 'base.sqlite'), LLM_API_KEY: '', STRIPE_SECRET_KEY: '', RELAIS_DEMO: '1', RELAIS_ECRITURES_PAR_MINUTE: '600' },
    },
    {
      // Une version construite à part : modifier le code pendant les parcours ne les perturbe pas.
      command: `npx vite build --outDir ${dist} && npx vite preview --outDir ${dist} --host ${hote} --port ${portEcrans} --bypass-lock`,
      url: ecrans,
      env: { RELAIS_API: api },
    },
  ],
})
