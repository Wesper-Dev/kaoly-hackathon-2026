import { expect, test } from '@playwright/test'
import { remettreAZero } from './remise-a-zero.ts'

test.beforeEach(async ({ request }) => {
  await remettreAZero(request)
})

test('la file met l’urgence en haut, puis mène au dossier', async ({ page }) => {
  await page.goto('/a-facturer')
  const premiers = page.getByRole('region', { name: 'Bons à vérifier en priorité' }).getByRole('listitem')
  await expect(premiers).toHaveCount(10)
  await expect(premiers.first()).toContainText('reste 1 jour')
  await expect(page.getByText('317 bons, sans facture rattachée, à vérifier')).toBeVisible()
  await expect(page.getByRole('main')).not.toContainText(/perdu/i)
  await premiers.first().getByRole('link').click()
  await expect(page).toHaveURL(/\/d\/LY26-5055$/)
})

test('la file se filtre par agence et se déplie', async ({ page }) => {
  await page.goto('/a-facturer')
  const suite = page.getByRole('region', { name: 'Ensuite' })
  await expect(suite.getByRole('listitem')).toHaveCount(20)
  await suite.getByRole('button', { name: /Afficher les/ }).click()
  await expect(suite.getByRole('listitem')).toHaveCount(307)
  await page.getByLabel('Agence').selectOption('idf')
  await expect(page.getByRole('region', { name: 'Bons à vérifier en priorité' }).getByRole('listitem')).toHaveCount(1)
  await expect(page.getByText('Aucune facture à corriger ici.')).toBeVisible()
})

test('les factures trop élevées et non réglées se corrigent avant la relance', async ({ page }) => {
  await page.goto('/a-facturer')
  const bloc = page.getByRole('region', { name: 'Factures à vérifier avant relance' })
  await expect(bloc).toContainText('36 à vérifier')
  await expect(bloc.getByRole('listitem').first()).toContainText('en trop ?')
})

test('rien ne déborde sur un téléphone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/a-facturer')
  await expect(page.getByRole('region', { name: 'Factures à vérifier avant relance' }).getByRole('listitem').first()).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0)
})
