import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type DevisEnAttente, type ResumeDossier } from '../api.ts'
import { useLecture } from '../donnees.ts'
import { t } from '../langue.ts'
import { enDate, libelle } from '../libelles.ts'
import { BandeDessinee } from '../PopArt.tsx'
import { Recherche } from '../Recherche.tsx'
import { Alerte, Chargement, EtatVide, Titre } from '../ui.tsx'

/** Un bon réel, déjà facturé à l'époque : il montre ce que Relais aurait préparé. */
const CAS_REEL = 'LY25-0646'
/** Le dépannage proposé d'abord, tant que personne ne l'a raconté. */
const DEPANNAGE_PREFERE = 'PLAN-2026-0182'
const PERIODE_MS = 5000

export function Accueil() {
  return (
    <>
      <Titre aide={t('Relais signale les pièces qui semblent manquer sur la facture et les frais que le contrat couvre déjà.', 'Relais flags parts that seem to be missing from the invoice and charges the contract already covers.')}>
        {t("Un responsable par intervention, jusqu'à la facture validée.", 'One person in charge of every job, right through to the approved invoice.')}
      </Titre>
      <BandeDessinee />
      <section aria-labelledby="demo" className="mb-8 md:mb-10">
        <h2 id="demo" className="titre-section">{t('Voir la démonstration', 'See the demo')}</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-12 md:gap-6">
          <DepannageADicter />
          <div className="feuille md:col-span-5">
            <Link to={'/d/' + CAS_REEL} className="lien w-full justify-between gap-4 pr-1 text-xl font-bold decoration-relais/40 after:size-2.5 after:shrink-0 after:rotate-45 after:border-t-2 after:border-r-2">{t('Comparer le bon et la facture de Lyon', 'Compare the Lyon job sheet and invoice')}</Link>
            <p className="mt-1 max-w-prose text-gris">{t(`À Lyon, le bon ${CAS_REEL} mentionne un compresseur remplacé. La facture en tient-elle compte ?`, `In Lyon, job sheet ${CAS_REEL} mentions a replaced compressor. Does the invoice reflect it?`)}</p>
          </div>
        </div>
      </section>
      <DevisSansPreneur />
      <h2 className="titre-section mb-4">{t('Chercher un dossier', 'Find a job')}</h2>
      <Recherche lien={(id) => '/d/' + encodeURIComponent(id)} />
    </>
  )
}

/** Le dépannage préféré n'est pas toujours dans la liste, limitée par l'API : il se cherche à part. */
function useDepannagesLibres() {
  const prefere = useLecture<ResumeDossier[]>(api.cheminPlanifies(DEPANNAGE_PREFERE), PERIODE_MS)
  const planifies = useLecture<ResumeDossier[]>(api.cheminPlanifies(''), PERIODE_MS)
  const autres = (planifies.donnees ?? []).filter((d) => d.id !== DEPANNAGE_PREFERE)
  const suivants = ['depannage', 'revisite'].flatMap((type) => autres.filter((d) => d.type === type))
  return {
    libres: prefere.donnees && planifies.donnees && [...prefere.donnees, ...suivants],
    erreur: prefere.erreur ?? planifies.erreur,
  }
}

function DepannageADicter() {
  const { libres, erreur } = useDepannagesLibres()
  const [passes, setPasses] = useState<string[]>([])
  const propose = libres?.find((d) => !passes.includes(d.id)) ?? libres?.[0]

  function proposerUnAutre() {
    const restants = libres!.filter((d) => d.id !== propose!.id && !passes.includes(d.id))
    setPasses(restants.length > 0 ? [...passes, propose!.id] : [])
  }

  return (
    <div className="feuille border-t-relais pb-2 md:col-span-7 md:pb-3">
      <Link to={propose ? '/t?dossier=' + encodeURIComponent(propose.id) : '/t'} className="lien w-full justify-between gap-4 pr-1 text-xl font-bold decoration-relais/40 after:size-2.5 after:shrink-0 after:rotate-45 after:border-t-2 after:border-r-2">{t('Dicter un compte rendu', 'Dictate a job report')}</Link>
      <p className="mt-1 max-w-prose text-gris">{t('Dicte ou tape ton compte rendu, puis confirme-le. La comptabilité valide la facture.', 'Dictate or type your job report, then confirm it. Accounting approves the invoice.')}</p>
      {propose && (
        <>
          <p className="mt-4 border-t border-filet pt-3 text-note font-semibold">{[propose.client.nom, propose.machine?.type].filter(Boolean).join(' · ')} · <span className="whitespace-nowrap text-gris">{propose.id}</span></p>
          {libres!.length > 1 && <button type="button" className="lien min-h-cible text-note" onClick={proposerUnAutre}>{t('Un autre dépannage', 'Another repair')}</button>}
        </>
      )}
      {libres?.length === 0 && <p className="mt-4 border-t border-filet pt-3 text-note font-semibold">{t("Aucun dépannage n'attend de compte rendu : choisis un dossier dans la liste.", 'No repairs are waiting for a report. Pick a job from the list.')}</p>}
      {!libres && !erreur && <Chargement quoi={t('des dépannages', 'repairs')} />}
      {erreur && <div className="mt-3"><Alerte>{erreur.message}</Alerte></div>}
    </div>
  )
}

function DevisSansPreneur() {
  const { donnees: demandes, erreur } = useLecture<DevisEnAttente[]>('/devis/en-attente', PERIODE_MS)
  return (
    <section aria-labelledby="devis" className="mb-8 md:mb-10">
      <h2 id="devis" className="titre-section">{t('Devis sans preneur', 'Unassigned quotes')}</h2>
      <p className="mt-1 text-gris">{t("La plus ancienne demande d'abord.", 'Oldest request first.')}</p>
      <div className="mt-4">
        {erreur && <Alerte>{erreur.message}</Alerte>}
        {!demandes && !erreur && <Chargement quoi={t('des demandes de devis', 'quote requests')} />}
        {demandes?.length === 0 && <EtatVide>{t("Aucune demande n'attend : chaque devis a son preneur.", 'No requests waiting. Every quote has an owner.')}</EtatVide>}
        {demandes && demandes.length > 0 && (
          <ul aria-labelledby="devis" className="liste">
            {demandes.map((demande) => <Demande key={demande.dossier} {...demande} />)}
          </ul>
        )}
      </div>
    </section>
  )
}

function Demande({ dossier, agence, client, objet, transmise_le }: DevisEnAttente) {
  return (
    <li>
      <Link to={'/d/' + encodeURIComponent(dossier)} className="ligne-dossier items-center">
        <span className="min-w-0">
          <span className="block font-bold">{objet}</span>
          <span className="note mt-1 block">{[client.nom, dossier, libelle(agence)].join(' · ')}</span>
        </span>
        <span className="note">{t(`depuis le ${enDate(transmise_le)}`, `since ${enDate(transmise_le)}`)}</span>
      </Link>
    </li>
  )
}
