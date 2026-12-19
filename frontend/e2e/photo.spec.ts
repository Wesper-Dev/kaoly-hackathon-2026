import { expect, test, type Page, type Route } from '@playwright/test'
import { remettreAZero } from './remise-a-zero.ts'

const BON = 'LY25-0646'
const LU = 'Compresseur remplacé, réf COMP-KAL-100\n1 h sur place, tout refonctionne'

/** Une grande image, comme celle d'un téléphone : l'écran doit la réduire avant l'envoi. */
async function photographier(page: Page) {
  const image = await page.evaluate(() => {
    const toile = document.createElement('canvas')
    toile.width = 3000
    toile.height = 2000
    toile.getContext('2d')!.fillRect(100, 100, 800, 40)
    return toile.toDataURL('image/png').split(',')[1]
  })
  await page.getByLabel('Photo du bon').setInputFiles({ name: 'bon.png', mimeType: 'image/png', buffer: Buffer.from(image, 'base64') })
}

function mesurer(page: Page, base64: string) {
  return page.evaluate(async (contenu) => {
    const image = await createImageBitmap(await (await fetch('data:image/jpeg;base64,' + contenu)).blob())
    return [image.width, image.height]
  }, base64)
}

test.beforeEach(async ({ page, request }) => {
  await remettreAZero(request)
  await page.goto('/t?dossier=' + BON)
  await expect(page.getByRole('button', { name: 'Photographier le bon' })).toBeEnabled()
})

test('la photo réduite remplit le compte rendu, puis le parcours habituel continue', async ({ page }) => {
  let image = ''
  await page.route('**/api/photo', async (route) => {
    image = route.request().postDataJSON().image
    await route.fulfill({ json: { texte: LU } })
  })
  await page.getByLabel('Compte rendu').fill('Vu avec le chef.')
  await photographier(page)
  await expect(page.getByLabel('Compte rendu')).toHaveValue('Vu avec le chef.\n' + LU)
  expect(await mesurer(page, image)).toEqual([1600, 1067])
  await page.getByRole('button', { name: 'Comprendre le compte rendu' }).click()
  await expect(page.getByRole('list', { name: 'Pièces posées' }).getByText('COMP-KAL-100 ·')).toBeVisible()
})

test('pendant la lecture, Parler et Comprendre attendent', async ({ page }) => {
  let repondre = () => {}
  const attente = new Promise<void>((resolve) => { repondre = resolve })
  await page.route('**/api/photo', async (route) => {
    await attente
    await route.fulfill({ json: { texte: LU } })
  })
  const boutons = ['Parler', 'Photographier le bon', 'Comprendre le compte rendu'].map((name) => page.getByRole('button', { name }))
  await page.getByLabel('Compte rendu').fill('Vu avec le chef.')
  await photographier(page)
  await expect(page.getByText('Lecture du bon en cours…')).toBeVisible()
  for (const bouton of boutons) await expect(bouton).toBeDisabled()
  repondre()
  await expect(page.getByLabel('Compte rendu')).toHaveValue('Vu avec le chef.\n' + LU)
  for (const bouton of boutons) await expect(bouton).toBeEnabled()
})

const PANNES: [string, (route: Route) => Promise<void>, string][] = [
  ['sans clé', (route) => route.fulfill({ status: 503, json: { detail: 'Lecture de photo non configurée' } }), 'Lecture de photo non configurée'],
  ['photo trop lourde', (route) => route.fulfill({ status: 413, json: { detail: 'Photo trop lourde : 4 Mo au plus' } }), 'Photo trop lourde'],
  ['réseau coupé', (route) => route.abort(), 'Relais ne répond pas'],
]
for (const [cas, traiter, message] of PANNES) {
  test(`${cas} : le message est clair et le champ reste modifiable`, async ({ page }) => {
    await page.route('**/api/photo', traiter)
    await page.getByLabel('Compte rendu').fill('Vu avec le chef.')
    await photographier(page)
    await expect(page.getByText(message)).toBeVisible()
    await expect(page.getByLabel('Compte rendu')).toHaveValue('Vu avec le chef.')
    await page.getByLabel('Compte rendu').fill('Sonde changée.')
    await expect(page.getByRole('button', { name: 'Comprendre le compte rendu' })).toBeEnabled()
  })
}

test('image que le navigateur ne sait pas ouvrir : le format est dit', async ({ page }) => {
  await page.getByLabel('Photo du bon').setInputFiles({ name: 'bon.heic', mimeType: 'image/heic', buffer: Buffer.from('illisible') })
  await expect(page.getByText('Format non lu : prends la photo depuis le bouton')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Photographier le bon' })).toBeEnabled()
})

test('photo prise de côté : elle part à l\'endroit', async ({ page }) => {
  const jpeg = Buffer.from(await page.evaluate(() => {
    const toile = document.createElement('canvas')
    toile.width = 800
    toile.height = 400
    return toile.toDataURL('image/jpeg').split(',')[1]
  }), 'base64')
  // Bloc EXIF minimal : orientation 6, l'appareil tenu debout.
  const exif = Buffer.from('ffe1002245786966000049492a0008000000010012010300010000000600000000000000', 'hex')
  const envoi = page.waitForRequest('**/api/photo')
  await page.route('**/api/photo', (route) => route.fulfill({ json: { texte: LU } }))
  await page.getByLabel('Photo du bon').setInputFiles({
    name: 'bon.jpg', mimeType: 'image/jpeg', buffer: Buffer.concat([jpeg.subarray(0, 2), exif, jpeg.subarray(2)]),
  })
  expect(await mesurer(page, (await envoi).postDataJSON().image)).toEqual([400, 800])
})
