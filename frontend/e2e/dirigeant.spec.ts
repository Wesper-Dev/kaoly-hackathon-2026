import { expect, test } from '@playwright/test'
import { remettreAZero } from './remise-a-zero.ts'

test('le dirigeant compare les deux agences, puis descend jusqu’à la preuve', async ({ page, request }) => {
  await remettreAZero(request)
  await page.goto('/')
  await page.getByRole('navigation').getByRole('link', { name: 'Dirigeant' }).click()
  const capture = page.getByRole('region', { name: 'Interventions avec facture' })
  await expect(capture.getByRole('term')).toHaveText(['Île-de-France', 'Lyon'])
  await expect(capture.getByText('98,4 %')).toBeVisible()
  await expect(capture.getByText('91,3 %')).toBeVisible()
  await expect(page.getByText(/^Cible proposée : /)).toHaveCount(6)
  await expect(page.getByRole('region', { name: 'Prise des demandes de devis' }).getByText("non mesurable sur l'historique")).toHaveCount(2)
  await expect(page.getByRole('figure')).toHaveCount(2)
  await expect(page.getByText(/Mois incomplets.*octobre 2026, novembre 2026/)).toBeVisible()
  await page.getByRole('link', { name: 'Écarts potentiels à vérifier (HT)' }).click()
  await expect(page).toHaveURL(/\/preuve/)
})

type Mesure = { cle: string; libelle: string; unite: string; valeur: number | null; numerateur: number; denominateur: number }

const ecrire = (valeur: number, options?: Intl.NumberFormatOptions) => new Intl.NumberFormat('fr-FR', options).format(valeur)
const ECRITURES: Record<string, (valeur: number) => string> = {
  taux: (v) => ecrire(v, { style: 'percent', maximumFractionDigits: 1 }),
  euros: (v) => ecrire(v, { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 }),
  jours: (v) => ecrire(v) + (v > 1 ? ' jours' : ' jour'),
}

test('les six tuiles affichent, agence par agence, ce que répond l’API', async ({ page, request }) => {
  await remettreAZero(request)
  await page.goto('/dirigeant')
  for (const [colonne, agence] of ['idf', 'lyon'].entries()) {
    const reponse = await request.get('/api/indicateurs?agence=' + agence)
    const { indicateurs }: { indicateurs: Mesure[] } = await reponse.json()
    expect(indicateurs).toHaveLength(6)
    for (const { libelle, unite, valeur, numerateur, denominateur } of indicateurs) {
      const bloc = page.getByRole('region', { name: libelle }).locator('dl > div').nth(colonne)
      if (valeur === null) await expect(bloc, libelle).toContainText("non mesurable sur l'historique")
      else await expect(bloc, libelle).toContainText(`${ECRITURES[unite](valeur)}${ecrire(numerateur)} sur ${ecrire(denominateur)}`)
    }
  }
})

test('la courbe se lit mois par mois, et son tableau garde les douze mois', async ({ page }) => {
  await page.goto('/dirigeant')
  const fuite = page.getByRole('region', { name: 'Écarts potentiels à vérifier (HT)' })
  await fuite.getByRole('img').hover({ position: { x: 2, y: 20 } })
  await expect(fuite.getByRole('figure').locator('figcaption')).toContainText('décembre 2025')
  await fuite.getByText('Voir les 12 mois').click()
  await expect(fuite.getByRole('row')).toHaveCount(13)
})

test('chaque mois de la récurrence ouvre la preuve de son agence', async ({ page }) => {
  await page.goto('/dirigeant')
  const recurrence = page.getByRole('region', { name: 'Est-ce que ça se reproduit ?' })
  await expect(recurrence.getByText('sur les 10 mois clos disponibles')).toHaveCount(2)
  await expect(recurrence.getByRole('link')).toHaveCount(20)
  await recurrence.getByRole('link', { name: /avr\. 26/ }).first().click()
  await expect(page).toHaveURL(/agence=idf&mois=2026-04/)
  await expect(page.getByLabel('Agence')).toHaveValue('idf')
})
