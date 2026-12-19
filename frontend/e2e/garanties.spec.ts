import { expect, test } from '@playwright/test'

test('les garanties à réclamer, et une demande prête à copier', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.goto('/garanties')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Quels avoirs demander aux fabricants ?')
  await expect(page.getByText('Formule Premium')).toBeVisible()
  await expect(page.getByText(/37 demandes acceptées sur 51 tranchées/)).toBeVisible()

  const ligne = page.getByRole('list', { name: 'Par urgence' }).getByRole('listitem').filter({ hasText: 'INT-IDF-2026-18888' })
  await expect(ligne).toContainText('567,30')
  await expect(ligne).toContainText('6 jours restants')
  await ligne.getByText('Préparer la demande').click()
  await ligne.getByRole('button', { name: 'Copier la demande' }).click()
  await expect(ligne.getByRole('status')).toHaveText('Copié.')
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain('COMP-GLA-100')
})

test('rien ne déborde sur un téléphone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/garanties')
  await page.getByText('Préparer la demande').first().click()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})
