const LIBELLES: Record<string, string> = {
  idf: 'Île-de-France',
  comptabilite: 'Comptabilité',
  devis: 'Service devis',
  planifie: 'Planifié',
  en_attente_piece: 'En attente de pièce',
  facture_a_valider: 'Facture à valider',
  facture_validee: 'Facture validée',
  facture: 'Facturé',
  paye: 'Payé (mode test)',
  quantite: 'Quantité',
  prix_unitaire: 'Prix unitaire HT',
  oublie: 'Écart potentiel',
  a_tort: 'Trop-facturation possible',
  a_revoir: 'À revoir',
  faux_positif_ecarte: 'Faux positif écarté',
  preventive: 'Visite préventive',
  rien_a_facturer: 'Rien à facturer',
  retard_normal: 'Délai de facturation normal',
}

const EVENEMENTS: Record<string, string> = {
  demande: 'Demande du client',
  facture: "Facture d'origine",
  saisie: 'Saisie au bureau',
  compte_rendu: 'Compte rendu',
  devis: 'Demande de devis',
  prise_en_charge: 'Prise en charge',
  paiement: 'Paiement',
}

export const libelleEvenement = (type: string) => EVENEMENTS[type] ?? libelle(type)

export function libelle(code: string): string {
  return LIBELLES[code] ?? code.charAt(0).toUpperCase() + code.slice(1).replaceAll('_', ' ')
}

const euros = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' })
const nombre = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 })
const pourcent = new Intl.NumberFormat('fr-FR', { style: 'percent', maximumFractionDigits: 1 })

const eurosRonds = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 })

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
    jour: date.toLocaleDateString('fr-FR', { ...JOUR, timeZone }),
    heure: date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit', timeZone }),
  }
}

export const enJour = (iso: string) => lireDate(iso).jour

/** Les exports n'ont souvent que le jour : minuit n'est donc pas affiché comme une heure. */
export function enDate(iso: string): string {
  const { jour, heure } = lireDate(iso)
  return heure === '00:00' ? jour : `${jour} à ${heure}`
}

export function enPeriode(debut: string, fin: string | null): string {
  return fin ? `du ${enJour(debut)} au ${enJour(fin)}` : `depuis le ${enJour(debut)}`
}

export function enMois(mois: string): string {
  return new Date(mois + '-01T00:00:00Z').toLocaleDateString('fr-FR', { month: 'long', year: 'numeric', timeZone: 'UTC' })
}

export function enMoisCourt(mois: string): string {
  return new Date(mois + '-01T00:00:00Z').toLocaleDateString('fr-FR', { month: 'short', year: '2-digit', timeZone: 'UTC' })
}
