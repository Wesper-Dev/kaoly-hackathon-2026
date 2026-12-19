import { defineConfig, devices } from '@playwright/test'

// Sans RELAIS_API : le parcours tourne contre e2e/api-exemple.mjs (formes du § 6 de SPEC.md).
// Avec RELAIS_API=<adresse> : il tourne contre cette API réelle, et modifie sa base de travail.
const apiReelle = process.env.RELAIS_API
const portEcrans = 5184
const portExemple = 8799
const hote = '127.0.0.1'
const ecrans = `http://${hote}:${portEcrans}`
const api = apiReelle ?? `http://${hote}:${portExemple}`

export default defineConfig({
  testDir: 'e2e',
  outputDir: 'node_modules/.playwright',
  workers: 1,
  reporter: 'list',
  use: { baseURL: ecrans, locale: 'fr-FR', timezoneId: 'Europe/Paris', trace: 'retain-on-failure' },
  projects: [{ name: 'ordinateur', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } }],
  webServer: [
    ...(apiReelle ? [] : [{ command: 'node e2e/api-exemple.mjs', url: `${api}/api/sante`, env: { PORT: String(portExemple) } }]),
    { command: `npx vite --host ${hote}`, url: ecrans, env: { RELAIS_API: api, PORT_ECRANS: String(portEcrans) } },
  ],
})
