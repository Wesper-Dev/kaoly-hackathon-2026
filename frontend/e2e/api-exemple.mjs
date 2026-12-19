// Serveur d'exemple réservé aux tests : formes du § 6 de SPEC.md, état en mémoire.
// Jamais importé par src/ ni embarqué dans dist/.
import { createServer } from 'node:http'

const maintenant = () => new Date().toISOString()

const depart = () => ({
  'LY25-0646': {
    id: 'LY25-0646', agence: 'lyon', etat: 'a_dicter', maj: '2025-03-18T00:00:00',
    client: { id: '411LY1880', nom: 'Grand Hôtel Ambre Nord 3', ville: 'Lyon 1er' },
    machine: { id: 'EQ-275465', type: 'Vitrine réfrigérée', marque: 'Kalda', source: 'parc_equipements.csv' },
    contrat: null,
    responsable: { id: 'E104', nom: 'Romain Maillard', role: 'technicien' },
    evenements: [{ type: 'intervention', date: '2025-03-04', auteur: 'Romain Maillard', texte: 'compresseur hermétique remplacé réf COMP-KAL-100', source: 'interventions_lyon.csv' }],
    prochaine_action: { libelle: 'Dicter le compte rendu', role: 'technicien' },
    facture_historique: { numero: 'LY-F2025-00651', total_ht: 86 },
    facture_preparee: null,
    demande_devis: null,
  },
})
let dossiers = depart()

const facture = () => ({
  total_ht: 1244.52, tva: 248.9, total_ttc: 1493.42, bloquee: false, motif: null,
  lignes: [
    { id: 1, libelle: 'Déplacement zone 1', quantite: 1, prix_unitaire: 86, montant: 86, regle: { code: 'DEPLACEMENT_ZONE', texte: 'Un déplacement est facturé par intervention hors contrat.', source: 'grille_tarifaire_2026.md' }, extrait_dictee: null },
    { id: 2, libelle: 'Compresseur hermétique Kalda 100', quantite: 1, prix_unitaire: 1158.52, montant: 1158.52, regle: { code: 'PIECE_CATALOGUE', texte: 'Pièce posée, facturée au prix de vente du catalogue.', source: 'catalogue_pieces.csv, COMP-KAL-100' }, extrait_dictee: 'compresseur remplacé' },
  ],
})

const routes = [
  ['GET', /^\/api\/sante$/, () => ({ etat: 'ok', version: 'exemple', date_base: '2026-12-01' })],
  ['GET', /^\/api\/dossiers$/, (_, __, q) => Object.values(dossiers).filter((d) => (d.id + d.client.nom + d.machine.type).toLowerCase().includes((q.get('q') ?? '').toLowerCase()))],
  ['GET', /^\/api\/dossiers\/([^/]+)$/, ([id]) => dossiers[id]],
  ['POST', /^\/api\/dictee$/, (_, corps) => ({
    pieces: [{ reference: 'COMP-KAL-100', libelle: 'Compresseur hermétique Kalda 100', quantite: 1, confiance: 0.9, extrait: 'compresseur remplacé' }],
    duree_heures: 1, resolu: true, mode: 'secours',
    demande_devis: /devis/i.test(corps.texte) ? { objet: 'remplacer la vitrine' } : null,
    a_confirmer: ['quantité non dite pour le compresseur'],
  })],
  ['POST', /^\/api\/dossiers\/([^/]+)\/ticket$/, ([id], { ticket, auteur }) => {
    const d = dossiers[id]
    d.etat = 'facture_a_valider'
    d.facture_preparee = facture()
    d.demande_devis = ticket.demande_devis && { objet: ticket.demande_devis.objet, etat: 'transmise', pris_par: null, pris_le: null }
    d.responsable = { id: 'E152', nom: 'Maxime Rodriguez', role: 'comptabilite' }
    d.prochaine_action = { libelle: 'Valider la facture', role: 'comptabilite' }
    return noter(d, 'ticket', auteur, 'Compte rendu confirmé')
  }],
  ['POST', /^\/api\/dossiers\/([^/]+)\/facture\/valider$/, ([id], { auteur }) => {
    const d = dossiers[id]
    d.etat = 'facture_validee'
    d.prochaine_action = null
    return noter(d, 'validation', auteur, 'Facture validée')
  }],
  ['POST', /^\/api\/dossiers\/([^/]+)\/facture\/corriger$/, ([id], { ligne_id, champ, valeur, raison, auteur }) => {
    const d = dossiers[id]
    const ligne = d.facture_preparee.lignes.find((l) => l.id === ligne_id)
    ligne[champ] = valeur
    ligne.montant = ligne.quantite * ligne.prix_unitaire
    return noter(d, 'correction', auteur, 'Correction : ' + raison)
  }],
  ['POST', /^\/api\/dossiers\/([^/]+)\/devis\/prendre$/, ([id], { auteur }) => {
    const d = dossiers[id]
    Object.assign(d.demande_devis, { etat: 'prise', pris_par: auteur, pris_le: maintenant() })
    return noter(d, 'devis', auteur, 'Demande de devis prise en charge')
  }],
  ['POST', /^\/api\/demo\/reset$/, () => { dossiers = depart(); return { etat: 'ok' } }],
]

function noter(d, type, auteur, texte) {
  d.maj = maintenant()
  d.evenements.push({ type, date: d.maj, auteur, texte, source: 'Relais' })
  return d
}

createServer(async (req, res) => {
  const url = new URL(req.url, 'http://exemple')
  let brut = ''
  for await (const morceau of req) brut += morceau
  const trouve = routes.find(([m, motif]) => m === req.method && motif.test(url.pathname))
  const corps = trouve && trouve[2](url.pathname.match(trouve[1]).slice(1).map(decodeURIComponent), brut ? JSON.parse(brut) : {}, url.searchParams)
  res.writeHead(corps ? 200 : 404, { 'content-type': 'application/json' })
  res.end(JSON.stringify(corps ?? { detail: 'Introuvable' }))
}).listen(Number(process.env.PORT))
