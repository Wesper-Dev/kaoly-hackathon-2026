const LIBELLES: Record<string, string> = {
  // agences
  idf: 'Paris', lyon: 'Lyon',
  // rôles
  comptabilite: 'Comptabilité', devis: 'Service devis', service_devis: 'Service devis', service_client: 'Service client',
  // états
  a_dicter: 'Compte rendu à dicter', facture_a_valider: 'Facture à valider', facture_validee: 'Facture validée',
  facture_bloquee: 'Facture bloquée', facturee: 'Facturé', terminee: 'Intervention terminée', en_attente_piece: 'En attente de pièce',
  // ligne de temps
  ticket: 'Compte rendu', validation: 'Validation', correction: 'Correction', devis_pris: 'Devis pris en charge',
  // champs corrigeables
  quantite: 'Quantité', prix_unitaire: 'Prix unitaire HT',
  // preuve
  juste: 'Juste', oublie: 'Oublié', a_tort: 'Facturé à tort', a_revoir: 'À revoir', faux_positif: 'Faux positif écarté',
  ecarte: 'Faux positif écarté', faux_positif_ecarte: 'Faux positif écarté', forfait: 'Forfait', preventive: 'Visite préventive', retard_normal: 'Délai de facturation normal',
}

export function libelle(code: string): string {
  return LIBELLES[code] ?? code.charAt(0).toUpperCase() + code.slice(1).replaceAll('_', ' ')
}

const euros = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' })
const nombre = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 })
const pourcent = new Intl.NumberFormat('fr-FR', { style: 'percent', maximumFractionDigits: 1 })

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

export function enMois(mois: string): string {
  return new Date(mois + '-01T00:00:00Z').toLocaleDateString('fr-FR', { month: 'long', year: 'numeric', timeZone: 'UTC' })
}
