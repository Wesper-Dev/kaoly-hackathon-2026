import { expect, test, type Page } from '@playwright/test'

const IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
const FIREFOX = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0'

type Scenario = { son: 'fort' | 'muet' | 'refuse' | 'occupe'; parole?: string; finApresMs?: number }
type Trace = { demarrages: number; continu: boolean; pistes: MediaStreamTrack[] }
type FenetreTracee = Window & { trace: Trace }

/** La reconnaissance et le micro sont simulés : ces parcours couvrent nos messages, pas la transcription réelle. */
async function ouvrir(page: Page, scenario: Scenario) {
  await page.addInitScript(({ son, parole, finApresMs }: Scenario) => {
    const trace: Trace = { demarrages: 0, continu: false, pistes: [] }
    class MoteurSimule {
      continuous = false
      onresult = (_: unknown) => {}
      onerror = (_: unknown) => {}
      onend = () => {}
      start() {
        trace.demarrages++
        trace.continu = this.continuous
        if (parole) setTimeout(() => this.onresult({ results: [{ isFinal: true, 0: { transcript: parole } }] }), 100)
        if (!finApresMs) return
        setTimeout(() => { if (!parole) this.onerror({ error: 'no-speech' }); this.onend() }, finApresMs)
      }
      stop() { this.onend() }
      abort() { this.onend() }
    }
    const getUserMedia = async () => {
      if (son === 'refuse') throw new DOMException('refus', 'NotAllowedError')
      if (son === 'occupe') throw new DOMException('occupé', 'NotReadableError')
      const contexte = new AudioContext()
      const source = new OscillatorNode(contexte)
      const sortie = contexte.createMediaStreamDestination()
      source.connect(new GainNode(contexte, { gain: son === 'fort' ? 0.3 : 0 })).connect(sortie)
      source.start()
      trace.pistes.push(...sortie.stream.getTracks())
      return sortie.stream
    }
    Object.defineProperty(navigator, 'mediaDevices', { value: { getUserMedia } })
    Object.assign(window, { trace, SpeechRecognition: MoteurSimule, webkitSpeechRecognition: MoteurSimule })
  }, scenario)
  await page.goto('/t?dossier=LY25-0646')
  await page.getByLabel('Compte rendu').fill('Déjà écrit.')
  await page.getByRole('button', { name: 'Parler' }).click()
}

const lireTrace = (page: Page) => page.evaluate(() => {
  const { demarrages, continu, pistes } = (window as unknown as FenetreTracee).trace
  return { demarrages, continu, pistes: pistes.map((piste) => piste.readyState) }
})

test('du son sans transcription : le témoin bouge, le message le dit, le micro est libéré à l’arrêt', async ({ page }) => {
  await ouvrir(page, { son: 'fort' })
  await expect.poll(async () => Number(await page.getByRole('meter', { name: 'Niveau du micro' }).getAttribute('aria-valuenow'))).toBeGreaterThan(20)
  await expect(page.getByRole('alert')).toContainText("J'entends du son mais le navigateur ne transcrit pas.", { timeout: 8000 })
  await page.getByRole('button', { name: 'Arrêter' }).click()
  await expect(page.getByRole('button', { name: 'Parler' })).toBeVisible()
  await expect(page.getByRole('meter')).toHaveCount(0)
  await expect(page.getByRole('alert')).toContainText('ne transcrit pas')
  expect((await lireTrace(page)).pistes).toEqual(['ended'])
  await expect(page.getByLabel('Compte rendu')).toBeEditable()
  await expect(page.getByLabel('Compte rendu')).toHaveValue('Déjà écrit.')
})

test('un micro muet est signalé', async ({ page }) => {
  await ouvrir(page, { son: 'muet' })
  await expect(page.getByRole('alert')).toContainText('Le micro ne capte rien', { timeout: 8000 })
})

test('un micro refusé est signalé', async ({ page }) => {
  await ouvrir(page, { son: 'refuse' })
  await expect(page.getByRole('alert')).toContainText('Le micro est bloqué')
})

test('trois silences d’affilée arrêtent l’écoute au lieu de la relancer sans fin', async ({ page }) => {
  await ouvrir(page, { son: 'fort', finApresMs: 400 })
  await expect(page.getByRole('button', { name: 'Parler' })).toBeVisible()
  await expect(page.getByRole('alert')).toContainText('ne transcrit pas')
  await page.waitForTimeout(1000)
  expect((await lireTrace(page)).demarrages).toBe(3)
})

test('sans message, une parole transcrite reste écrite', async ({ page }) => {
  await ouvrir(page, { son: 'fort', parole: 'Joint remplacé.' })
  await expect(page.getByLabel('Compte rendu')).toHaveValue('Déjà écrit. Joint remplacé.')
  await page.waitForTimeout(6500)
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test('un micro que le témoin ne peut pas ouvrir n’arrête pas une dictée qui marche', async ({ page }) => {
  await ouvrir(page, { son: 'occupe', parole: 'Joint remplacé.' })
  await expect(page.getByLabel('Compte rendu')).toHaveValue('Déjà écrit. Joint remplacé.')
  await expect(page.getByRole('button', { name: 'Arrêter' })).toBeVisible()
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test.describe('iPhone', () => {
  test.use({ userAgent: IPHONE })

  test('après un silence, le bouton redevient « Parler » et le texte reste', async ({ page }) => {
    await ouvrir(page, { son: 'fort', parole: 'Joint remplacé.', finApresMs: 400 })
    await expect(page.getByRole('button', { name: 'Parler' })).toBeVisible()
    await expect(page.getByLabel('Compte rendu')).toHaveValue('Déjà écrit. Joint remplacé.')
    await expect(page.getByLabel('Compte rendu')).toBeEditable()
    await page.waitForTimeout(800)
    expect(await lireTrace(page)).toEqual({ demarrages: 1, continu: false, pistes: [] })
  })

  test('rien de transcrit : le micro n’est vérifié qu’une fois la reconnaissance coupée', async ({ page }) => {
    await ouvrir(page, { son: 'fort' })
    await page.waitForTimeout(1500)
    expect((await lireTrace(page)).pistes).toEqual([])
    await expect(page.getByRole('alert')).toContainText('ne transcrit pas', { timeout: 12_000 })
    await expect(page.getByRole('button', { name: 'Parler' })).toBeVisible()
    expect(await lireTrace(page)).toEqual({ demarrages: 1, continu: false, pistes: ['ended'] })
  })
})

test.describe('sans reconnaissance vocale', () => {
  test.use({ userAgent: FIREFOX })

  test('le navigateur détecté est nommé et le texte reste à taper', async ({ page }) => {
    await page.addInitScript(() => Object.assign(window, { SpeechRecognition: undefined, webkitSpeechRecognition: undefined }))
    await page.goto('/t?dossier=LY25-0646')
    await expect(page.getByText('Navigateur détecté : Firefox')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Parler' })).toHaveCount(0)
    await expect(page.getByLabel('Compte rendu')).toBeEditable()
  })
})
