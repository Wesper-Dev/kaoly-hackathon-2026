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

export const tousVerifies = (points: string[], verifies: string[]) => points.every((point) => verifies.includes(point))

export function PointsAVerifier({ points, verifies, changer }: { points: string[]; verifies: string[]; changer: (v: string[]) => void }) {
  return (
    <fieldset className="rounded-lg bg-alerte-clair p-4 text-alerte">
      <legend className="float-left mb-1 font-semibold">À vérifier (coche ce qui est réglé)</legend>
      {points.map((point) => (
        <label key={point} className="clear-both flex min-h-11 items-center gap-3">
          <input
            type="checkbox" className="size-6 shrink-0 accent-alerte" checked={verifies.includes(point)}
            onChange={(e) => changer(e.target.checked ? [...verifies, point] : verifies.filter((v) => v !== point))}
          />
          {point}
        </label>
      ))}
    </fieldset>
  )
}
