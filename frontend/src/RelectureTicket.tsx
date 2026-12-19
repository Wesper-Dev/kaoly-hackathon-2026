import { useState } from 'react'
import type { Piece, PieceCatalogue, Ticket } from './api.ts'
import { ChoixPiece } from './ChoixPiece.tsx'
import { useEnvoi } from './donnees.ts'
import { enPourcent } from './libelles.ts'
import { Alerte, ModeSecours } from './ui.tsx'

type Props = { ticket: Ticket; surRetour: () => void; surConfirmation: (ticket: Ticket) => Promise<void> }
type ListePieces = 'pieces' | 'pieces_a_commander'

export function RelectureTicket({ ticket: recu, surRetour, surConfirmation }: Props) {
  const [ticket, setTicket] = useState(recu)
  const [verifies, setVerifies] = useState<string[]>([])
  const { enCours, erreur, envoyer } = useEnvoi()
  const modifier = (changement: Partial<Ticket>) => setTicket({ ...ticket, ...changement })
  const manque = ceQuiManque(ticket)

  return (
    <section className="space-y-6">
      <h2 className="text-2xl font-bold">Ce que Relais a compris</h2>
      {ticket.mode === 'secours' && <ModeSecours motif={ticket.motif_secours} />}
      <Pieces titre="Pièces posées" vide="Aucune pièce posée." liste="pieces" ticket={ticket} modifier={modifier} />
      <Pieces titre="Pièces à commander" vide="Aucune pièce à commander." liste="pieces_a_commander" ticket={ticket} modifier={modifier} />
      <Duree heures={ticket.duree_heures} changer={(duree_heures) => modifier({ duree_heures })} />
      <Resolu resolu={ticket.resolu} changer={(resolu) => modifier({ resolu })} />
      <Devis objet={ticket.demande_devis?.objet ?? null} changer={(objet) => modifier({ demande_devis: objet === null ? null : { objet } })} />
      {ticket.a_confirmer.length > 0 && <PointsAVerifier points={ticket.a_confirmer} verifies={verifies} changer={setVerifies} />}
      {erreur && <Alerte>{erreur}</Alerte>}
      <div className="space-y-2">
        {manque && <p className="text-alerte">{manque}</p>}
        <button
          type="button" className="bouton-plein min-h-14 w-full text-lg" disabled={enCours || manque !== null}
          onClick={() => envoyer(() => surConfirmation(sansPointsVerifies(ticket, verifies)))}
        >
          {enCours ? 'Envoi…' : 'Confirmer'}
        </button>
        <button type="button" className="bouton-clair w-full" disabled={enCours} onClick={surRetour}>Reprendre le compte rendu</button>
      </div>
    </section>
  )
}

function ceQuiManque({ pieces, pieces_a_commander, demande_devis }: Ticket): string | null {
  if (pieces.some((p) => p.reference === null)) return 'Choisis la référence de chaque pièce posée pour confirmer.'
  if ([...pieces, ...pieces_a_commander].some((p) => !(p.quantite > 0))) return 'Indique la quantité de chaque pièce pour confirmer.'
  if (demande_devis && !demande_devis.objet.trim()) return 'Dis ce que le client demande, ou retire le devis.'
  return null
}

const sansPointsVerifies = (ticket: Ticket, verifies: string[]): Ticket =>
  ({ ...ticket, a_confirmer: ticket.a_confirmer.filter((point) => !verifies.includes(point)) })

type PropsPieces = { titre: string; vide: string; liste: ListePieces; ticket: Ticket; modifier: (c: Partial<Ticket>) => void }

function Pieces({ titre, vide, liste, ticket, modifier }: PropsPieces) {
  const [ajout, setAjout] = useState(false)
  const pieces = ticket[liste]
  const autre: ListePieces = liste === 'pieces' ? 'pieces_a_commander' : 'pieces'
  const sans = (index: number) => pieces.filter((_, i) => i !== index)

  function ajouter({ reference, libelle }: PieceCatalogue) {
    modifier({ [liste]: [...pieces, { reference, libelle, quantite: 1, confiance: 1, extrait: '', choix: [] }] })
    setAjout(false)
  }

  return (
    <div>
      <h3 className="font-semibold">{titre}</h3>
      {pieces.length === 0 && <p className="mt-1 text-gris">{vide}</p>}
      <ul aria-label={titre} className="mt-2 space-y-3">
        {pieces.map((piece, i) => (
          <PieceRelue
            key={piece.extrait + i}
            piece={piece}
            deplacer={liste === 'pieces' ? 'Pas posée, à commander' : 'Elle est posée'}
            modifier={(changement) => modifier({ [liste]: pieces.map((p, j) => (j === i ? { ...p, ...changement } : p)) })}
            surDeplacement={() => modifier({ [liste]: sans(i), [autre]: [...ticket[autre], piece] })}
            surRetrait={() => modifier({ [liste]: sans(i) })}
          />
        ))}
      </ul>
      {ajout && <ChoixPiece candidats={[]} surChoix={ajouter} />}
      <button type="button" className="lien min-h-11" onClick={() => setAjout(!ajout)}>{ajout ? "Annuler l'ajout" : 'Ajouter une pièce'}</button>
    </div>
  )
}

type PropsPiece = { piece: Piece; deplacer: string; modifier: (c: Partial<Piece>) => void; surDeplacement: () => void; surRetrait: () => void }

function PieceRelue({ piece, deplacer, modifier, surDeplacement, surRetrait }: PropsPiece) {
  return (
    <li className="feuille p-4">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="font-semibold">{piece.libelle}</p>
          <p className="text-sm text-gris">{piece.reference ?? 'Référence à choisir'}{piece.reference && piece.extrait && ` · confiance ${enPourcent(piece.confiance)}`}</p>
        </div>
        <label className="shrink-0 text-sm text-gris">
          Quantité
          <input
            type="number" inputMode="decimal" min={0} step="any" className="champ mt-1 block w-20 text-center text-lg"
            value={piece.quantite || ''} onChange={(e) => modifier({ quantite: Number(e.target.value) })}
          />
        </label>
      </div>
      {piece.extrait && <blockquote className="mt-2 text-gris">« {piece.extrait} »</blockquote>}
      {piece.reference === null && <ChoixPiece candidats={piece.choix} surChoix={({ reference, libelle }) => modifier({ reference, libelle, confiance: 1 })} />}
      <div className="mt-2 flex flex-wrap gap-x-6">
        {piece.reference !== null && <button type="button" className="lien min-h-11" onClick={() => modifier({ reference: null })}>Changer la référence</button>}
        <button type="button" className="lien min-h-11" onClick={surDeplacement}>{deplacer}</button>
        <button type="button" className="lien min-h-11" onClick={surRetrait}>Retirer</button>
      </div>
    </li>
  )
}

function Duree({ heures, changer }: { heures: number | null; changer: (heures: number | null) => void }) {
  return (
    <label className="block font-semibold">
      Temps sur place, en heures
      <input
        type="number" inputMode="decimal" min={0} max={24} step={0.25} className="champ mt-2 block max-w-40 text-lg font-normal"
        value={heures ?? ''} onChange={(e) => changer(Number(e.target.value) || null)}
      />
    </label>
  )
}

function Resolu({ resolu, changer }: { resolu: boolean | null; changer: (resolu: boolean) => void }) {
  return (
    <fieldset>
      <legend className="font-semibold">La panne est résolue ?</legend>
      <div className="mt-2 flex gap-3">
        {[{ nom: 'Oui', valeur: true }, { nom: 'Non', valeur: false }].map(({ nom, valeur }) => (
          <label key={nom} className="flex min-h-12 flex-1 items-center justify-center gap-3 rounded-lg border border-gris/60 bg-white text-lg has-checked:border-relais has-checked:bg-relais-clair">
            <input type="radio" name="resolu" className="size-5 accent-relais" checked={resolu === valeur} onChange={() => changer(valeur)} />
            {nom}
          </label>
        ))}
      </div>
    </fieldset>
  )
}

function Devis({ objet, changer }: { objet: string | null; changer: (objet: string | null) => void }) {
  if (objet === null) return <button type="button" className="lien min-h-11" onClick={() => changer('')}>Ajouter une demande de devis</button>
  return (
    <div>
      <label className="block font-semibold">
        Demande de devis
        <input className="champ mt-2 block font-normal" placeholder="Ce que le client demande" value={objet} onChange={(e) => changer(e.target.value)} />
      </label>
      <button type="button" className="lien min-h-11" onClick={() => changer(null)}>Pas de devis</button>
    </div>
  )
}

function PointsAVerifier({ points, verifies, changer }: { points: string[]; verifies: string[]; changer: (v: string[]) => void }) {
  return (
    <fieldset className="rounded-lg bg-alerte-clair p-4 text-alerte">
      <legend className="float-left mb-1 font-semibold">À vérifier (coche ce qui est réglé)</legend>
      {points.map((point) => (
        <label key={point} className="clear-both flex min-h-11 items-center gap-3">
          <input
            type="checkbox" className="size-6 shrink-0 accent-alerte" checked={verifies.includes(point)}
            onChange={(e) => changer(e.target.checked ? [...verifies, point] : verifies.filter((v) => v !== point))}
          />
          {point}
        </label>
      ))}
    </fieldset>
  )
}
