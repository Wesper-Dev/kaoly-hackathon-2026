import { createContext, use, useState, type ReactNode } from 'react'
import { useLocation } from 'react-router-dom'
import { t } from './langue.ts'

/** Personnes fictives tirées de data/rh/salaries.csv : l'API refuse un auteur absent de cet export. */
const PROFILS = {
  technicien: { role: t('Technicien', 'Technician'), nom: 'Romain Maillard' },
  comptabilite: { role: t('Comptabilité', 'Accounting'), nom: 'Maxime Rodriguez' },
  devis: { role: t('Service devis', 'Quotes team'), nom: 'Loïc Riviere' },
  service_client: { role: t('Service client', 'Customer care'), nom: 'Hélène Mercier' },
}
type Profil = keyof typeof PROFILS

const CLE = 'relais.profil'
const Contexte = createContext<{ profil: Profil; choisir: (profil: Profil) => void } | null>(null)

const estProfil = (valeur: string | null): valeur is Profil => valeur !== null && Object.hasOwn(PROFILS, valeur)

/** sessionStorage : deux onglets peuvent jouer deux rôles différents pendant la démo. */
function profilEnregistre(): Profil | null {
  const valeur = sessionStorage.getItem(CLE)
  return estProfil(valeur) ? valeur : null
}

export function FournisseurIdentite({ children }: { children: ReactNode }) {
  const [choisi, setChoisi] = useState(profilEnregistre)
  const parDefaut: Profil = useLocation().pathname === '/t' ? 'technicien' : 'service_client'

  function choisir(profil: Profil) {
    sessionStorage.setItem(CLE, profil)
    setChoisi(profil)
  }
  return <Contexte value={{ profil: choisi ?? parDefaut, choisir }}>{children}</Contexte>
}

function useIdentite() {
  const contexte = use(Contexte)
  if (!contexte) throw new Error('useIdentite doit être appelé sous FournisseurIdentite')
  return contexte
}

/** Le nom envoyé à l'API avec chaque écriture. */
export const useAuteur = (): string => PROFILS[useIdentite().profil].nom

/** L'API réserve la validation et la correction des factures à la comptabilité. */
export function useComptabilite() {
  const { profil, choisir } = useIdentite()
  return { estComptable: profil === 'comptabilite', devenirComptable: () => choisir('comptabilite') }
}

export function ChoixIdentite() {
  const { profil, choisir } = useIdentite()
  return (
    <div className="grid min-w-0 items-center justify-items-end gap-x-3 gap-y-1 text-sm sm:grid-cols-[auto_auto] lg:flex">
      <label htmlFor="profil" className="sr-only sm:not-sr-only sm:text-gris">{t('Je suis', 'I am')}</label>
      <select
        id="profil"
        className="min-h-cible max-w-full rounded-lg border border-contour bg-feuille px-2 text-base font-semibold"
        value={profil}
        onChange={(e) => choisir(e.target.value as Profil)}
      >
        {Object.entries(PROFILS).map(([cle, { role }]) => <option key={cle} value={cle}>{role}</option>)}
      </select>
      <output htmlFor="profil" aria-label={t('Nom affiché', 'Displayed name')} className="note col-span-full lg:text-encre">{PROFILS[profil].nom}</output>
    </div>
  )
}
