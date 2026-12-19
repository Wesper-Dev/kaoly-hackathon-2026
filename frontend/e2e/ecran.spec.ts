import { expect, test, type Page } from '@playwright/test'
import type { Preuve } from '../src/api.ts'
import { enEuros } from '../src/libelles.ts'

const BON = 'LY25-0646'
const COMPTE_RENDU = 'Compresseur remplacé, référence COMP-KAL-100, une heure sur place, tout refonctionne.'

async function lire(page: Page, texte: string) {
  await page.goto('/t?dossier=' + BON)
  await page.getByLabel('Compte rendu').fill(texte)
  await page.getByRole('button', { name: 'Comprendre le compte rendu' }).click()
  await expect(page.getByRole('heading', { name: 'Ce que Relais a compris' })).toBeVisible()
  return page.getByRole('region', { name: /lu$/ })
}

const piece = (extrait: string) => ({ reference: 'COMP-KAL-100', libelle: 'Compresseur', quantite: 1, confiance: 1, extrait, choix: [] })

async function simulerIA(page: Page, posees: string[], aCommander: string[]) {
  await page.route('**/api/dictee', (route) => route.fulfill({ json: {
    mode: 'ia', motif_secours: null, pieces: posees.map(piece), pieces_a_commander: aCommander.map(piece),
    duree_heures: 1, resolu: true, demande_devis: null, a_confirmer: [],
  } }))
}

test('le compte rendu réel reste affiché, la pièce surlignée, avec le mode et le temps de lecture', async ({ page }) => {
  const lu = await lire(page, COMPTE_RENDU)
  await expect(lu).toContainText(COMPTE_RENDU)
  await expect(lu.locator('mark')).toHaveCount(1)
  expect(COMPTE_RENDU).toContain(await lu.locator('mark').innerText())
  await expect(lu).toContainText(/mode secours, sans IA, en (moins de )?\d+(,\d)? s/)
})

test("l'IA : posée et à commander se distinguent, et la couleur suit la relecture", async ({ page }) => {
  await simulerIA(page, ['COMPRESSEUR remplace'], ['ventilateur à commander'])
  const lu = await lire(page, 'Compresseur remplacé, ventilateur à commander.')
  await expect(lu).toContainText("Lu par l'IA en")
  await expect(lu.locator('mark[data-etat=posee]')).toHaveText('Compresseur remplacé')
  await expect(lu.locator('mark[data-etat=a-commander]')).toHaveText('ventilateur à commander')
  await page.getByRole('button', { name: 'Pas posée, à commander' }).click()
  await expect(lu.locator('mark[data-etat=posee]')).toHaveCount(0)
  await expect(lu.locator('mark[data-etat=a-commander]')).toHaveCount(2)
})

test('un extrait vide ou introuvable ne surligne rien', async ({ page }) => {
  await simulerIA(page, ['', 'pompe de relevage'], [])
  const lu = await lire(page, 'Compresseur remplacé.')
  await expect(lu).toContainText('Compresseur remplacé.')
  await expect(lu.locator('mark')).toHaveCount(0)
})

for (const agence of ['lyon', 'idf']) {
  test('rentabilité : le gain net suit les réglages, ' + agence, async ({ page, request }) => {
    const { euros }: Preuve = await (await request.get('/api/preuve?agence=' + agence + '&mois=2026-04')).json()
    const net = (part: number, supposees: boolean, prix: number) =>
      enEuros(part * (euros.oublie_quantite_ecrite + (supposees ? euros.oublie_quantite_supposee : 0)) - euros.a_tort - prix)
    await page.goto('/rentabilite?mois=2026-04&agence=' + agence)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText("À vérifier pendant l'essai")
    const gain = page.getByRole('status', { name: 'Résultat mensuel estimé après abonnement' })
    const part = page.getByRole('slider')
    const supposees = page.getByRole('checkbox', { name: /quantité supposée/ })

    await part.fill('70')
    await page.getByRole('radio', { name: /Premium/ }).check()
    await supposees.uncheck()
    await expect(gain).toHaveText(net(0.7, false, 490))
    await supposees.check()
    await expect(gain).toHaveText(net(0.7, true, 490))
    await page.getByRole('radio', { name: /Essential/ }).check()
    await expect(gain).toHaveText(net(0.7, true, 299))
    await part.fill('100')
    await expect(gain).toHaveText(net(1, true, 299))
    await part.fill('0')
    await expect(gain).toHaveText(net(0, true, 299))
    await expect(gain).toContainText('-')
    await expect(page.getByText('négatif')).toBeVisible()
  })
}

test("rentabilité : à l'ouverture, les deux agences, Essential, 70 %, sans quantités supposées, et le détail", async ({ page, request }) => {
  const lire = async (agence: string): Promise<Preuve> => (await request.get('/api/preuve?agence=' + agence + '&mois=2026-04')).json()
  const net = ({ euros }: Preuve) => 0.7 * euros.oublie_quantite_ecrite - euros.a_tort - 299
  const [lyon, idf] = [net(await lire('lyon')), net(await lire('idf'))]
  await page.goto('/rentabilite')
  await expect(page.getByRole('combobox', { name: 'Agence' })).toHaveValue('ensemble')
  await expect(page.getByRole('status', { name: 'Résultat mensuel estimé après abonnement' })).toHaveText(enEuros(lyon + idf))
  await expect(page.getByRole('radio', { name: /Essential/ })).toBeChecked()
  await expect(page.getByRole('slider')).toHaveValue('70')
  await expect(page.getByRole('checkbox', { name: /quantité supposée/ })).not.toBeChecked()
  const detail = page.getByLabel('Détail par agence')
  await expect(detail).toContainText('Lyon : ' + enEuros(lyon))
  await expect(detail).toContainText(enEuros(idf))
  await page.screenshot({ path: process.env.CAPTURE_RENTABILITE ?? test.info().outputPath('rentabilite.png'), fullPage: true })
})

test('rentabilité : rien ne déborde sur un téléphone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/rentabilite')
  await expect(page.getByRole('status', { name: 'Résultat mensuel estimé après abonnement' })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})
