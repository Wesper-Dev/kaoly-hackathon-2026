import { createContext, use, useState, type ReactNode } from 'react'
import { useLocation } from 'react-router-dom'

/** Personnes fictives tirées de data/rh/salaries.csv. Le nom reste modifiable à l'écran. */
const PROFILS = {
  technicien: { role: 'Technicien', nom: 'Romain Maillard' },
  comptabilite: { role: 'Comptabilité', nom: 'Maxime Rodriguez' },
  devis: { role: 'Service devis', nom: 'Loïc Riviere' },
  service_client: { role: 'Service client', nom: 'Hélène Mercier' },
}
type CleProfil = keyof typeof PROFILS
type Identite = { profil: CleProfil; nom: string }

const CLE = 'relais.identite'
const Contexte = createContext<{ identite: Identite; changer: (i: Identite) => void } | null>(null)

/** sessionStorage : deux onglets peuvent jouer deux rôles différents pendant la démo. */
function identiteEnregistree(): Identite | null {
  return JSON.parse(sessionStorage.getItem(CLE) ?? 'null')
}

export function FournisseurIdentite({ children }: { children: ReactNode }) {
  const [choisie, setChoisie] = useState(identiteEnregistree)
  const parDefaut: CleProfil = useLocation().pathname === '/t' ? 'technicien' : 'service_client'
  const identite = choisie ?? { profil: parDefaut, nom: PROFILS[parDefaut].nom }

  function changer(suivante: Identite) {
    sessionStorage.setItem(CLE, JSON.stringify(suivante))
    setChoisie(suivante)
  }
  return <Contexte value={{ identite, changer }}>{children}</Contexte>
}

function useIdentite() {
  const contexte = use(Contexte)
  if (!contexte) throw new Error('useIdentite doit être appelé sous FournisseurIdentite')
  return contexte
}

/** Le nom envoyé à l'API. Champ vidé : on signe du nom du service. */
export function useAuteur(): string {
  const { identite } = useIdentite()
  return identite.nom.trim() || PROFILS[identite.profil].role
}

export function ChoixIdentite() {
  const { identite, changer } = useIdentite()
  return (
    <div className="flex min-w-0 items-center gap-2 text-sm">
      <label htmlFor="profil" className="shrink-0 text-gris">Je suis</label>
      <select
        id="profil"
        className="min-h-11 shrink-0 rounded-lg border border-filet bg-white px-2 text-base font-semibold"
        value={identite.profil}
        onChange={(e) => {
          const profil = e.target.value as CleProfil
          changer({ profil, nom: PROFILS[profil].nom })
        }}
      >
        {Object.entries(PROFILS).map(([cle, { role }]) => <option key={cle} value={cle}>{role}</option>)}
      </select>
      <input
        aria-label="Nom affiché"
        className="min-h-11 w-full min-w-0 rounded-lg border border-filet bg-white px-2 text-base sm:w-44"
        value={identite.nom}
        onChange={(e) => changer({ ...identite, nom: e.target.value })}
      />
    </div>
  )
}
