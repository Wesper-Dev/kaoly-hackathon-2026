import { useParams } from 'react-router-dom'
import { api, type Suivi } from '../api.ts'
import { useLecture } from '../donnees.ts'
import { t } from '../langue.ts'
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
        <Alerte>{erreur.statut === 404 ? t("Ce lien de suivi n'est pas valable. Demandez-en un nouveau à votre interlocuteur.", 'This tracking link is not valid. Please ask your contact for a new one.') : erreur.message}</Alerte>
      )}
      {!suivi && !erreur && <Chargement quoi={t('de votre suivi', 'your job status')} />}
    </div>
  )
}

function Avancement({ suivi }: { suivi: Suivi }) {
  return (
    <>
      <p className="note">{t(`Votre dossier ${suivi.dossier}`, `Your job ${suivi.dossier}`)}</p>
      <h1 className="titre-page mt-2">{suivi.etat}</h1>
      <p className="mt-2">{[suivi.client, suivi.machine].filter(Boolean).join(', ')}</p>
      <dl className="liste my-6 text-lg">
        {suivi.derniere_etape && <Etape nom={t('Dernière étape', 'Latest update')} texte={suivi.derniere_etape.libelle} date={suivi.derniere_etape.date} />}
        <Etape nom={t('Et maintenant', "What's next")} texte={suivi.prochaine_etape ?? t("Rien d'autre n'est prévu sur ce dossier.", 'Nothing else is scheduled for this job.')} />
        {suivi.devis && <Etape nom={t('Votre demande de devis', 'Your quote request')} texte={suivi.devis} />}
        <Etape nom={t('Votre interlocuteur', 'Your contact')} texte={suivi.responsable} />
      </dl>
      <p className="text-sm text-gris">{t(`Mis à jour le ${enDate(suivi.maj)}. Cette page s'actualise toute seule.`, `Updated on ${enDate(suivi.maj)}. This page refreshes automatically.`)}</p>
    </>
  )
}

function Etape({ nom, texte, date }: { nom: string; texte: string; date?: string }) {
  return (
    <div className="px-4 py-3 md:px-6">
      <dt className="note mb-1">{nom}</dt>
      <dd className="font-semibold">{texte}</dd>
      {date && <dd className="note">{t(`le ${enDate(date)}`, `on ${enDate(date)}`)}</dd>}
    </div>
  )
}
