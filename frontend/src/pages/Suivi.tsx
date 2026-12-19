import { useParams } from 'react-router-dom'
import { api, type Suivi } from '../api.ts'
import { useLecture } from '../donnees.ts'
import { enDate } from '../libelles.ts'
import { Alerte, Chargement, ConnexionPerdue } from '../ui.tsx'

const PERIODE_MS = 10_000

export function PageSuivi() {
  const { jeton = '' } = useParams()
  const { donnees: suivi, erreur } = useLecture<Suivi>(api.cheminSuivi(jeton), PERIODE_MS)
  return (
    <div className="mx-auto max-w-prose">
      <p className="solde mb-6 pb-3 font-titre text-section font-bold italic">Brévane Froid &amp; Cuisine</p>
      {suivi && <><ConnexionPerdue erreur={erreur} /><Avancement suivi={suivi} /></>}
      {!suivi && erreur && (
        <Alerte>{erreur.statut === 404 ? "Ce lien de suivi n'est pas valable. Demandez-en un nouveau à votre interlocuteur." : erreur.message}</Alerte>
      )}
      {!suivi && !erreur && <Chargement quoi="de votre suivi" />}
    </div>
  )
}

function Avancement({ suivi }: { suivi: Suivi }) {
  return (
    <>
      <p className="note">Votre dossier {suivi.dossier}</p>
      <h1 className="titre-page mt-2">{suivi.etat}</h1>
      <p className="mt-2">{[suivi.client, suivi.machine].filter(Boolean).join(', ')}</p>
      <dl className="liste my-6 text-lg">
        {suivi.derniere_etape && <Etape nom="Dernière étape" texte={suivi.derniere_etape.libelle} date={suivi.derniere_etape.date} />}
        <Etape nom="Et maintenant" texte={suivi.prochaine_etape ?? "Rien d'autre n'est prévu sur ce dossier."} />
        {suivi.devis && <Etape nom="Votre demande de devis" texte={suivi.devis} />}
        <Etape nom="Votre interlocuteur" texte={suivi.responsable} />
      </dl>
      <p className="text-sm text-gris">Mis à jour le {enDate(suivi.maj)}. Cette page s'actualise toute seule.</p>
    </>
  )
}

function Etape({ nom, texte, date }: { nom: string; texte: string; date?: string }) {
  return (
    <div className="px-4 py-3 md:px-6">
      <dt className="note mb-1">{nom}</dt>
      <dd className="font-semibold">{texte}</dd>
      {date && <dd className="note">le {enDate(date)}</dd>}
    </div>
  )
}
