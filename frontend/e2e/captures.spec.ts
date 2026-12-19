import { test, type Page } from '@playwright/test'
import { remettreAZero } from './remise-a-zero.ts'

const BON = 'LY25-0646'
const DICTEE = 'Compresseur remplacé, référence COMP-KAL-100, une heure sur place, tout refonctionne. Le client veut un devis pour remplacer la vitrine.'

const TAILLES = { telephone: { width: 390, height: 844 }, ecran: { width: 1440, height: 900 } }

for (const [nom, taille] of Object.entries(TAILLES)) {
  test(`captures ${nom} @captures`, async ({ page, request }) => {
    const capturer = (p: Page, ecran: string) => p.screenshot({ path: `captures/${nom}-${ecran}.png`, fullPage: true })
    await remettreAZero(request)
    await page.setViewportSize(taille)
    await page.goto('/')
    await page.getByRole('region', { name: 'Recherche de dossier' }).getByRole('link').first().waitFor()
    await capturer(page, '1-accueil')
    await page.goto('/t?dossier=' + BON)
    await page.getByLabel('Compte rendu').fill(DICTEE)
    await capturer(page, '2-dicter')
    await page.getByRole('button', { name: 'Comprendre le compte rendu' }).click()
    await page.getByRole('button', { name: 'Confirmer' }).waitFor()
    await capturer(page, '3-relire')
    for (const point of await page.getByRole('checkbox').all()) await point.check()
    await page.getByRole('button', { name: 'Confirmer' }).click()
    await page.getByRole('heading', { name: 'La suite de ton dossier' }).waitFor()
    await capturer(page, '4-suite')
    await page.goto('/')
    await page.getByRole('region', { name: 'Devis sans preneur' }).getByRole('link').waitFor()
    await page.getByRole('region', { name: 'Recherche de dossier' }).getByRole('link').first().waitFor()
    await capturer(page, '9-devis-sans-preneur')
    await page.goto('/d/' + BON)
    await page.getByRole('button', { name: /Compresseur/ }).click()
    await page.getByRole('button', { name: "Révéler la facture d'origine" }).click()
    await capturer(page, '5-dossier')
    await page.getByRole('button', { name: 'Lien de suivi pour le client' }).click()
    await page.goto(await page.getByLabel('Adresse de suivi').inputValue())
    await page.getByText('Votre interlocuteur').waitFor()
    await capturer(page, '8-suivi-client')
    await page.goto('/dirigeant')
    await page.getByRole('heading', { name: 'Est-ce que ça se reproduit ?' }).waitFor()
    await capturer(page, '10-dirigeant')
    await page.goto('/a-facturer')
    await page.getByRole('region', { name: 'Factures à vérifier avant relance' }).getByRole('listitem').first().waitFor()
    await page.getByRole('region', { name: 'Bons à vérifier en priorité' }).getByRole('listitem').first().waitFor()
    await capturer(page, '11-a-facturer')
    for (const [ecran, chemin] of [['12-garanties', '/garanties'], ['13-rentabilite', '/rentabilite']]) {
      await page.goto(chemin, { waitUntil: 'networkidle' })
      await capturer(page, ecran)
    }
    await page.goto('/preuve')
    await page.getByText('Couverture').waitFor()
    await capturer(page, '6-preuve')
    await page.goto('/vision')
    await capturer(page, '7-vision')
    await remettreAZero(request)
  })
}
