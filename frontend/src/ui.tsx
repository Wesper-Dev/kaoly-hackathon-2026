import type { ReactNode } from 'react'
import type { ErreurApi } from './api.ts'

export function Chargement({ quoi }: { quoi: string }) {
  return <p role="status" className="py-8 text-gris">Chargement {quoi}…</p>
}

export function Alerte({ children }: { children: ReactNode }) {
  return <p role="alert" className="rounded-lg bg-refus-clair px-4 py-3 text-refus">{children}</p>
}

export function Attention({ children }: { children: ReactNode }) {
  return <div className="rounded-lg bg-alerte-clair px-4 py-3 text-alerte">{children}</div>
}

/** Une lecture a déjà réussi, mais la dernière a échoué : on garde l'écran et on le dit. */
export function ConnexionPerdue({ erreur }: { erreur: ErreurApi | null }) {
  return erreur && <Attention>Connexion perdue : l'écran peut être en retard. Nouvel essai automatique.</Attention>
}

export function ModeSecours({ motif }: { motif: string | null }) {
  return (
    <Attention>
      <strong>Mode secours, sans IA.</strong> Le texte a été lu par des règles simples : relis chaque ligne.
      {motif && <span className="block text-sm">{motif}</span>}
    </Attention>
  )
}

export function Titre({ children, aide }: { children: ReactNode; aide?: ReactNode }) {
  return (
    <header className="mb-6">
      <h1 className="text-3xl font-bold sm:text-4xl">{children}</h1>
      {aide && <p className="mt-2 max-w-2xl text-gris">{aide}</p>}
    </header>
  )
}
