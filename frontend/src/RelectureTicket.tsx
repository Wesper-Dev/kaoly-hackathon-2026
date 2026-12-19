import { useState } from 'react'
import type { Piece, PieceCatalogue, Ticket } from './api.ts'
import { ChoixPiece } from './ChoixPiece.tsx'
import { useEnvoi } from './donnees.ts'
import { t } from './langue.ts'
import { LectureSurlignee } from './LectureSurlignee.tsx'
import { Alerte, ModeSecours, PointsAVerifier, tousVerifies } from './ui.tsx'

type Props = { ticket: Ticket; surReessai: () => Promise<Ticket>; surRetour: () => void; surConfirmation: (ticket: Ticket) => Promise<void> }
/** Motif donné par l'API quand le fournisseur d'IA ne répond pas. */
const IA_INJOIGNABLE = 'IA injoignable'
type ListePieces = 'pieces' | 'pieces_a_commander'

export function RelectureTicket({ ticket: recu, surReessai, surRetour, surConfirmation }: Props) {
  const [ticket, setTicket] = useState(recu)
  const [verifies, setVerifies] = useState<string[]>([])
  const { enCours, erreur, envoyer } = useEnvoi()
  const modifier = (changement: Partial<Ticket>) => setTicket({ ...ticket, ...changement })
  const manque = ceQuiManque(ticket, verifies)

  return (
    <section className="space-y-4">
      <h2 className="titre-section">{t('Ce que Relais a compris', 'What Relais understood')}</h2>
      <LectureSurlignee recu={recu} ticket={ticket} />
      {ticket.mode === 'secours' && <ModeSecours motif={ticket.motif_secours} />}
      {ticket.motif_secours === IA_INJOIGNABLE && <Reessai surReessai={surReessai} />}
      <Pieces titre={t('Pièces posées', 'Parts fitted')} vide={t('Aucune pièce posée.', 'No parts fitted.')} liste="pieces" ticket={ticket} modifier={modifier} />
      <Pieces titre={t('Pièces à commander', 'Parts to order')} vide={t('Aucune pièce à commander.', 'No parts to order.')} liste="pieces_a_commander" ticket={ticket} modifier={modifier} />
      <Duree heures={ticket.duree_heures} changer={(duree_heures) => modifier({ duree_heures })} />
      <Resolu resolu={ticket.resolu} changer={(resolu) => modifier({ resolu })} />
      <Devis objet={ticket.demande_devis?.objet ?? null} changer={(objet) => modifier({ demande_devis: objet === null ? null : { objet } })} />
      {ticket.a_confirmer.length > 0 && <PointsAVerifier points={ticket.a_confirmer} verifies={verifies} changer={setVerifies} />}
      {erreur && <Alerte>{erreur}</Alerte>}
      <div className="space-y-2">
        {manque && <p className="font-semibold text-alerte">{manque}</p>}
        <button
          type="button" className="bouton-plein w-full" disabled={enCours || manque !== null}
          onClick={() => envoyer(() => surConfirmation(sansPointsVerifies(ticket, verifies)))}
        >
          {enCours ? t('Envoi…', 'Sending…') : t('Confirmer', 'Confirm')}
        </button>
        <button type="button" className="bouton-clair w-full" disabled={enCours} onClick={surRetour}>{t('Reprendre le compte rendu', 'Back to the job report')}</button>
      </div>
    </section>
  )
}

function Reessai({ surReessai }: Pick<Props, 'surReessai'>) {
  const [echecs, setEchecs] = useState(0)
  const { enCours, erreur, envoyer } = useEnvoi()

  async function reessayer() {
    if ((await surReessai()).mode === 'secours') setEchecs(echecs + 1)
  }

  return (
    <div className="space-y-2">
      <button type="button" className="bouton-clair w-full" disabled={enCours} onClick={() => envoyer(reessayer)}>{enCours ? t('Lecture en cours…', 'Reading…') : t("Réessayer avec l'IA", 'Try again with AI')}</button>
      <p role="status" className="text-sm text-gris">
        {echecs > 0 ? t("L'IA ne répond toujours pas. Ta relecture est gardée.", "The AI still isn't responding. Your changes are kept.") : t("Si l'IA répond, sa lecture remplace celle-ci.", 'If the AI responds, its reading replaces this one.')}
      </p>
      {erreur && <Alerte>{erreur}</Alerte>}
    </div>
  )
}

function ceQuiManque({ pieces, pieces_a_commander, demande_devis, a_confirmer }: Ticket, verifies: string[]): string | null {
  if (pieces.some((p) => p.reference === null)) return t('Choisis la référence de chaque pièce posée pour confirmer.', 'Choose a part number for each part fitted to confirm.')
  if ([...pieces, ...pieces_a_commander].some((p) => !(p.quantite > 0))) return t('Indique la quantité de chaque pièce pour confirmer.', 'Enter a quantity for each part to confirm.')
  if (demande_devis && !demande_devis.objet.trim()) return t('Dis ce que le client demande, ou retire le devis.', 'Say what the customer wants, or remove the quote.')
  if (!tousVerifies(a_confirmer, verifies)) return t('Coche chaque point à vérifier pour confirmer.', 'Tick each item to check to confirm.')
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
      {pieces.length === 0 && <p className="note mt-2 border-y border-filet py-4">{vide}</p>}
      <ul aria-label={titre} className="mt-2 space-y-3">
        {pieces.map((piece, i) => (
          <PieceRelue
            key={piece.extrait + i}
            piece={piece}
            deplacer={liste === 'pieces' ? t('Pas posée, à commander', 'Not fitted, to order') : t('Elle est posée', 'It was fitted')}
            modifier={(changement) => modifier({ [liste]: pieces.map((p, j) => (j === i ? { ...p, ...changement } : p)) })}
            surDeplacement={() => modifier({ [liste]: sans(i), [autre]: [...ticket[autre], piece] })}
            surRetrait={() => modifier({ [liste]: sans(i) })}
          />
        ))}
      </ul>
      {ajout && <ChoixPiece candidats={[]} surChoix={ajouter} />}
      <button type="button" className="lien min-h-11" onClick={() => setAjout(!ajout)}>{ajout ? t("Annuler l'ajout", 'Cancel') : t('Ajouter une pièce', 'Add a part')}</button>
    </div>
  )
}

type PropsPiece = { piece: Piece; deplacer: string; modifier: (c: Partial<Piece>) => void; surDeplacement: () => void; surRetrait: () => void }

function PieceRelue({ piece, deplacer, modifier, surDeplacement, surRetrait }: PropsPiece) {
  return (
    <li className="feuille">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="font-semibold">{piece.libelle}</p>
          <p className="text-sm text-gris">{piece.reference ?? t('Référence à choisir', 'Part number to choose')}{piece.reference && piece.extrait && t(' · référence trouvée', ' · part number found')}</p>
        </div>
        <label className="note shrink-0 font-semibold">
          {t('Quantité', 'Quantity')}
          <input
            type="number" inputMode="decimal" min={0} step="any" className="champ mt-1 block w-20 text-center font-bold"
            value={piece.quantite || ''} onChange={(e) => modifier({ quantite: Number(e.target.value) })}
          />
        </label>
      </div>
      {piece.extrait && <blockquote className="note mt-2">{t(`« ${piece.extrait} »`, `“${piece.extrait}”`)}</blockquote>}
      {(piece.reference === null || piece.choix.length > 0) && <ChoixPiece candidats={piece.choix} choisie={piece.reference} surChoix={({ reference, libelle }) => modifier({ reference, libelle, confiance: 1 })} />}
      <div className="mt-3 flex flex-wrap gap-x-4 border-t border-filet text-note">
        {piece.reference !== null && piece.choix.length === 0 && <button type="button" className="lien min-h-11" onClick={() => modifier({ reference: null })}>{t('Changer la référence', 'Change part number')}</button>}
        <button type="button" className="lien min-h-11" onClick={surDeplacement}>{deplacer}</button>
        <button type="button" className="lien min-h-11" onClick={surRetrait}>{t('Retirer', 'Remove')}</button>
      </div>
    </li>
  )
}

function Duree({ heures, changer }: { heures: number | null; changer: (heures: number | null) => void }) {
  return (
    <label className="block font-semibold">
      {t('Temps sur place, en heures', 'Time on site, in hours')}
      <input
        type="number" inputMode="decimal" min={0} max={24} step={0.25} className="champ mt-2 block max-w-40 font-normal"
        value={heures ?? ''} onChange={(e) => changer(Number(e.target.value) || null)}
      />
    </label>
  )
}

function Resolu({ resolu, changer }: { resolu: boolean | null; changer: (resolu: boolean) => void }) {
  return (
    <fieldset>
      <legend className="font-semibold">{t('La panne est résolue ?', 'Is the fault fixed?')}</legend>
      <div className="mt-2 flex gap-3">
        {[{ nom: t('Oui', 'Yes'), valeur: true }, { nom: t('Non', 'No'), valeur: false }].map(({ nom, valeur }) => (
          <label key={nom} className="flex min-h-12 flex-1 items-center justify-center gap-3 rounded-lg border border-contour bg-feuille font-semibold has-checked:border-relais has-checked:bg-relais-clair">
            <input type="radio" name="resolu" className="size-5 accent-relais" checked={resolu === valeur} onChange={() => changer(valeur)} />
            {nom}
          </label>
        ))}
      </div>
    </fieldset>
  )
}

function Devis({ objet, changer }: { objet: string | null; changer: (objet: string | null) => void }) {
  if (objet === null) return <button type="button" className="lien min-h-11" onClick={() => changer('')}>{t('Ajouter une demande de devis', 'Add a quote request')}</button>
  return (
    <div>
      <label className="block font-semibold">
        {t('Demande de devis', 'Quote request')}
        <input className="champ mt-2 block font-normal" placeholder={t('Ce que le client demande', 'What the customer wants')} value={objet} onChange={(e) => changer(e.target.value)} />
      </label>
      <button type="button" className="lien min-h-11" onClick={() => changer(null)}>{t('Pas de devis', 'No quote')}</button>
    </div>
  )
}
