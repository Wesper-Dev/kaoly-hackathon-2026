import type { ReactNode } from 'react'
import type { ErreurApi } from './api.ts'
import { t } from './langue.ts'
import { libelle } from './libelles.ts'

export function Chargement({ quoi }: { quoi: string }) {
  return <p role="status" className="note border-y border-filet py-4">{t(`Chargement ${quoi}…`, `Loading ${quoi}…`)}</p>
}

export function Alerte({ children }: { children: ReactNode }) {
  return <p role="alert" className="border-l-[6px] border-double border-encre bg-refus-clair px-4 py-3 font-semibold text-refus">{children}</p>
}

export function Attention({ children }: { children: ReactNode }) {
  return <div className="avertissement">{children}</div>
}

/** Une lecture a déjà réussi, mais la dernière a échoué : on garde l'écran et on le dit. */
export function ConnexionPerdue({ erreur }: { erreur: ErreurApi | null }) {
  return erreur && <Attention>{t("Connexion perdue : l'écran peut être en retard. Nouvel essai automatique.", 'Connection lost: this screen may be out of date. Retrying automatically.')}</Attention>
}

export function ModeSecours({ motif }: { motif: string | null }) {
  return (
    <Attention>
      <strong>{t('Mode secours, sans IA.', 'Backup mode, without AI.')}</strong> {t('Le texte a été lu par des règles simples : relis chaque ligne.', 'The text was read using simple rules: check every line.')}
      {motif && <span className="block text-sm">{motif}</span>}
    </Attention>
  )
}

export function Titre({ children, aide }: { children: ReactNode; aide?: ReactNode }) {
  return (
    <header className="mb-6">
      <h1 className="titre-page max-w-[36ch]">{children}</h1>
      {aide && <p className="mt-2 max-w-prose text-gris md:text-lg">{aide}</p>}
    </header>
  )
}

export function EtatVide({ children }: { children: ReactNode }) {
  return <p className="note border-y border-filet py-4">{children}</p>
}

/** L'offre de Relais à laquelle appartient l'écran, à ne pas confondre avec le contrat d'entretien du client. */
export function Formule({ nom, children }: { nom: 'Essential' | 'Premium'; children: ReactNode }) {
  return (
    <p className="note mb-4 flex flex-wrap items-center gap-x-3 gap-y-1">
      <span className="pastille bg-relais-clair text-relais">{t(`Formule ${nom}`, `${nom} plan`)}</span>
      {children}
    </p>
  )
}

const TONS_ETAT: Record<string, string> = {
  en_attente_piece: 'bg-alerte-clair text-alerte',
  facture_a_valider: 'bg-relais text-white',
  planifie: 'bg-papier text-gris',
}

export function Etat({ code }: { code: string }) {
  return <span className={'pastille ' + (TONS_ETAT[code] ?? 'bg-relais-clair text-relais')}>{libelle(code)}</span>
}

export const tousVerifies = (points: string[], verifies: string[]) => points.every((point) => verifies.includes(point))

export function PointsAVerifier({ points, verifies, changer }: { points: string[]; verifies: string[]; changer: (v: string[]) => void }) {
  return (
    <fieldset className="avertissement min-w-0">
      <legend className="float-left mb-1 font-semibold">{t('À vérifier (coche ce qui est réglé)', 'To check (tick what’s been dealt with)')}</legend>
      {points.map((point) => (
        <label key={point} className="clear-both flex min-h-11 items-center gap-3">
          <input
            type="checkbox" className="size-6 shrink-0 accent-relais" checked={verifies.includes(point)}
            onChange={(e) => changer(e.target.checked ? [...verifies, point] : verifies.filter((v) => v !== point))}
          />
          {point}
        </label>
      ))}
    </fieldset>
  )
}
