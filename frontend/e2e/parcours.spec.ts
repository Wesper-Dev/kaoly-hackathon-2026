import { randomInt } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { expect, test as base, type Page } from '@playwright/test'
import { remettreAZero } from './remise-a-zero.ts'

/** Chaque parcours est un visiteur distinct : l'API limite les écritures par adresse, la suite entière la dépasserait. */
const test = base.extend({
  extraHTTPHeaders: async ({}, use) => use({ 'x-forwarded-for': `10.${randomInt(256)}.${randomInt(256)}.${randomInt(256)}` }),
})

const BON = 'LY25-0646'

async function jeSuis(page: Page, role: string) {
  await page.getByLabel('Je suis').selectOption({ label: role })
}

async function cocherLesPoints(page: Page) {
  const points = page.getByRole('group', { name: /À vérifier/ }).getByRole('checkbox')
  await points.first().waitFor()
  for (const point of await points.all()) await point.check()
}

test.beforeEach(async ({ request }) => {
  await remettreAZero(request)
})

test('de la dictée à la facture validée, avec un second navigateur sur le même dossier', async ({ page, browser }) => {
  await page.goto('/')
  await page.getByRole('searchbox').fill(BON)
  await page.getByRole('region', { name: 'Recherche de dossier' }).getByRole('link', { name: new RegExp(BON) }).click()
  await expect(page).toHaveURL(new RegExp('/d/' + BON))
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Grand Hôtel Ambre')
  await expect(page.getByText('Aucune demande sur ce dossier.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Je prends' })).toHaveCount(0)

  // Le technicien tape son compte rendu et le confirme.
  await page.goto('/t?dossier=' + BON)
  await jeSuis(page, 'Technicien')
  await page.getByLabel('Compte rendu').fill('Compresseur remplacé, référence COMP-KAL-100, une heure sur place, tout refonctionne. Le client veut un devis pour remplacer la vitrine.')
  await page.getByRole('button', { name: 'Comprendre le compte rendu' }).click()
  await expect(page.getByRole('heading', { name: 'Ce que Relais a compris' })).toBeVisible()
  await expect(page.getByRole('list', { name: 'Pièces posées' }).getByText('COMP-KAL-100')).toBeVisible()
  await cocherLesPoints(page)
  await page.getByRole('button', { name: 'Confirmer' }).click()
  await expect(page.getByRole('heading', { name: 'La suite de ton dossier' })).toBeVisible()
  await expect(page.getByRole('list', { name: 'La suite de ton dossier' }).getByRole('listitem')).toHaveCount(3)

  // Le conseiller garde le dossier ouvert dans un autre navigateur.
  const autre = await browser.newContext({ locale: 'fr-FR', timezoneId: 'Europe/Paris' })
  const conseiller = await autre.newPage()
  await conseiller.goto('/d/' + BON)
  await expect(conseiller.getByRole('button', { name: 'Je prends' })).toBeVisible()
  let rechargements = 0
  conseiller.on('load', () => rechargements++)

  await page.goto('/d/' + BON)
  await jeSuis(page, 'Service devis')
  const nom = await page.getByLabel('Nom affiché').innerText()
  expect(nom).not.toBe('')
  await page.getByRole('button', { name: 'Je prends' }).click()
  await expect(conseiller.getByText(new RegExp('Pris par ' + nom + '.*\\d{2}:\\d{2}'))).toBeVisible({ timeout: 3000 })
  expect(rechargements).toBe(0)
  await autre.close()

  // Prendre le devis ne change pas le responsable du dossier.
  const nomme = (titre: string) => page.getByRole('term').filter({ hasText: titre }).locator('..')
  await expect(nomme('Responsable du dossier')).toContainText('Maxime Rodriguez')
  await expect(nomme('Preneur du devis')).toContainText(nom)

  // La comptabilité ouvre une règle, révèle la facture d'origine, corrige puis valide.
  await jeSuis(page, 'Comptabilité')
  const ligne = page.getByRole('listitem').filter({ hasText: 'Compresseur' }).filter({ has: page.getByRole('button') }).first()
  await ligne.getByRole('button', { name: /Compresseur/ }).click()
  await expect(ligne.getByText('Tarif', { exact: true })).toBeVisible()

  const origine = page.getByText("Réellement facturé à l'époque")
  await expect(origine).toHaveCount(0)
  await page.getByRole('button', { name: "Révéler la facture d'origine" }).click()
  await expect(origine).toContainText('LY-F2025-00651')

  await ligne.getByRole('button', { name: 'Corriger cette ligne' }).click()
  await ligne.getByLabel('Nouvelle valeur').fill('2')
  await expect(ligne.getByRole('button', { name: 'Enregistrer la correction' })).toBeDisabled()
  await ligne.getByLabel('Raison').fill('Deux compresseurs posés, vu avec le technicien')
  // Le rafraîchissement chaque seconde ne doit pas effacer la saisie.
  await page.waitForTimeout(2500)
  await expect(ligne.getByLabel('Nouvelle valeur')).toHaveValue('2')
  await ligne.getByRole('button', { name: 'Enregistrer la correction' }).click()
  await expect(page.getByText(/Deux compresseurs posés/).first()).toBeVisible()

  await page.getByRole('button', { name: 'Valider la facture' }).click()
  await expect(page.getByText('Facture validée').first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Valider la facture' })).toHaveCount(0)
})

test('la dictée vocale écrit le texte au fil de la parole, puis rend la main', async ({ page }) => {
  // Le moteur vocal du navigateur est simulé : ce test couvre notre code, pas la reconnaissance elle-même.
  await page.addInitScript(() => {
    class MoteurSimule {
      lang = ''
      onresult = (_: unknown) => {}
      onend = () => {}
      start() {
        const dit = (transcript: string, isFinal: boolean) => this.onresult({ results: [{ isFinal, 0: { transcript } }] })
        setTimeout(() => dit('compresseur', false), 100)
        setTimeout(() => dit('compresseur remplacé ' + this.lang, true), 300)
      }
      stop() { this.onend() }
      abort() { this.onend() }
    }
    Object.assign(window, { SpeechRecognition: MoteurSimule, webkitSpeechRecognition: MoteurSimule })
  })
  await page.goto('/t?dossier=' + BON)
  await page.getByRole('button', { name: 'Parler' }).click()
  await expect(page.getByLabel('Compte rendu')).toHaveValue('compresseur remplacé fr-FR')
  await page.getByRole('button', { name: 'Arrêter' }).click()
  await expect(page.getByRole('button', { name: 'Parler' })).toBeVisible()
  await expect(page.getByLabel('Compte rendu')).toBeEditable()
})

test('une référence incertaine se choisit parmi les candidats ou dans le catalogue', async ({ page }) => {
  await page.goto('/t?dossier=' + BON)
  await page.getByLabel('Compte rendu').fill('joint de porte remplacé, une heure sur place, ça refonctionne')
  await page.getByRole('button', { name: 'Comprendre le compte rendu' }).click()
  const posees = page.getByRole('list', { name: 'Pièces posées' })
  await expect(posees.getByText('Référence à choisir')).toBeVisible()
  await cocherLesPoints(page)
  await expect(page.getByRole('button', { name: 'Confirmer' })).toBeDisabled()
  const candidats = posees.getByRole('button', { name: /JOINT-/ })
  expect(await candidats.count()).toBeLessThanOrEqual(5)
  await expect(posees.getByRole('searchbox')).toBeVisible()
  await candidats.first().click()
  await expect(candidats.first()).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByRole('button', { name: 'Confirmer' })).toBeEnabled()
  // La bonne pièce n'est pas toujours proposée : la recherche reste là après un premier choix.
  await posees.getByRole('searchbox').fill('COMP-KAL-100')
  await posees.getByRole('button', { name: /COMP-KAL-100/ }).click()
  await expect(posees.getByText(/^COMP-KAL-100/)).toBeVisible()
  await expect(posees.getByRole('searchbox')).toHaveValue('')

  await page.getByRole('button', { name: 'Ajouter une pièce' }).last().click()
  await page.getByRole('searchbox').last().fill('CONTA-UNI-100')
  await page.getByRole('button', { name: /CONTA-UNI-100/ }).click()
  await expect(page.getByRole('list', { name: 'Pièces à commander' }).getByText('CONTA-UNI-100')).toBeVisible()
  await page.getByRole('button', { name: 'Confirmer' }).click()
  await expect(page.getByRole('heading', { name: 'La suite de ton dossier' })).toBeVisible()
})

test('si l’IA est injoignable, un bouton renvoie le même texte', async ({ page }) => {
  // L'état de l'IA est simulé : le ticket vient de la vraie API, seuls son mode et son motif changent.
  const envois: string[] = []
  await page.route('**/api/dictee', async (route) => {
    envois.push(route.request().postDataJSON().texte)
    const ticket = await (await route.fetch()).json()
    const joignable = envois.length > 2
    await route.fulfill({ json: { ...ticket, mode: joignable ? 'ia' : 'secours', motif_secours: joignable ? null : 'IA injoignable' } })
  })
  await page.goto('/t?dossier=' + BON)
  await page.getByLabel('Compte rendu').fill('Compresseur remplacé, référence COMP-KAL-100.')
  await page.getByRole('button', { name: 'Comprendre le compte rendu' }).click()
  const reessayer = page.getByRole('button', { name: "Réessayer avec l'IA" })
  await page.getByLabel('Temps sur place, en heures').fill('3')
  await reessayer.click()
  await expect(page.getByText("L'IA ne répond toujours pas")).toBeVisible()
  await expect(page.getByLabel('Temps sur place, en heures')).toHaveValue('3')
  await reessayer.click()
  await expect(page.getByText('Mode secours')).toHaveCount(0)
  await expect(reessayer).toHaveCount(0)
  expect(envois).toEqual(Array(3).fill('Compresseur remplacé, référence COMP-KAL-100.'))
})

for (const bon of ['PLAN-2026-0010', 'INT-IDF-2026-18297']) {
  test(`${bon} : de la dictée à la facture validée`, async ({ page }) => {
    await page.goto('/t?dossier=' + bon)
    await page.getByLabel('Compte rendu').fill('Contacteur remplacé, référence CONTA-UNI-100, deux heures sur place, panne résolue.')
    await page.getByRole('button', { name: 'Comprendre le compte rendu' }).click()
    await cocherLesPoints(page)
    await page.getByRole('button', { name: 'Confirmer' }).click()
    await page.getByRole('link', { name: 'Voir le dossier' }).click()
    await jeSuis(page, 'Comptabilité')
    await page.getByRole('button', { name: 'Valider la facture' }).click()
    await expect(page.getByText(/Facture validée par/)).toBeVisible()
    await page.goto('/t?dossier=' + bon)
    await expect(page.getByRole('alert')).toContainText('déjà validée')
  })
}

test('la preuve sépare couverture, justesse et écarts potentiels, et montre un faux positif écarté', async ({ page }) => {
  await page.goto('/preuve')
  await expect(page.getByLabel('Mois')).toHaveValue('2026-04')
  await expect(page.getByText('Les mois récents ne sont pas définitifs')).toBeVisible()
  for (const mesure of ['Couverture', 'Justesse', 'Écarts potentiels']) {
    await expect(page.getByRole('term').filter({ hasText: mesure })).toBeVisible()
  }
  await expect(page.getByText('sans quantité supposée')).toBeVisible()
  await expect(page.getByText(/^à quantité supposée/)).toBeVisible()
  await expect(page.locator('main')).not.toContainText(/oubli/i)
  await expect(page.getByText(/^dont 2 contrôles d'étanchéité, hors de notre offre : 52 écarts, 8\s988,87\s€ au périmètre de notre offre$/)).toBeVisible()
  for (const nom of ['Trop-facturations possibles', 'À revoir']) await expect(page.getByRole('term').filter({ hasText: nom })).toBeVisible()
  const telechargement = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Télécharger la liste complète (CSV)' }).click()
  const liste = readFileSync(await (await telechargement).path(), 'utf8')
  expect(liste.trim().split('\n').length).toBeGreaterThan(54 + 16 + 73)
  const ecartes = page.getByRole('heading', { name: 'Faux positif écarté' })
  await expect(ecartes).toBeVisible()
  await page.getByLabel('Mois').selectOption('2026-09')
  await expect(page).toHaveURL(/mois=2026-09/)
  await expect(ecartes).toBeVisible()
  await page.getByRole('link', { name: /^LY26-/ }).first().click()
  await expect(page.getByRole('heading', { name: 'Facture préparée' })).toBeVisible()
})

test('la preuve se rejoue aussi en Île-de-France, sur le même mois', async ({ page }) => {
  await page.goto('/preuve')
  await page.getByLabel('Agence').selectOption({ label: 'Île-de-France' })
  await expect(page).toHaveURL(/agence=idf&mois=2026-04/)
  await expect(page.getByRole('term').filter({ hasText: 'Écarts potentiels' })).toBeVisible()
  await expect(page.getByRole('link', { name: /^INT-IDF-/ }).first()).toBeVisible()
  await expect(page.getByRole('link', { name: /CSV/ })).toHaveAttribute('href', /agence=idf&mois=2026-04/)
})

test('deux visiteurs qui se suivent, sans remise à zéro, vont chacun au bout de la démonstration', async ({ browser }) => {
  const racontes: string[] = []
  for (const visiteur of ['premier', 'second']) {
    const contexte = await browser.newContext({ locale: 'fr-FR', timezoneId: 'Europe/Paris' })
    const page = await contexte.newPage()
    await page.goto('/')
    await expect(page.getByText(/à zéro/)).toHaveCount(0)
    await expect(page.getByRole('link', { name: 'Comparer le bon et la facture de Lyon' })).toHaveAttribute('href', '/d/' + BON)
    await expect(page.getByRole('button', { name: 'Un autre dépannage' })).toBeVisible()
    await page.getByRole('main').getByRole('link', { name: 'Dicter un compte rendu' }).click()
    await expect(page).toHaveURL(/dossier=/)
    racontes.push(new URL(page.url()).searchParams.get('dossier')!)
    await page.getByLabel('Compte rendu').fill('Un contacteur remplacé, référence CONTA-UNI-100, deux heures sur place, panne résolue.')
    await page.getByRole('button', { name: 'Comprendre le compte rendu' }).click()
    await expect(page.getByText('CONTA-UNI-100 · référence trouvée'), visiteur).toBeVisible()
    for (const point of await page.getByRole('checkbox').all()) await point.check()
    await page.getByRole('button', { name: 'Confirmer' }).click()
    await page.getByRole('link', { name: 'Voir le dossier' }).click()
    await page.getByRole('button', { name: 'Continuer en tant que Comptabilité' }).click()
    await page.getByRole('button', { name: /^(Valider la facture|Confirmer : rien à facturer)$/ }).click()
    await expect(page.getByText(/Facture validée par Maxime Rodriguez/)).toBeVisible()
    await contexte.close()
  }
  expect(racontes[0]).toBe('PLAN-2026-0182')
  expect(racontes[1]).not.toBe(racontes[0])
})

test('« Un autre dépannage » en propose un différent', async ({ page }) => {
  await page.goto('/')
  const carte = page.getByRole('main').getByRole('link', { name: 'Dicter un compte rendu' })
  await expect(carte).toHaveAttribute('href', /PLAN-2026-0182/)
  await page.getByRole('button', { name: 'Un autre dépannage' }).click()
  await expect(carte).toHaveAttribute('href', /dossier=PLAN-(?!2026-0182)/)
})

test('l’accueil liste les devis sans preneur, et la prise en charge les en retire', async ({ page, request }) => {
  await page.goto('/')
  const bloc = page.getByRole('region', { name: 'Devis sans preneur' })
  await expect(bloc.getByText("Aucune demande n'attend")).toBeVisible()
  for (const dossier of [BON, 'PLAN-2026-0010']) {
    const dictee = await request.post('/api/dictee', { data: { intervention_id: dossier, texte: 'Le client veut un devis pour une machine neuve.' } })
    const envoi = await request.post('/api/dossiers/' + dossier + '/ticket', { data: { ticket: { ...(await dictee.json()), a_confirmer: [] }, auteur: 'Romain Maillard' } })
    expect(envoi.ok()).toBeTruthy()
  }
  await page.reload()
  await expect(bloc.getByRole('link')).toHaveText([new RegExp(BON), /PLAN-2026-0010/])
  await bloc.getByRole('link').first().click()
  await jeSuis(page, 'Service devis')
  await page.getByRole('button', { name: 'Je prends' }).click()
  await expect(page.getByText(/Pris par Loïc Riviere/)).toBeVisible()
  await page.goto('/')
  await expect(bloc.getByRole('link')).toHaveText([/PLAN-2026-0010/])
})

test('un client sous contrat ne paie rien, et la comptabilité le confirme', async ({ page }) => {
  await page.goto('/d/LY26-4328')
  await expect(page.getByText('depuis le 01/07/2015').first()).toBeVisible()
  await jeSuis(page, 'Comptabilité')
  await page.getByRole('button', { name: 'Confirmer : rien à facturer' }).click()
  await expect(page.getByText(/Facture validée par Maxime Rodriguez/)).toBeVisible()
})

test('un point à vérifier non coché bloque la confirmation puis la validation', async ({ page }) => {
  await page.goto('/d/' + BON)
  await jeSuis(page, 'Comptabilité')
  const valider = page.getByRole('button', { name: 'Valider la facture' })
  await expect(page.getByRole('checkbox', { name: /Quantité de pièce non écrite/ })).toBeVisible()
  await expect(valider).toBeDisabled()
  await cocherLesPoints(page)
  const envoi = page.waitForRequest('**/facture/valider')
  await valider.click()
  expect((await envoi).postDataJSON().points_regles).toEqual(['QUANTITE_SUPPOSEE'])
  await expect(page.getByText(/Facture validée par/)).toBeVisible()
  await remettreAZero(page.request)

  await page.goto('/t?dossier=' + BON)
  await page.getByLabel('Compte rendu').fill('Compresseur remplacé, référence COMP-KAL-100.')
  await page.getByRole('button', { name: 'Comprendre le compte rendu' }).click()
  const confirmer = page.getByRole('button', { name: 'Confirmer' })
  await expect(page.getByRole('checkbox', { name: /Durée sur place/ })).toBeVisible()
  await expect(confirmer).toBeDisabled()
  await cocherLesPoints(page)
  await confirmer.click()
  await expect(page.getByRole('heading', { name: 'La suite de ton dossier' })).toBeVisible()
})

test('hors comptabilité, la facture se lit, et un clic suffit pour pouvoir la valider', async ({ page }) => {
  await page.goto('/d/' + BON)
  const valider = page.getByRole('button', { name: 'Valider la facture' })
  const corriger = page.getByRole('button', { name: 'Corriger cette ligne' })
  const ligne = page.getByRole('listitem').filter({ has: page.getByRole('button', { name: /^Compresseur/ }) })
  await ligne.getByRole('button', { name: /^Compresseur/ }).click()
  await expect(ligne.getByText('Tarif', { exact: true })).toBeVisible()
  await expect(page.getByText('Total HT')).toBeVisible()
  await expect(page.getByText('Réservé à la comptabilité')).toHaveCount(2)
  await expect(valider).toHaveCount(0)
  await expect(corriger).toHaveCount(0)

  await cocherLesPoints(page)
  await page.getByRole('button', { name: 'Continuer en tant que Comptabilité' }).last().click()
  await expect(page).toHaveURL(new RegExp('/d/' + BON + '$'))
  await expect(page.getByLabel('Je suis')).toHaveValue('comptabilite')
  await expect(page.getByText('Réservé à la comptabilité')).toHaveCount(0)
  await expect(page.getByRole('checkbox', { name: /Quantité de pièce non écrite/ })).toBeChecked()
  await expect(corriger).toBeVisible()
  await valider.click()
  await expect(page.getByText(/Facture validée par Maxime Rodriguez/)).toBeVisible()
})

test('une facture changée par quelqu’un d’autre ne se valide pas sans relecture', async ({ page, request }) => {
  const remplacerTicket = async (texte: string) => {
    const ticket = await (await request.post('/api/dictee', { data: { intervention_id: BON, texte } })).json()
    const envoi = await request.post('/api/dossiers/' + BON + '/ticket', { data: { ticket: { ...ticket, a_confirmer: [] }, auteur: 'Romain Maillard' } })
    expect(envoi.ok()).toBeTruthy()
  }
  await remplacerTicket('Un JOINT-UNI-107 remplacé, une heure sur place, ça marche.')
  const adresse = '**/api/dossiers/' + BON
  await page.goto('/d/' + BON)
  await jeSuis(page, 'Comptabilité')
  const valider = page.getByRole('button', { name: 'Valider la facture' })
  await expect(valider).toBeEnabled()

  // L'écran suit le dossier chaque seconde : il prévient dès que la facture affichée n'est plus celle qui a été lue.
  await remplacerTicket('Deux JOINT-UNI-107 remplacés, une heure sur place, ça marche.')
  await expect(page.getByText('La facture a changé pendant ta lecture.')).toBeVisible()
  await expect(valider).toHaveCount(0)
  await page.getByRole('button', { name: "J'ai relu la facture" }).click()
  await expect(valider).toBeEnabled()

  // Même sans ce suivi, le serveur refuse une version que la personne n'a pas vue.
  const affiche = await (await request.get('/api/dossiers/' + BON)).json()
  await page.route(adresse, (route) => route.fulfill({ json: affiche }))
  await page.waitForTimeout(1500)
  await remplacerTicket('Trois JOINT-UNI-107 remplacés, une heure sur place, ça marche.')
  const reponse = page.waitForResponse('**/facture/valider')
  await page.route('**/facture/valider', async (route) => { await page.unroute(adresse); await route.continue() })
  await valider.click()
  expect((await reponse).status()).toBe(409)
  await expect(page.getByRole('alert')).toContainText('La facture a changé')
  await expect(page.getByRole('button', { name: /3 × / })).toBeVisible()
  await valider.click()
  await expect(page.getByText(/Facture validée par/)).toBeVisible()
})

test('une correction de prix annonce les autres dossiers touchés avant d’être enregistrée', async ({ page }) => {
  await page.goto('/d/' + BON)
  await jeSuis(page, 'Comptabilité')
  const ligne = page.getByRole('listitem').filter({ has: page.getByRole('button', { name: /^Compresseur/ }) })
  await ligne.getByRole('button', { name: /^Compresseur/ }).click()
  await ligne.getByRole('button', { name: 'Corriger cette ligne' }).click()
  await ligne.getByLabel('Ce qui change').selectOption('prix_unitaire')
  await ligne.getByLabel('Nouvelle valeur').fill('1000')
  await ligne.getByLabel('Raison').fill('Prix revu avec le fournisseur')
  await ligne.getByRole('button', { name: 'Enregistrer la correction' }).click()
  await expect(ligne.getByText(/s'appliquera aussi à \d+ autres dossiers à valider/)).toBeVisible()
  await expect(ligne.getByText(/corrigé par/)).toHaveCount(0)
  await ligne.getByRole('button', { name: 'Confirmer pour tous ces dossiers' }).click()
  await expect(ligne.getByText(/Prix unitaire HT corrigé par Maxime Rodriguez/)).toBeVisible()
})

test('une correction ouverte se referme si la ligne change de pièce', async ({ page, request }) => {
  await page.goto('/d/' + BON)
  await jeSuis(page, 'Comptabilité')
  await page.getByRole('button', { name: /^Compresseur/ }).click()
  await page.getByRole('button', { name: 'Corriger cette ligne' }).click()
  await page.getByLabel('Nouvelle valeur').fill('1000')
  const ticket = await (await request.post('/api/dictee', { data: { intervention_id: BON, texte: 'Deux JOINT-UNI-107 remplacés, une heure sur place, ça marche.' } })).json()
  await request.post('/api/dossiers/' + BON + '/ticket', { data: { ticket: { ...ticket, a_confirmer: [] }, auteur: 'Romain Maillard' } })
  await expect(page.getByRole('button', { name: /^Joint de porte/ })).toBeVisible()
  await expect(page.getByLabel('Nouvelle valeur')).toHaveCount(0)
})

test('le refus de l’API pour un point non réglé s’affiche tel quel', async ({ page }) => {
  const detail = "Points à régler d'abord : Durée sur place non dite"
  await page.route('**/valider', (route) => route.fulfill({ status: 409, json: { detail } }))
  await page.goto('/d/' + BON)
  await jeSuis(page, 'Comptabilité')
  await cocherLesPoints(page)
  await page.getByRole('button', { name: 'Valider la facture' }).click()
  await expect(page.getByRole('alert')).toContainText(detail)
})

test('le client suit sa réparation depuis son lien, sans montant ni menu interne', async ({ page, browser }) => {
  await page.goto('/d/' + BON)
  await page.getByRole('button', { name: 'Lien de suivi pour le client' }).click()
  const adresse = await page.getByLabel('Adresse de suivi').inputValue()
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.getByRole('button', { name: 'Copier' }).click()
  await expect(page.getByText('Copié.')).toBeVisible()
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(adresse)

  const telephone = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: 'fr-FR' })
  const client = await telephone.newPage()
  await client.goto(adresse)
  await expect(client.getByRole('heading', { level: 1 })).toHaveText('Intervention terminée')
  for (const repere of ['Dernière étape', 'Et maintenant', 'Votre interlocuteur']) await expect(client.getByText(repere)).toBeVisible()
  await expect(client.getByText('Maxime Rodriguez')).toBeVisible()
  await expect(client.getByRole('navigation')).toHaveCount(0)
  await expect(client.getByLabel('Je suis')).toHaveCount(0)
  expect(await client.locator('body').innerText()).not.toContain('€')
  await client.goto('/suivi/' + BON + '-faux')
  await expect(client.getByRole('alert')).toContainText("n'est pas valable")
  await telephone.close()
})

test('une facture validée s’exporte en XML ; sans clé Stripe, aucun bouton de paiement', async ({ page }) => {
  await page.goto('/d/INT-IDF-2026-18297')
  await expect(page.getByRole('link', { name: /Exporter la facture/ })).toHaveCount(0)
  await jeSuis(page, 'Comptabilité')
  await page.getByRole('button', { name: 'Valider la facture' }).click()
  const telechargement = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Exporter la facture structurée (XML)' }).click()
  const fichier = await telechargement
  expect(fichier.suggestedFilename()).toBe('brouillon-facture-INT-IDF-2026-18297.xml')
  expect(readFileSync(await fichier.path(), 'utf8')).toContain('CrossIndustryInvoice')
  await expect(page.getByRole('button', { name: /lien de paiement/ })).toHaveCount(0)
})

test('le lien de paiement passe de créé à payé', async ({ page }) => {
  // Stripe et sa clé sont simulés ici : ce test couvre l'écran, pas l'encaissement.
  let etat = 'aucun'
  const paiement = () => ({ etat, mode: 'test', url: etat === 'aucun' ? null : 'https://checkout.stripe.com/c/pay/essai', paye_le: etat === 'paye' ? '2026-12-19T13:00:00+00:00' : null })
  await page.route('**/api/sante', async (route) => route.fulfill({ json: { ...(await (await route.fetch()).json()), paiement: 'actif (mode test)' } }))
  await page.route('**/paiement', (route) => route.fulfill({ json: paiement() }))
  await page.route('**/paiement/lien', (route) => { etat = 'en_attente'; return route.fulfill({ json: paiement() }) })
  await page.goto('/d/INT-IDF-2026-18297')
  await jeSuis(page, 'Comptabilité')
  await page.getByRole('button', { name: 'Valider la facture' }).click()
  await page.getByRole('button', { name: 'Créer un lien de paiement (mode test)' }).click()
  await expect(page.getByLabel('Lien de paiement')).toHaveValue(/checkout\.stripe\.com/)
  etat = 'paye'
  await expect(page.getByText(/Payé \(mode test\), le/)).toBeVisible({ timeout: 8000 })
})

test('un dossier inconnu et une recherche vide le disent clairement', async ({ page }) => {
  await page.goto('/d/INCONNU-0000')
  await expect(page.getByRole('alert')).toContainText('introuvable')
  await page.goto('/')
  await page.getByRole('searchbox').fill('zzzzzz')
  await expect(page.getByText('Aucun dossier ne correspond')).toBeVisible()
})

test('la dictée s’ouvre d’un clic depuis l’en-tête de chaque page', async ({ page }) => {
  for (const chemin of ['/dirigeant', '/preuve', '/d/' + BON]) {
    await page.goto(chemin)
    await page.getByRole('banner').getByRole('link', { name: 'Dicter un compte rendu' }).click()
    await expect(page.getByRole('heading', { name: 'Quelle intervention ?' })).toBeVisible()
  }
})

test('aucune page ne déborde en largeur, et toutes portent la mention des données', async ({ page }) => {
  for (const largeur of [390, 768, 1440]) {
    await page.setViewportSize({ width: largeur, height: 844 })
    for (const chemin of ['/', '/t', '/t?dossier=' + BON, '/d/' + BON, '/dirigeant', '/a-facturer', '/garanties', '/preuve', '/rentabilite', '/vision']) {
      await page.goto(chemin)
      await expect(page.getByText('Données 100 % synthétiques')).toBeVisible()
      expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), chemin + ' à ' + largeur).toBeLessThanOrEqual(0)
    }
  }
})
