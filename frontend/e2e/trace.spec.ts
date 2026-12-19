import { expect, test, type Page } from '@playwright/test'
import { remettreAZero } from './remise-a-zero.ts'

const PLAN = 'PLAN-2026-0182'
const PHRASE = "L'IA lit le texte. Des règles calculent chaque montant. Un humain valide."

test.beforeEach(async ({ request }) => {
  await remettreAZero(request)
})

async function ouvrirTrace(page: Page, id: string) {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/d/' + id)
  const trace = page.getByRole('region', { name: 'Qui a décidé du prix ?' })
  await expect(trace.getByText(PHRASE)).toBeVisible()
  await expect(trace.getByRole('list')).toHaveCount(0)
  await trace.getByRole('button', { name: 'Qui a décidé du prix ?' }).click()
  return trace
}

test('le trajet du prix va de la dictée à la validation', async ({ page, request }, infos) => {
  const dictee = await request.post('/api/dictee', {
    data: { intervention_id: PLAN, texte: 'Pompe remplacée, référence POMPE-VUL-107, une heure sur place. Joint à commander.' },
  })
  const lu = await dictee.json()
  expect(lu.pieces_a_commander).toHaveLength(1)
  const confirmation = await request.post(`/api/dossiers/${PLAN}/ticket`, { data: { ticket: { ...lu, a_confirmer: [] }, auteur: 'Romain Maillard' } })
  expect(confirmation.ok()).toBe(true)
  const { facture_preparee: facture } = await confirmation.json()

  const trace = await ouvrirTrace(page, PLAN)
  await expect(trace.getByRole('heading', { level: 3 })).toHaveText(['Le texte du technicien', 'La lecture du texte', 'Les règles et les montants', 'La validation'])
  await expect(trace.getByText(lu.mode === 'ia' ? "Lu par l'IA." : 'Lu par le mode de secours, sans IA.')).toBeVisible()
  await expect(trace.getByText('POMPE-VUL-107', { exact: true })).toBeVisible()
  await expect(trace.getByText(/^Confirmé par Romain Maillard/)).toBeVisible()
  await expect(trace.getByRole('listitem').filter({ hasText: /^Pompe de vidange/ })).toContainText(/stock\/catalogue_pieces\.csv.*126,01/)
  await expect(trace.getByRole('listitem').filter({ hasText: /^Joint.*aucune ligne sur la facture/ })).toContainText(/\D0,00/)
  await expect(trace.getByText(/^Total : 126,01/)).toBeVisible()
  await expect(trace.getByText('En attente de la comptabilité')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await trace.screenshot({ path: infos.outputPath('trace.png') })

  const points_regles = facture.a_verifier.map((doute: { code: string }) => doute.code)
  const visa = await request.post(`/api/dossiers/${PLAN}/facture/valider`, { data: { auteur: 'Maxime Rodriguez', points_regles, empreinte: facture.empreinte } })
  expect(visa.ok()).toBe(true)
  await expect(trace.getByText(/^Validé par Maxime Rodriguez/)).toBeVisible()
})

test('sans ticket, aucune lecture n’est annoncée', async ({ page }, infos) => {
  const trace = await ouvrirTrace(page, 'LY25-0646')
  await expect(trace.getByRole('heading', { level: 3 })).toHaveText(['Le texte du technicien', 'Les règles et les montants', 'La validation'])
  await expect(trace.getByText(/^« compresseur hermétique remplacé/)).toBeVisible()
  await expect(trace.getByText(/Le déplacement d'un retour n'est jamais refacturé/)).toBeVisible()
  await expect(trace.getByText('En attente de la comptabilité')).toBeVisible()
  await trace.screenshot({ path: infos.outputPath('trace.png') })
})
