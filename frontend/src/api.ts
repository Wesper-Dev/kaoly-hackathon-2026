export type Regle = { code: string; texte: string; source: string }

export type LigneFacture = {
  /** Référence du catalogue ; vide pour le déplacement et la main-d'œuvre. */
  reference: string | null
  id: number
  libelle: string
  quantite: number
  prix_unitaire: number
  montant: number
  regle: Regle
  extrait_dictee: string | null
  correction?: { champ: string; ancienne_valeur: number; raison: string; auteur: string; date: string }
}

export type Doute = { code: string; texte: string }

export type FacturePreparee = {
  total_ht: number
  tva: number
  total_ttc: number
  bloquee: boolean
  motif: string | null
  a_verifier: Doute[]
  /** Ce que la personne a sous les yeux : l'API refuse de valider une autre version. */
  empreinte: string
  validee_par: string | null
  validee_le: string | null
  lignes: LigneFacture[]
}

export type PieceCatalogue = { reference: string; libelle: string }

export type Piece = {
  reference: string | null
  libelle: string
  quantite: number
  confiance: number
  extrait: string
  choix: PieceCatalogue[]
}

export type Ticket = {
  mode: 'ia' | 'secours'
  motif_secours: string | null
  pieces: Piece[]
  pieces_a_commander: Piece[]
  duree_heures: number | null
  resolu: boolean | null
  demande_devis: { objet: string } | null
  a_confirmer: string[]
}

export type Contrat = {
  formule: string
  debut: string
  fin: string | null
  actif: boolean
  couvre: { deplacement: boolean; main_oeuvre: boolean; pieces: boolean }
  source: string
}

export type Evenement = { type: string; date: string; auteur: string | null; texte: string; source: string }

export type ResumeDossier = {
  id: string
  agence: string
  etat: string
  type: string
  date: string
  maj: string
  client: { id: string; nom: string; ville: string | null }
  machine: { id: string | null; type: string | null; marque: string | null; modele: string | null; source: string } | null
  prochaine_action: { libelle: string; role: string } | null
}

export type Dossier = ResumeDossier & {
  contrat: Contrat | null
  responsable: { nom: string; role: string } | null
  evenements: Evenement[]
  facture_historique: { numero: string; total_ht: number; date: string } | null
  facture_preparee: FacturePreparee | null
  demande_devis: { objet: string; transmise_le: string; pris_par: string | null; pris_le: string | null } | null
  ticket: Ticket | null
}

export type DevisEnAttente = { dossier: string; agence: string; client: { nom: string; ville: string | null }; objet: string; transmise_le: string }

/** Les autres dossiers à valider qu'une correction toucherait, en sommes HT. */
export type Portee = { nombre: number; total_avant: number; total_apres: number; ecart: number }

export type Correction = { ligne_id: number; champ: string; valeur: number | string; raison: string; auteur: string }

export type Sante = { date_base: string; paiement: string }

export type Suivi = {
  dossier: string
  client: string
  machine: string | null
  etat: string
  derniere_etape: { libelle: string; date: string } | null
  prochaine_etape: string | null
  responsable: string
  devis: string | null
  maj: string
}

export type Paiement = { etat: 'aucun' | 'en_attente' | 'expire' | 'paye'; url: string | null; paye_le: string | null }

export type Taux = { nombre: number; sur: number; taux: number | null }
export type Classe = 'juste' | 'oublie' | 'a_tort' | 'a_revoir'

type Perimetre = { nombre: number; montant: number }

export type Preuve = Record<Classe, number> & {
  /** Écarts exclus du contrat de service de Relais, ou compris dedans ; sans lien avec le contrat du client. */
  hors_contrat: Perimetre
  au_contrat: Perimetre
  total: number
  exclus: Record<string, number>
  euros: Record<Classe | 'oublie_bons' | 'oublie_pieces' | 'oublie_quantite_ecrite' | 'oublie_quantite_supposee', number>
  couverture: Taux
  justesse: { ensemble: Taux; hors_contrat: Taux; sous_contrat: Taux }
  faux_positifs_ecartes: { nombre: number; euros: number }
  exemples: BonRejoue[]
}

export type Agence = 'idf' | 'lyon'
type Mesure = { valeur: number | null; numerateur: number; denominateur: number; partiel: boolean; quantite_supposee?: number }
export type Indicateur = Mesure & {
  cle: string
  libelle: string
  unite: 'taux' | 'jours' | 'heures' | 'euros'
  definition: string
  precision: string | null
  cible: { texte: string }
  serie: (Mesure & { mois: string })[]
}
/** Écarts potentiels des mois clos, au périmètre de notre offre et sans quantité supposée. */
export type Recurrence = { nombre: number; montant: number; serie: { mois: string; nombre: number; montant: number }[] }
export type Indicateurs = {
  debut: string
  fin: string
  indicateurs: Indicateur[]
  recurrence: { definition: string; agences: Record<Agence, Recurrence> }
}

export type BonRejoue = {
  id: string
  client: string
  date: string
  classement: string
  motif: string
  montant_du: number
  montant_facture: number | null
  facture: string | null
  compte_rendu: string | null
}

export class ErreurApi extends Error {
  statut: number
  constructor(statut: number, message: string) {
    super(message)
    this.statut = statut
  }
}

async function appeler<T>(chemin: string, corps?: unknown): Promise<T> {
  const options = corps === undefined
    ? undefined
    : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(corps) }
  const reponse = await fetch('/api' + chemin, options).catch(() => {
    throw new ErreurApi(0, 'Relais ne répond pas. Vérifie la connexion.')
  })
  if (!reponse.ok) throw new ErreurApi(reponse.status, await messageErreur(reponse))
  return reponse.json()
}

async function messageErreur(reponse: Response): Promise<string> {
  const corps = await reponse.json().catch(() => null)
  if (typeof corps?.detail === 'string') return corps.detail
  return reponse.status === 404 ? 'Introuvable.' : `Relais a rencontré une erreur (${reponse.status}).`
}

const cheminDossier = (id: string) => '/dossiers/' + encodeURIComponent(id)

export const api = {
  lire: <T>(chemin: string) => appeler<T>(chemin),
  cheminDossier,
  cheminRecherche: (q: string, agence: string) => '/dossiers?' + new URLSearchParams({ q, agence }),
  cheminPlanifies: (q: string) => '/dossiers?' + new URLSearchParams({ q, etat: 'planifie' }),
  cheminCatalogue: (q: string) => '/catalogue?' + new URLSearchParams({ q }),
  comprendre: (texte: string, intervention_id: string) => appeler<Ticket>('/dictee', { texte, intervention_id }),
  confirmer: (id: string, ticket: Ticket, auteur: string) => appeler<Dossier>(cheminDossier(id) + '/ticket', { ticket, auteur }),
  valider: (id: string, signature: { auteur: string; points_regles: string[]; empreinte: string }) => appeler<Dossier>(cheminDossier(id) + '/facture/valider', signature),
  mesurerCorrection: async (id: string, correction: Correction) => (await appeler<{ portee: Portee }>(cheminDossier(id) + '/facture/corriger/apercu', correction)).portee,
  corriger: (id: string, correction: Correction) =>
    appeler<{ dossier: Dossier }>(cheminDossier(id) + '/facture/corriger', correction).then((r) => r.dossier),
  prendreDevis: (id: string, auteur: string) => appeler<Dossier>(cheminDossier(id) + '/devis/prendre', { auteur }),
  cheminSuivi: (jeton: string) => '/suivi/' + encodeURIComponent(jeton),
  creerLienSuivi: (id: string) => appeler<{ adresse: string }>(cheminDossier(id) + '/suivi/lien', {}),
  adresseExport: (id: string) => '/api' + cheminDossier(id) + '/facture/export.xml',
  cheminPaiement: (id: string) => cheminDossier(id) + '/paiement',
  creerLienPaiement: (id: string) => appeler<Paiement>(cheminDossier(id) + '/paiement/lien', {}),
  cheminIndicateurs: (agence: Agence) => '/indicateurs?' + new URLSearchParams({ agence }),
  cheminPreuve: (agence: string, mois: string) => '/preuve?' + new URLSearchParams({ agence, mois }),
  adresseExportPreuve: (agence: string, mois: string) => '/api/preuve/export.csv?' + new URLSearchParams({ agence, mois }),
}
