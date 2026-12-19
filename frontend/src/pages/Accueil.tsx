import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type DevisEnAttente, type ResumeDossier } from '../api.ts'
import { useLecture } from '../donnees.ts'
import { enDate, libelle } from '../libelles.ts'
import { Recherche } from '../Recherche.tsx'
import { Alerte, Chargement, Titre } from '../ui.tsx'

/** Un bon réel, déjà facturé à l'époque : il montre ce que Relais aurait préparé. */
const CAS_REEL = 'LY25-0646'
/** Le dépannage proposé d'abord, tant que personne ne l'a raconté. */
const DEPANNAGE_PREFERE = 'PLAN-2026-0182'
const PERIODE_MS = 5000

export function Accueil() {
  return (
    <>
      <Titre aide="Relais nomme un responsable, prépare la facture et garde la trace de chaque décision.">
        Chaque dossier a quelqu'un qui le tient.
      </Titre>
      <section aria-labelledby="demo" className="mb-12">
        <h2 id="demo" className="text-xl font-bold">Voir la démonstration</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <DepannageADicter />
          <div className="feuille">
            <Link to={'/d/' + CAS_REEL} className="lien text-lg">Voir un cas réel</Link>
            <p className="mt-2 text-gris">Le bon {CAS_REEL}, à Lyon : son historique et la facture préparée, règle par règle, face à celle d'origine.</p>
          </div>
        </div>
      </section>
      <DevisSansPreneur />
      <h2 className="mb-4 text-xl font-bold">Chercher un dossier</h2>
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
    <div className="feuille">
      <Link to={propose ? '/t?dossier=' + encodeURIComponent(propose.id) : '/t'} className="lien text-lg">Dicter un compte rendu</Link>
      <p className="mt-2 text-gris">Parler ou taper, relire, confirmer. La facture se prépare seule.</p>
      {propose && (
        <>
          <p className="mt-2">{[propose.client.nom, propose.machine?.type, propose.id].filter(Boolean).join(' · ')}</p>
          {libres!.length > 1 && <button type="button" className="lien min-h-11" onClick={proposerUnAutre}>Un autre dépannage</button>}
        </>
      )}
      {libres?.length === 0 && <p className="mt-2">Aucun dépannage n'attend de compte rendu : choisis un dossier dans la liste.</p>}
      {!libres && !erreur && <Chargement quoi="des dépannages" />}
      {erreur && <div className="mt-3"><Alerte>{erreur.message}</Alerte></div>}
    </div>
  )
}

function DevisSansPreneur() {
  const { donnees: demandes, erreur } = useLecture<DevisEnAttente[]>('/devis/en-attente', PERIODE_MS)
  return (
    <section aria-labelledby="devis" className="mb-12">
      <h2 id="devis" className="text-xl font-bold">Devis sans preneur</h2>
      <p className="mt-1 text-gris">La plus ancienne demande d'abord.</p>
      <div className="mt-4">
        {erreur && <Alerte>{erreur.message}</Alerte>}
        {!demandes && !erreur && <Chargement quoi="des demandes de devis" />}
        {demandes?.length === 0 && <p className="text-gris">Aucune demande n'attend : chaque devis a son preneur.</p>}
        {demandes && demandes.length > 0 && (
          <ul aria-labelledby="devis" className="divide-y divide-filet overflow-hidden rounded-xl border border-filet bg-white">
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
      <Link to={'/d/' + encodeURIComponent(dossier)} className="grid gap-x-6 gap-y-1 px-5 py-4 hover:bg-relais-clair sm:grid-cols-[1fr_auto]">
        <span className="min-w-0">
          <span className="block font-semibold break-words">{objet}</span>
          <span className="block text-sm text-gris">{[client.nom, dossier, libelle(agence)].join(' · ')}</span>
        </span>
        <span className="text-sm text-gris">depuis le {enDate(transmise_le)}</span>
      </Link>
    </li>
  )
}
