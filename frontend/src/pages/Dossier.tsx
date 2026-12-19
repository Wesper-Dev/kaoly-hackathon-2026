import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Contrat, type Dossier, type Evenement, type Sante } from '../api.ts'
import { useEnvoi, useLecture } from '../donnees.ts'
import { Facture } from '../Facture.tsx'
import { useAuteur } from '../identite.tsx'
import { LienACopier } from '../LienACopier.tsx'
import { enDate, enJour, enPeriode, libelle, libelleEvenement } from '../libelles.ts'
import { Alerte, Chargement, ConnexionPerdue, Etat } from '../ui.tsx'
import { Trace } from '../Trace.tsx'

const PERIODE_MS = 1000

export function PageDossier() {
  const { id = '' } = useParams()
  return <DossierOuvert key={id} id={id} />
}

function DossierOuvert({ id }: { id: string }) {
  const { donnees: dossier, erreur, remplacer } = useLecture<Dossier>(api.cheminDossier(id), PERIODE_MS)
  const { donnees: sante } = useLecture<Sante>('/sante')

  if (!dossier && erreur) return <Alerte>{erreur.statut === 404 ? `Dossier ${id} introuvable.` : erreur.message} <Link className="lien" to="/">Chercher un dossier</Link></Alerte>
  if (!dossier) return <Chargement quoi="du dossier" />
  return (
    <div className="space-y-6">
      <ConnexionPerdue erreur={erreur} />
      <header>
        <h1 className="text-3xl font-bold sm:text-4xl">{dossier.client.nom}</h1>
        <p className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-gris">
          <Etat code={dossier.etat} />
          {[dossier.id, dossier.client.ville, libelle(dossier.agence)].filter(Boolean).join(' · ')}
        </p>
      </header>
      <Temoin dossier={dossier} />
      <Trace dossier={dossier} />
      <div className="grid items-start gap-6 lg:grid-rows-[auto_1fr] lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
        <Facture dossier={dossier} surChangement={remplacer} paiementActif={sante?.paiement.startsWith('actif') ?? false} />
        <aside className="space-y-6 lg:row-span-2">
          <DemandeDevis dossier={dossier} surChangement={remplacer} />
          <SuiviClient id={dossier.id} />
          <Connu dossier={dossier} dateExport={sante?.date_base ?? null} />
        </aside>
        <LigneDeTemps evenements={dossier.evenements} />
      </div>
    </div>
  )
}

function Temoin({ dossier: { responsable, prochaine_action, demande_devis, maj } }: { dossier: Dossier }) {
  return (
    <dl className="grid gap-x-8 gap-y-4 rounded-xl bg-relais p-5 text-white sm:grid-cols-2 sm:p-6 lg:flex lg:justify-between">
      <div>
        <dt className="text-sm text-white/80">Responsable du dossier</dt>
        <dd className="text-2xl font-bold">{responsable?.nom ?? 'Personne pour le moment'}</dd>
        {responsable && <dd className="text-white/80">{libelle(responsable.role)}</dd>}
      </div>
      <div>
        <dt className="text-sm text-white/80">Prochaine action</dt>
        <dd className="text-2xl font-bold">{prochaine_action?.libelle ?? 'Aucune, le dossier est à jour'}</dd>
        {prochaine_action && <dd className="text-white/80">{libelle(prochaine_action.role)}</dd>}
      </div>
      {demande_devis && (
        <div>
          <dt className="text-sm text-white/80">Preneur du devis</dt>
          <dd className="text-2xl font-bold">{demande_devis.pris_par ?? 'Personne pour le moment'}</dd>
          {demande_devis.pris_le && <dd className="text-white/80">depuis le {enDate(demande_devis.pris_le)}</dd>}
        </div>
      )}
      <div>
        <dt className="text-sm text-white/80">Mis à jour</dt>
        <dd className="tabular-nums">{enDate(maj)}</dd>
      </div>
    </dl>
  )
}

type PropsAction = { dossier: Dossier; surChangement: (dossier: Dossier) => void }

function DemandeDevis({ dossier, surChangement }: PropsAction) {
  const auteur = useAuteur()
  const { enCours, erreur, envoyer } = useEnvoi()
  const demande = dossier.demande_devis
  return (
    <section className="feuille" aria-labelledby="devis">
      <h2 id="devis" className="titre-section">Demande de devis</h2>
      {demande
        ? <><p className="mt-2 text-lg">{demande.objet}</p><p className="text-gris">Transmise au service devis le {enDate(demande.transmise_le)}</p></>
        : <p className="mt-2 text-gris">Aucune demande sur ce dossier.</p>}
      <div aria-live="polite">
        {demande?.pris_par && (
          <p className="mt-3 rounded-lg bg-relais-clair px-4 py-3 font-semibold text-relais">
            Pris par {demande.pris_par}{demande.pris_le && `, le ${enDate(demande.pris_le)}`}
          </p>
        )}
      </div>
      {demande && !demande.pris_par && (
        <button type="button" className="bouton-plein mt-4 w-full" disabled={enCours} onClick={() => envoyer(async () => surChangement(await api.prendreDevis(dossier.id, auteur)))}>
          Je prends
        </button>
      )}
      {erreur && <div className="mt-3"><Alerte>{erreur}</Alerte></div>}
    </section>
  )
}

function SuiviClient({ id }: { id: string }) {
  const [adresse, setAdresse] = useState<string | null>(null)
  const { enCours, erreur, envoyer } = useEnvoi()
  return (
    <section className="feuille" aria-labelledby="suivi">
      <h2 id="suivi" className="titre-section">Suivi client</h2>
      <p className="mt-2 text-gris">Une page sans montant, que le client ouvre sur son téléphone.</p>
      {adresse
        ? <LienACopier nom="Adresse de suivi" adresse={window.location.origin + adresse} />
        : <button type="button" className="bouton-clair mt-4 w-full" disabled={enCours} onClick={() => envoyer(async () => setAdresse((await api.creerLienSuivi(id)).adresse))}>Lien de suivi pour le client</button>}
      {erreur && <div className="mt-3"><Alerte>{erreur}</Alerte></div>}
    </section>
  )
}

function Connu({ dossier: { machine, contrat }, dateExport }: { dossier: Dossier; dateExport: string | null }) {
  const provenance = (source: string) => dateExport ? `${source}, export du ${enJour(dateExport)}` : source
  return (
    <section className="feuille" aria-labelledby="connu">
      <h2 id="connu" className="titre-section">Machine et contrat</h2>
      <div className="mt-3 divide-y divide-filet">
        <div className="pb-4">
          <h3 className="text-sm text-gris">Machine</h3>
          <p className="font-semibold">{[machine?.type, machine?.marque, machine?.modele].filter(Boolean).join(', ') || 'Non identifiée'}</p>
          {machine?.id && <p className="text-sm">{machine.id}</p>}
          {machine && <p className="mt-1 text-sm break-words text-gris">{provenance(machine.source)}</p>}
        </div>
        <div className="pt-4">
          <h3 className="text-sm text-gris">Contrat</h3>
          {contrat ? <ResumeContrat contrat={contrat} provenance={provenance(contrat.source)} /> : <p className="font-semibold">Aucun contrat à la date de l'intervention</p>}
        </div>
      </div>
    </section>
  )
}

function ResumeContrat({ contrat, provenance }: { contrat: Contrat; provenance: string }) {
  const postes = [
    { nom: 'Déplacement', couvert: contrat.couvre.deplacement },
    { nom: "Main-d'œuvre", couvert: contrat.couvre.main_oeuvre },
    { nom: 'Pièces', couvert: contrat.couvre.pieces },
  ]
  return (
    <>
      <p className="font-semibold">{contrat.formule}</p>
      <p>{enPeriode(contrat.debut, contrat.fin)}</p>
      {!contrat.actif && <p className="text-alerte">Pas en vigueur le jour de l'intervention</p>}
      <ul className="mt-1">
        {postes.map(({ nom, couvert }) => <li key={nom}>{nom} : {couvert ? 'compris' : 'à facturer'}</li>)}
      </ul>
      <p className="mt-1 text-sm break-words text-gris">{provenance}</p>
    </>
  )
}

function LigneDeTemps({ evenements }: { evenements: Evenement[] }) {
  const recentsDAbord = [...evenements].sort((a, b) => b.date.localeCompare(a.date))
  return (
    <section className="feuille" aria-labelledby="temps">
      <h2 id="temps" className="titre-section">Ligne de temps</h2>
      {evenements.length === 0 && <p className="mt-2 text-gris">Rien n'est encore arrivé sur ce dossier.</p>}
      <ol className="mt-5">
        {recentsDAbord.map((e) => (
          <li key={e.date + e.type + e.texte} className="relative ml-1.5 border-l-2 border-filet pb-6 pl-6 last:border-transparent last:pb-0">
            <span aria-hidden="true" className="absolute top-1.5 -left-[7px] size-3 rounded-full border-2 border-white bg-relais" />
            <time className="text-sm tabular-nums text-gris" dateTime={e.date}>{enDate(e.date)}</time>
            <div className="min-w-0">
              <p className="font-semibold">{[libelleEvenement(e.type), e.auteur].filter(Boolean).join(' · ')}</p>
              <p>{e.texte}</p>
              <p className="text-sm break-words text-gris">{e.source}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}
