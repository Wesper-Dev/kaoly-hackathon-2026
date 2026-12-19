import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type Contrat, type Dossier, type Evenement, type Sante } from '../api.ts'
import { useEnvoi, useLecture } from '../donnees.ts'
import { Facture } from '../Facture.tsx'
import { useAuteur } from '../identite.tsx'
import { LienACopier } from '../LienACopier.tsx'
import { t } from '../langue.ts'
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

  if (!dossier && erreur) return <Alerte>{erreur.statut === 404 ? t(`Dossier ${id} introuvable.`, `Job ${id} not found.`) : erreur.message} <Link className="lien" to="/">{t('Chercher un dossier', 'Find a job')}</Link></Alerte>
  if (!dossier) return <Chargement quoi={t('du dossier', 'job')} />
  return (
    <div className="space-y-4 md:space-y-6">
      <ConnexionPerdue erreur={erreur} />
      <header>
        <h1 className="titre-page">{dossier.client.nom}</h1>
        <p className="note mt-2 flex flex-wrap items-center gap-x-4 gap-y-1">
          <Etat code={dossier.etat} />
          {[dossier.id, dossier.client.ville, libelle(dossier.agence)].filter(Boolean).join(' · ')}
        </p>
      </header>
      <Temoin dossier={dossier} />
      <Trace dossier={dossier} />
      <div className="grid grid-cols-1 items-start gap-4 md:gap-6 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)] lg:grid-rows-[auto_1fr]">
        <Facture dossier={dossier} surChangement={remplacer} paiementActif={sante?.paiement.startsWith('actif') ?? false} />
        <aside className="min-w-0 space-y-4 md:space-y-6 lg:row-span-2">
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
    <dl className="regle grid grid-cols-2 gap-x-4 gap-y-2 pt-3 md:flex md:justify-between md:gap-x-6 md:pt-4 [&>div]:min-w-0">
      <div>
        <dt className="note">{t('Responsable du dossier', 'Job owner')}</dt>
        <dd className="text-lg leading-snug font-bold">{responsable?.nom ?? t('Personne pour le moment', 'No one yet')}</dd>
        {responsable && <dd className="note">{libelle(responsable.role)}</dd>}
      </div>
      <div>
        <dt className="note">{t('Prochaine action', 'Next step')}</dt>
        <dd className="text-lg leading-snug font-bold">{prochaine_action?.libelle ?? t('Aucune, le dossier est à jour', 'None, this job is up to date')}</dd>
        {prochaine_action && <dd className="note">{libelle(prochaine_action.role)}</dd>}
      </div>
      {demande_devis && (
        <div>
          <dt className="note">{t('Preneur du devis', 'Quote handled by')}</dt>
          <dd className="text-lg leading-snug font-bold">{demande_devis.pris_par ?? t('Personne pour le moment', 'No one yet')}</dd>
          {demande_devis.pris_le && <dd className="note">{t(`depuis le ${enDate(demande_devis.pris_le)}`, `since ${enDate(demande_devis.pris_le)}`)}</dd>}
        </div>
      )}
      <div>
        <dt className="note">{t('Mis à jour', 'Updated')}</dt>
        <dd className="note font-semibold">{enDate(maj)}</dd>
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
      <h2 id="devis" className="titre-section">{t('Demande de devis', 'Quote request')}</h2>
      {demande
        ? <><p className="mt-2 font-semibold">{demande.objet}</p><p className="note mt-1">{t(`Transmise au service devis le ${enDate(demande.transmise_le)}`, `Sent to the quotes team on ${enDate(demande.transmise_le)}`)}</p></>
        : <p className="note mt-2">{t('Aucune demande sur ce dossier.', 'No quote request on this job.')}</p>}
      <div aria-live="polite">
        {demande?.pris_par && (
          <p className="mt-3 border-l-4 border-relais bg-relais-clair px-4 py-3 font-semibold text-relais">
            {t('Pris par', 'Taken by')} {demande.pris_par}{demande.pris_le && t(`, le ${enDate(demande.pris_le)}`, ` on ${enDate(demande.pris_le)}`)}
          </p>
        )}
      </div>
      {demande && !demande.pris_par && (
        <button type="button" className="bouton-plein mt-4 w-full" disabled={enCours} onClick={() => envoyer(async () => surChangement(await api.prendreDevis(dossier.id, auteur)))}>
          {t('Je prends', "I'll take it")}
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
      <h2 id="suivi" className="titre-section">{t('Suivi client', 'Customer tracking')}</h2>
      <p className="note mt-2">{t('Une page sans montant, que le client ouvre sur son téléphone.', 'A page with no amounts that the customer opens on their phone.')}</p>
      {adresse
        ? <LienACopier nom={t('Adresse de suivi', 'Tracking link')} adresse={window.location.origin + adresse} />
        : <button type="button" className="bouton-clair mt-4 w-full" disabled={enCours} onClick={() => envoyer(async () => setAdresse((await api.creerLienSuivi(id)).adresse))}>{t('Lien de suivi pour le client', 'Get customer tracking link')}</button>}
      {erreur && <div className="mt-3"><Alerte>{erreur}</Alerte></div>}
    </section>
  )
}

function Connu({ dossier: { machine, contrat }, dateExport }: { dossier: Dossier; dateExport: string | null }) {
  const provenance = (source: string) => dateExport ? t(`${source}, export du ${enJour(dateExport)}`, `${source}, exported ${enJour(dateExport)}`) : source
  return (
    <section className="feuille" aria-labelledby="connu">
      <h2 id="connu" className="titre-section">{t('Machine et contrat', 'Machine and contract')}</h2>
      <div className="mt-3 divide-y divide-filet">
        <div className="pb-4">
          <h3 className="note mb-1">{t('Machine', 'Machine')}</h3>
          <p className="font-semibold">{[machine?.type, machine?.marque, machine?.modele].filter(Boolean).join(', ') || t('Non identifiée', 'Not identified')}</p>
          {machine?.id && <p className="text-sm">{machine.id}</p>}
          {machine && <p className="mt-1 text-sm break-words text-gris">{provenance(machine.source)}</p>}
        </div>
        <div className="pt-4">
          <h3 className="note mb-1">{t('Contrat', 'Contract')}</h3>
          {contrat ? <ResumeContrat contrat={contrat} provenance={provenance(contrat.source)} /> : <p className="font-semibold">{t("Aucun contrat à la date de l'intervention", 'No contract on the date of the job')}</p>}
        </div>
      </div>
    </section>
  )
}

function ResumeContrat({ contrat, provenance }: { contrat: Contrat; provenance: string }) {
  const postes = [
    { nom: t('Déplacement', 'Travel'), couvert: contrat.couvre.deplacement },
    { nom: t("Main-d'œuvre", 'Labour'), couvert: contrat.couvre.main_oeuvre },
    { nom: t('Pièces', 'Parts'), couvert: contrat.couvre.pieces },
  ]
  return (
    <>
      <p className="font-semibold">{contrat.formule}</p>
      <p>{enPeriode(contrat.debut, contrat.fin)}</p>
      {!contrat.actif && <p className="text-alerte">{t("Pas en vigueur le jour de l'intervention", 'Not in force on the day of the job')}</p>}
      <ul className="mt-1">
        {postes.map(({ nom, couvert }) => <li key={nom}>{nom}{t(' : ', ': ')}{couvert ? t('compris', 'included') : t('à facturer', 'billable')}</li>)}
      </ul>
      <p className="mt-1 text-sm break-words text-gris">{provenance}</p>
    </>
  )
}

function LigneDeTemps({ evenements }: { evenements: Evenement[] }) {
  const recentsDAbord = [...evenements].sort((a, b) => b.date.localeCompare(a.date))
  return (
    <section className="feuille" aria-labelledby="temps">
      <h2 id="temps" className="titre-section">{t('Historique du dossier', 'Job history')}</h2>
      {evenements.length === 0 && <p className="note mt-2">{t("Rien n'est encore arrivé sur ce dossier.", 'Nothing has happened on this job yet.')}</p>}
      <ol className="mt-4">
        {recentsDAbord.map((e) => (
          <li key={e.date + e.type + e.texte} className="relative ml-1 border-l border-filet pb-6 pl-4 last:border-transparent last:pb-0">
            <span aria-hidden="true" className="absolute top-2 -left-[4.5px] size-2 bg-relais" />
            <time className="note" dateTime={e.date}>{enDate(e.date)}</time>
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
