import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, type Dossier, type Ticket } from '../api.ts'
import { dicteeDisponible, useDictee } from '../dictee.ts'
import { useEnvoi, useLecture } from '../donnees.ts'
import { useAuteur } from '../identite.tsx'
import { navigateurIntegre, nomNavigateur } from '../navigateur.ts'
import { rienAFacturer } from '../Facture.tsx'
import { enEuros } from '../libelles.ts'
import { BoutonPhoto } from '../BoutonPhoto.tsx'
import { Recherche } from '../Recherche.tsx'
import { RelectureTicket } from '../RelectureTicket.tsx'
import { Alerte, Chargement, Formule, Titre } from '../ui.tsx'

export function Technicien() {
  const id = useSearchParams()[0].get('dossier')
  return (
    <div className="mx-auto max-w-xl">
      <Formule nom="Essential">Du compte rendu à la facture, chaque jour</Formule>
      {id ? <CompteRendu key={id} id={id} /> : <ChoixDossier />}
    </div>
  )
}

function ChoixDossier() {
  return (
    <>
      <Titre aide="Choisis le dossier, puis raconte ce que tu as fait.">Quelle intervention ?</Titre>
      <Recherche lien={(id) => '/t?dossier=' + encodeURIComponent(id)} />
    </>
  )
}

function CompteRendu({ id }: { id: string }) {
  const { donnees: dossier, erreur } = useLecture<Dossier>(api.cheminDossier(id))
  const [texte, setTexte] = useState('')
  const [ticket, setTicket] = useState<Ticket | null>(null)
  const [confirme, setConfirme] = useState<Dossier | null>(null)
  const auteur = useAuteur()

  async function reessayer() {
    const relu = await api.comprendre(texte, id)
    if (relu.mode === 'ia') setTicket(relu)
    return relu
  }

  if (erreur) return <Alerte>{erreur.statut === 404 ? `Dossier ${id} introuvable.` : erreur.message} <Link className="lien" to="/t">Choisir un autre dossier</Link></Alerte>
  if (!dossier) return <Chargement quoi="du dossier" />
  if (confirme) return <Suite dossier={confirme} />
  if (dossier.facture_preparee?.validee_par) {
    return <Alerte>La facture de {dossier.client.nom} est déjà validée par {dossier.facture_preparee.validee_par} : ce compte rendu ne peut plus changer. <Link className="lien" to="/t">Choisir un autre dossier</Link></Alerte>
  }
  return (
    <>
      <div className="mb-6 flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold">{dossier.client.nom}</h1>
          <p className="text-gris">{[dossier.id, dossier.machine?.type].filter(Boolean).join(' · ')}</p>
        </div>
        <Link to="/t" className="lien flex min-h-11 shrink-0 items-center">Changer</Link>
      </div>
      {/* La saisie reste montée, pour retrouver le texte après « Reprendre la dictée ». */}
      <div hidden={ticket !== null}><Saisie dossier={dossier} texte={texte} setTexte={setTexte} surTicket={setTicket} /></div>
      {ticket && (
        <RelectureTicket
          key={ticket.mode}
          ticket={ticket}
          surReessai={reessayer}
          surRetour={() => setTicket(null)}
          surConfirmation={async (relu) => setConfirme(await api.confirmer(id, relu, auteur))}
        />
      )}
    </>
  )
}

type PropsSaisie = { dossier: Dossier; texte: string; setTexte: (texte: string) => void; surTicket: (ticket: Ticket) => void }

function Saisie({ dossier, texte, setTexte, surTicket }: PropsSaisie) {
  const dictee = useDictee(texte, setTexte)
  const { enCours, erreur, envoyer } = useEnvoi()
  const photo = useEnvoi()
  const bonDOrigine = dossier.evenements.find((e) => e.type === 'intervention')?.texte

  function comprendre() {
    dictee.arreter()
    envoyer(async () => surTicket(await api.comprendre(texte, dossier.id)))
  }

  return (
    <div className="space-y-5">
      {dicteeDisponible ? <BoutonMicro {...dictee} inactif={photo.enCours} /> : <p className="text-gris">Ce navigateur ne sait pas écouter. Tape ton compte rendu ci-dessous.</p>}
      <BoutonPhoto texte={texte} setTexte={setTexte} inactif={dictee.phase !== 'repos' || enCours} envoi={photo} />
      {(!dicteeDisponible || navigateurIntegre) && (
        <p className="text-sm text-gris">Navigateur détecté : {nomNavigateur}. La dictée marche dans Chrome (Android, ordinateur) ou Safari (iPhone).</p>
      )}
      {dictee.erreur && <Alerte>{dictee.erreur}</Alerte>}
      <div>
        <label htmlFor="compte-rendu" className="mb-2 block font-semibold">Compte rendu</label>
        <textarea
          id="compte-rendu"
          rows={6}
          className="champ py-3 text-lg"
          placeholder="Ce que tu as trouvé, les pièces posées, celles à commander, le temps passé."
          value={texte}
          readOnly={dictee.phase === 'ecoute'}
          onChange={(e) => setTexte(e.target.value)}
        />
        {bonDOrigine && !texte && (
          <button type="button" className="lien min-h-11" onClick={() => setTexte(bonDOrigine)}>Reprendre le texte du bon d'origine</button>
        )}
      </div>
      {erreur && <Alerte>{erreur}</Alerte>}
      <button type="button" className="bouton-plein min-h-14 w-full text-lg" disabled={enCours || photo.enCours || !texte.trim()} onClick={comprendre}>
        {enCours ? 'Lecture en cours…' : 'Comprendre le compte rendu'}
      </button>
    </div>
  )
}

const CONSIGNES = {
  repos: 'Appuie, puis raconte.',
  ecoute: "J'écoute. Le texte s'écrit en dessous.",
  verification: 'Parle encore : je vérifie que le micro capte.',
}

type PropsMicro = { phase: keyof typeof CONSIGNES; niveau: number | null; demarrer: () => void; arreter: () => void; inactif: boolean }

function BoutonMicro({ phase, niveau, demarrer, arreter, inactif }: PropsMicro) {
  const enEcoute = phase !== 'repos'
  return (
    <div className="flex flex-col items-center gap-3 py-2">
      <button
        type="button"
        aria-pressed={enEcoute}
        disabled={inactif}
        onClick={enEcoute ? arreter : demarrer}
        className={'flex size-44 flex-col items-center justify-center gap-2 rounded-full text-xl font-bold text-white disabled:opacity-50 ' + (enEcoute ? 'ecoute bg-refus' : 'bg-relais')}
      >
        <svg aria-hidden="true" viewBox="0 0 24 24" className="size-14" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
          {enEcoute ? <rect x="7" y="7" width="10" height="10" rx="1.5" fill="currentColor" /> : <><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3" /></>}
        </svg>
        {enEcoute ? 'Arrêter' : 'Parler'}
      </button>
      <p aria-live="polite" className="text-gris">{CONSIGNES[phase]}</p>
      {niveau !== null && <TemoinMicro niveau={niveau} />}
    </div>
  )
}

/** Une voix normale donne environ 0,1 : l'échelle est étirée pour que la barre bouge nettement. */
const ETIREMENT = 500

function TemoinMicro({ niveau }: { niveau: number }) {
  const pourcentage = Math.min(100, Math.round(niveau * ETIREMENT))
  return (
    <div role="meter" aria-label="Niveau du micro" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pourcentage} className="h-3 w-44 overflow-hidden rounded-full bg-filet">
      <div className="h-full bg-relais transition-[width] duration-100" style={{ width: pourcentage + '%' }} />
    </div>
  )
}

function Suite({ dossier }: { dossier: Dossier }) {
  return (
    <section>
      <h1 id="suite" className="text-3xl font-bold">La suite de ton dossier</h1>
      <p className="mt-2 text-gris">{dossier.client.nom} · {dossier.id}</p>
      <ol aria-labelledby="suite" className="my-6 divide-y divide-filet border-y border-filet text-lg">
        <li className="py-4">{phraseFacture(dossier)}</li>
        <li className="py-4">{phraseDevis(dossier)}</li>
        <li className="py-4">{phraseResponsable(dossier)}</li>
      </ol>
      <Link to={'/d/' + encodeURIComponent(dossier.id)} className="bouton-plein min-h-14 w-full text-lg">Voir le dossier</Link>
      <Link to="/t" className="lien mt-2 flex min-h-12 items-center justify-center">Dicter une autre intervention</Link>
    </section>
  )
}

function phraseFacture({ facture_preparee: facture }: Dossier): string {
  if (!facture) return "Aucune facture n'a été préparée."
  if (facture.bloquee) return rienAFacturer(facture) ? `${facture.motif}` : `Facture bloquée : ${facture.motif}`
  return `Facture préparée : ${enEuros(facture.total_ht)} HT. Rien ne part sans validation.`
}

function phraseDevis({ demande_devis, ticket }: Dossier): string {
  const aCommander = ticket?.pieces_a_commander ?? []
  const pieces = aCommander.length > 0 ? `À commander : ${aCommander.map((p) => p.libelle).join(', ')}.` : ''
  const devis = demande_devis ? `Demande transmise au service devis : ${demande_devis.objet}.` : ''
  return [devis, pieces].filter(Boolean).join(' ') || 'Aucun devis demandé, aucune pièce à commander.'
}

function phraseResponsable({ responsable, prochaine_action }: Dossier): string {
  const qui = responsable ? `${responsable.nom} tient le dossier.` : "Personne ne tient encore le dossier."
  return prochaine_action ? `${qui} Prochaine action : ${prochaine_action.libelle}.` : qui
}
