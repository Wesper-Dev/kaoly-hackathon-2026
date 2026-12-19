import { langue, t } from './langue.ts'

const LIBELLES: Record<string, string> = {
  idf: 'Île-de-France',
  comptabilite: t('Comptabilité', 'Accounting'),
  devis: t('Service devis', 'Quotes team'),
  planifie: t('Planifié', 'Scheduled'),
  en_attente_piece: t('En attente de pièce', 'Waiting for part'),
  facture_a_valider: t('Facture à valider', 'Invoice to approve'),
  facture_validee: t('Facture validée', 'Invoice approved'),
  facture: t('Facturé', 'Invoiced'),
  paye: t('Payé (mode test)', 'Paid (test mode)'),
  quantite: t('Quantité', 'Quantity'),
  prix_unitaire: t('Prix unitaire HT', 'Unit price excl. VAT'),
  oublie: t('Écart potentiel', 'Potential gap'),
  a_tort: t('Trop-facturation possible', 'Possible overbilling'),
  a_revoir: t('À revoir', 'To review'),
  faux_positif_ecarte: t('Faux positif écarté', 'False positive dismissed'),
  preventive: t('Visite préventive', 'Preventive visit'),
  rien_a_facturer: t('Rien à facturer', 'Nothing to invoice'),
  retard_normal: t('Délai de facturation normal', 'Normal invoicing delay'),
}

const EVENEMENTS: Record<string, string> = {
  demande: t('Demande du client', 'Customer request'),
  facture: t("Facture d'origine", 'Original invoice'),
  saisie: t('Saisie au bureau', 'Office entry'),
  compte_rendu: t('Compte rendu', 'Job report'),
  devis: t('Demande de devis', 'Quote request'),
  prise_en_charge: t('Prise en charge', 'Taken on'),
  paiement: t('Paiement', 'Payment'),
}

export const libelleEvenement = (type: string) => EVENEMENTS[type] ?? libelle(type)

/** Codes lisibles tels quels en français : seul l'anglais a besoin d'un libellé. */
const CODES_EN: Record<string, string> = {
  depannage: 'Repair',
  installation: 'Installation',
  entretien: 'Maintenance',
  technicien: 'Technician',
  dirigeant: 'Owner',
  en_cours: 'In progress',
  clos: 'Closed',
  annulee: 'Cancelled',
  client_absent: 'Customer absent',
  terminee: 'Completed',
  planifiee: 'Scheduled',
}

export function libelle(code: string): string {
  if (langue === 'en' && CODES_EN[code]) return CODES_EN[code]
  return LIBELLES[code] ?? code.charAt(0).toUpperCase() + code.slice(1).replaceAll('_', ' ')
}

const LOCALE = t('fr-FR', 'en-GB')

const euros = new Intl.NumberFormat(LOCALE, { style: 'currency', currency: 'EUR' })
const nombre = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 2 })
const pourcent = new Intl.NumberFormat(LOCALE, { style: 'percent', maximumFractionDigits: 1 })

const eurosRonds = new Intl.NumberFormat(LOCALE, { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 })

export const enEurosRonds = (montant: number) => eurosRonds.format(montant)
export const enEuros = (montant: number) => euros.format(montant)
export const enNombre = (valeur: number) => nombre.format(valeur)
export const enPourcent = (part: number) => pourcent.format(part)

const AVEC_FUSEAU = /(Z|[+-]\d{2}:?\d{2})$/
const JOUR = { day: '2-digit', month: '2-digit', year: 'numeric' } as const

/** Une date sans fuseau est déjà à l'heure de Paris : on l'affiche telle quelle. */
function lireDate(iso: string): { jour: string; heure: string } {
  const avecHeure = iso.includes('T') ? iso : iso.replace(' ', 'T')
  const fuseau = AVEC_FUSEAU.test(avecHeure) && avecHeure.includes('T')
  const date = new Date(fuseau ? avecHeure : (avecHeure.includes('T') ? avecHeure : avecHeure + 'T00:00:00') + 'Z')
  const timeZone = fuseau ? 'Europe/Paris' : 'UTC'
  return {
    jour: date.toLocaleDateString(LOCALE, { ...JOUR, timeZone }),
    heure: date.toLocaleTimeString(LOCALE, { hour: '2-digit', minute: '2-digit', timeZone }),
  }
}

export const enJour = (iso: string) => lireDate(iso).jour

/** Les exports n'ont souvent que le jour : minuit n'est donc pas affiché comme une heure. */
export function enDate(iso: string): string {
  const { jour, heure } = lireDate(iso)
  return heure === '00:00' ? jour : t(`${jour} à ${heure}`, `${jour} at ${heure}`)
}

export function enPeriode(debut: string, fin: string | null): string {
  return fin
    ? t(`du ${enJour(debut)} au ${enJour(fin)}`, `from ${enJour(debut)} to ${enJour(fin)}`)
    : t(`depuis le ${enJour(debut)}`, `since ${enJour(debut)}`)
}

export function enMois(mois: string): string {
  return new Date(mois + '-01T00:00:00Z').toLocaleDateString(LOCALE, { month: 'long', year: 'numeric', timeZone: 'UTC' })
}

export function enMoisCourt(mois: string): string {
  return new Date(mois + '-01T00:00:00Z').toLocaleDateString(LOCALE, { month: 'short', year: '2-digit', timeZone: 'UTC' })
}
