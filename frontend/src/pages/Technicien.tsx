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
    <div className="mx-auto w-full max-w-prose">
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
      <div className="regle mb-4 flex items-start justify-between gap-4 pt-3">
        <div className="min-w-0">
          <h1 className="font-titre text-[clamp(28px,3vw,40px)] leading-[1.08] tracking-[-0.03em]">{dossier.client.nom}</h1>
          <p className="note mt-1">{[dossier.id, dossier.machine?.type].filter(Boolean).join(' · ')}</p>
        </div>
        <Link to="/t" className="lien min-h-cible shrink-0 text-note">Changer</Link>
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
    <div className="space-y-4">
      {dicteeDisponible ? <BoutonMicro {...dictee} inactif={photo.enCours} /> : <p className="text-gris">Ce navigateur ne sait pas écouter. Tape ton compte rendu ci-dessous.</p>}
      <BoutonPhoto texte={texte} setTexte={setTexte} inactif={dictee.phase !== 'repos' || enCours} envoi={photo} />
      {(!dicteeDisponible || navigateurIntegre) && (
        <p className="text-sm text-gris">Navigateur détecté : {nomNavigateur}. Tu peux taper ton compte rendu ou essayer de le dicter dans Chrome ou Safari.</p>
      )}
      {dictee.erreur && <Alerte>{dictee.erreur}</Alerte>}
      <div>
        <label htmlFor="compte-rendu" className="mb-2 block font-semibold">Compte rendu</label>
        <textarea
          id="compte-rendu"
          rows={6}
          className="champ block resize-y py-3 leading-relaxed"
          placeholder="Panne résolue ? Indique la durée, les pièces posées et leur quantité, celles à commander et tout devis demandé."
          value={texte}
          readOnly={dictee.phase === 'ecoute'}
          onChange={(e) => setTexte(e.target.value)}
        />
        {bonDOrigine && !texte && (
          <button type="button" className="lien min-h-11" onClick={() => setTexte(bonDOrigine)}>Reprendre le texte du bon d'origine</button>
        )}
      </div>
      {erreur && <Alerte>{erreur}</Alerte>}
      <button type="button" className="bouton-plein w-full" disabled={enCours || photo.enCours || !texte.trim()} onClick={comprendre}>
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
    <div className="flex flex-col items-center gap-2">
      <button
        type="button"
        aria-pressed={enEcoute}
        disabled={inactif}
        onClick={enEcoute ? arreter : demarrer}
        className={'flex size-36 flex-col items-center justify-center gap-2 rounded-full text-lg font-bold text-white transition-colors disabled:bg-alerte-clair disabled:text-gris ' + (enEcoute ? 'ecoute bg-refus' : 'bg-relais enabled:hover:bg-relais-fonce')}
      >
        <svg aria-hidden="true" viewBox="0 0 24 24" className="size-11" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
          {enEcoute ? <rect x="7" y="7" width="10" height="10" rx="1.5" fill="currentColor" /> : <><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3" /></>}
        </svg>
        {enEcoute ? 'Arrêter' : 'Parler'}
      </button>
      <p aria-live="polite" className="note text-center">{CONSIGNES[phase]}</p>
      {niveau !== null && <TemoinMicro niveau={niveau} />}
    </div>
  )
}

/** Une voix normale donne environ 0,1 : l'échelle est étirée pour que la barre bouge nettement. */
const ETIREMENT = 500

function TemoinMicro({ niveau }: { niveau: number }) {
  const pourcentage = Math.min(100, Math.round(niveau * ETIREMENT))
  return (
    <div role="meter" aria-label="Niveau du micro" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pourcentage} className="h-2 w-36 overflow-hidden bg-filet">
      <div className="h-full bg-relais transition-[width] duration-100" style={{ width: pourcentage + '%' }} />
    </div>
  )
}

function Suite({ dossier }: { dossier: Dossier }) {
  return (
    <section>
      <h1 id="suite" className="titre-page">La suite de ton dossier</h1>
      <p className="note mt-2">{dossier.client.nom} · {dossier.id}</p>
      <ol aria-labelledby="suite" className="liste my-6">
        <li className="p-4 first:font-semibold md:px-6">{phraseFacture(dossier)}</li>
        <li className="p-4 first:font-semibold md:px-6">{phraseDevis(dossier)}</li>
        <li className="p-4 first:font-semibold md:px-6">{phraseResponsable(dossier)}</li>
      </ol>
      <Link to={'/d/' + encodeURIComponent(dossier.id)} className="bouton-plein w-full">Voir le dossier</Link>
      <Link to="/t" className="lien mt-2 flex min-h-12 items-center justify-center">Dicter une autre intervention</Link>
    </section>
  )
}

function phraseFacture({ facture_preparee: facture }: Dossier): string {
  if (!facture) return "Aucune facture n'a été préparée."
  if (facture.bloquee) return rienAFacturer(facture) ? `${facture.motif}` : `Facture bloquée : ${facture.motif}`
  return `Facture préparée : ${enEuros(facture.total_ht)} HT. La comptabilité doit encore valider la facture.`
}

function phraseDevis({ demande_devis, ticket }: Dossier): string {
  const aCommander = ticket?.pieces_a_commander ?? []
  const pieces = aCommander.length > 0 ? `À commander : ${aCommander.map((p) => p.libelle).join(', ')}.` : ''
  const devis = demande_devis ? `Demande transmise au service devis : ${demande_devis.objet}.` : ''
  return [devis, pieces].filter(Boolean).join(' ') || 'Aucun devis demandé, aucune pièce à commander.'
}

function phraseResponsable({ responsable, prochaine_action }: Dossier): string {
  const qui = responsable ? `${responsable.nom} est responsable du dossier.` : "Personne ne tient encore le dossier."
  return prochaine_action ? `${qui} Prochaine action : ${prochaine_action.libelle}.` : qui
}
