import { expect, test } from '@playwright/test'
import { remettreAZero } from './remise-a-zero.ts'

const PLAN = 'PLAN-2026-0182'
const TOTAUX = [
  { nom: /^Sans contrat/, total: /281,01/ },
  { nom: /^Contrat Essentiel du client/, total: /212,01/ },
  { nom: /^Contrat Confort du client/, total: /126,01/ },
  { nom: /^Contrat Premium du client/, total: /^Contrat Premium du client : rien à facturer\s*0,00/ },
]

test.beforeEach(async ({ request }) => {
  await remettreAZero(request)
})

test('la même intervention change de prix avec le contrat, sans rien enregistrer', async ({ page, request }, infos) => {
  const dictee = await request.post('/api/dictee', {
    data: { intervention_id: PLAN, texte: 'Pompe remplacée, référence POMPE-VUL-107, une heure sur place, ça marche.' },
  })
  const ticket = { ...(await dictee.json()), a_confirmer: [] }
  expect((await request.post(`/api/dossiers/${PLAN}/ticket`, { data: { ticket, auteur: 'Technicien' } })).ok()).toBe(true)
  const avant = await (await request.get(`/api/dossiers/${PLAN}`)).json()

  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/d/' + PLAN)
  const simulation = page.getByRole('region', { name: 'Et avec un autre contrat ?' })
  await expect(simulation.getByRole('button', { name: /ce dossier/ })).toHaveAttribute('aria-pressed', 'true')
  for (const { nom, total } of TOTAUX) {
    await simulation.getByRole('button', { name: nom }).click()
    await expect(simulation.locator('[aria-live]')).toHaveText(total)
    await expect(simulation.getByRole('list', { name: 'Lignes simulées' }).getByRole('listitem')).toHaveCount(3)
  }
  const debordent = await simulation.evaluate((bloc) => [bloc, ...bloc.querySelectorAll('*')]
    .filter((e) => e.getBoundingClientRect().right > 390).map((e) => e.tagName + ' ' + (e.textContent ?? '').slice(0, 60)))
  expect(debordent).toEqual([])
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await simulation.screenshot({ path: infos.outputPath('simulation.png') })
  expect(await (await request.get(`/api/dossiers/${PLAN}`)).json()).toEqual(avant)
})
