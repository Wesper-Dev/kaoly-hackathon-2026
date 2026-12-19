/** Deux langues, sans dictionnaire central : chaque écran écrit t('texte français', 'English text').
 *  Le français reste la langue par défaut ; l'anglais se choisit par ?lang=en ou par le bouton de l'en-tête. */
export type Langue = 'fr' | 'en'

const CLE = 'relais-langue'

function lire(): Langue {
  try {
    const demande = new URLSearchParams(window.location.search).get('lang')
    if (demande === 'en' || demande === 'fr') {
      window.localStorage.setItem(CLE, demande)
      return demande
    }
    return window.localStorage.getItem(CLE) === 'en' ? 'en' : 'fr'
  } catch {
    return 'fr'
  }
}

export const langue: Langue = lire()

/** Rend le texte dans la langue choisie. Le premier argument est le texte français, inchangé. */
export function t(fr: string, en: string): string {
  return langue === 'en' ? en : fr
}

/** Change de langue puis recharge la page : tous les écrans se relisent dans la nouvelle langue. */
export function choisirLangue(nouvelle: Langue): void {
  try {
    window.localStorage.setItem(CLE, nouvelle)
  } catch {
    /* stockage indisponible : la langue ne sera pas retenue */
  }
  const adresse = new URL(window.location.href)
  adresse.searchParams.delete('lang')
  window.location.replace(adresse.toString())
}
