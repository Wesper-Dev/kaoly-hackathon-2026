import { Link } from 'react-router-dom'
import { api, type DevisEnAttente } from '../api.ts'
import { useEnvoi, useLecture } from '../donnees.ts'
import { enDate, libelle } from '../libelles.ts'
import { Recherche } from '../Recherche.tsx'
import { Alerte, Chargement, Titre } from '../ui.tsx'

/** Le bon réel retenu pour la démonstration (SPEC.md, § 2, étape 8). */
const BON_DEMO = 'LY25-0646'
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
          <Moment vers={'/t?dossier=' + BON_DEMO} titre="Dicter un compte rendu">
            Au téléphone, dans la camionnette : parler, relire, confirmer. La facture se prépare seule.
          </Moment>
          <Moment vers={'/d/' + BON_DEMO} titre="Retrouver la pièce absente de la facture">
            Le bon {BON_DEMO}, à Lyon : la facture préparée, règle par règle, face à celle d'origine.
          </Moment>
        </div>
      </section>
      <DevisSansPreneur />
      <h2 className="mb-4 text-xl font-bold">Chercher un dossier</h2>
      <Recherche lien={(id) => '/d/' + encodeURIComponent(id)} />
      <RemiseAZero />
    </>
  )
}

function Moment({ vers, titre, children }: { vers: string; titre: string; children: React.ReactNode }) {
  return (
    <Link to={vers} className="feuille block hover:border-relais">
      <span className="lien text-lg">{titre}</span>
      <span className="mt-2 block text-gris">{children}</span>
    </Link>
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

function RemiseAZero() {
  const { enCours, erreur, envoyer } = useEnvoi()
  function remettre() {
    if (!window.confirm('Effacer toutes les saisies de démonstration, y compris celles des autres visiteurs ?')) return
    envoyer(async () => {
      await api.remettreAZero()
      window.location.reload()
    })
  }
  return (
    <div className="mt-6 space-y-3">
      <button type="button" className="lien min-h-11" disabled={enCours} onClick={remettre}>Remettre la démonstration à zéro</button>
      {erreur && <Alerte>{erreur}</Alerte>}
    </div>
  )
}
