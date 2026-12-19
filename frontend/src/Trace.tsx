import { useState, type ReactNode } from 'react'
import type { Dossier, Evenement, LigneFacture, Piece, Ticket } from './api.ts'
import { enDate, enEuros, enNombre, libelle } from './libelles.ts'

/** L'API signe et date le ticket confirmé. */
type TicketConfirme = Ticket & { auteur?: string; date?: string }

/** Le trajet réel du prix, du compte rendu à la validation, avec les seules données déjà chargées du dossier. */
export function Trace({ dossier }: { dossier: Dossier }) {
  const [ouverte, setOuverte] = useState(false)
  const facture = dossier.facture_preparee
  if (!facture || facture.lignes.length === 0) return null
  const ticket: TicketConfirme | null = dossier.ticket
  return (
    <section className="grid min-w-0 grid-cols-1 border-t border-filet pb-1 md:grid-cols-[auto_minmax(0,1fr)] md:items-center md:gap-x-6 md:pt-2" aria-labelledby="trace">
      <h2 id="trace" className="titre-section">
        <button type="button" aria-expanded={ouverte} onClick={() => setOuverte(!ouverte)} className="flex min-h-cible w-full items-center gap-2 text-left text-relais hover:text-relais-fonce">
          <svg aria-hidden="true" viewBox="0 0 12 12" className={'size-3 shrink-0 text-relais transition-transform ' + (ouverte ? 'rotate-90' : '')}><path d="M3 1l6 5-6 5z" fill="currentColor" /></svg>
          Qui a décidé du prix ?
        </button>
      </h2>
      <p className="note">L'IA lit le texte. Des règles calculent chaque montant. Un humain valide.</p>
      {ouverte && (
        <ol className="col-span-full mt-4 list-inside list-decimal space-y-6 bg-feuille p-4 marker:font-semibold marker:text-relais md:p-6">
          <Etape titre="Le texte du technicien"><Texte ticket={ticket} evenements={dossier.evenements} /></Etape>
          {ticket && <Etape titre="La lecture du texte"><Lecture ticket={ticket} /></Etape>}
          <Etape titre="Les règles et les montants"><Regles lignes={facture.lignes} aCommander={ticket?.pieces_a_commander ?? []} total={facture.total_ht} /></Etape>
          <Etape titre="La validation"><Visa dossier={dossier} /></Etape>
        </ol>
      )}
    </section>
  )
}

function Etape({ titre, children }: { titre: string; children: ReactNode }) {
  return (
    <li>
      <h3 className="inline font-semibold">{titre}</h3>
      <div className="mt-2 space-y-2 border-l-2 border-filet pl-4">{children}</div>
    </li>
  )
}

/** Après une dictée, l'API garde les extraits retenus, pas le texte entier : on ne montre qu'eux, et on le dit. */
function Texte({ ticket, evenements }: { ticket: TicketConfirme | null; evenements: Evenement[] }) {
  if (ticket) {
    const extraits = [...new Set([...ticket.pieces, ...ticket.pieces_a_commander].map((piece) => piece.extrait).filter(Boolean))]
    return (
      <>
        {extraits.map((extrait) => <p key={extrait}>« {extrait} »</p>)}
        <p className="text-sm text-gris">{extraits.length > 0 ? 'Extraits retenus de la dictée. Le texte entier n’est pas conservé.' : 'Aucun extrait de pièce retenu. Le texte entier n’est pas conservé.'}</p>
      </>
    )
  }
  const rendu = evenements.filter((e) => e.type === 'intervention').at(-1)
  if (!rendu) return <p className="text-gris">Aucun compte rendu dans ce dossier.</p>
  return (
    <>
      <p>« {rendu.texte} »</p>
      <p className="text-sm break-words text-gris">{[rendu.auteur, enDate(rendu.date), rendu.source].filter(Boolean).join(' · ')}</p>
    </>
  )
}

function Lecture({ ticket }: { ticket: TicketConfirme }) {
  return (
    <>
      <p>{ticket.mode === 'ia' ? "Lu par l'IA." : 'Lu par le mode de secours, sans IA.'}{ticket.mode === 'secours' && ticket.motif_secours && <span className="block text-sm text-gris">{ticket.motif_secours}</span>}</p>
      <ul className="space-y-2">
        {ticket.pieces.map((piece, rang) => <PieceLue key={rang} piece={piece} sort="posée" />)}
        {ticket.pieces_a_commander.map((piece, rang) => <PieceLue key={rang} piece={piece} sort="à commander" />)}
      </ul>
      <p className="text-sm text-gris">Confirmé par {ticket.auteur ?? 'le technicien'}{ticket.date && `, le ${enDate(ticket.date)}`}</p>
    </>
  )
}

function PieceLue({ piece, sort }: { piece: Piece; sort: string }) {
  return (
    <li>
      {piece.extrait && <>« {piece.extrait} » : </>}<strong className="inline-block max-w-full">{piece.reference ?? 'référence non choisie'}</strong>, {sort}
    </li>
  )
}

function Regles({ lignes, aCommander, total }: { lignes: LigneFacture[]; aCommander: Piece[]; total: number }) {
  return (
    <>
      <ul className="divide-y divide-filet">
        {lignes.map((ligne) => (
          <Montant key={ligne.id} nom={ligne.libelle} montant={ligne.montant}>
            <p>{ligne.regle.texte}</p>
            <p className="text-sm break-words text-gris">{ligne.regle.source}</p>
            {ligne.correction && (
              <p className="text-sm">{libelle(ligne.correction.champ)} corrigé par {ligne.correction.auteur} (avant : {enNombre(ligne.correction.ancienne_valeur)}). Raison : {ligne.correction.raison}</p>
            )}
          </Montant>
        ))}
        {aCommander.map((piece, rang) => (
          <Montant key={'commande' + rang} nom={piece.reference ? `${piece.libelle} (${piece.reference})` : piece.libelle} montant={0}>
            <p>À commander, pas encore posée : aucune ligne sur la facture.</p>
          </Montant>
        ))}
      </ul>
      <p className="solde pb-3 text-right text-lg font-bold">Total : {enEuros(total)} HT</p>
    </>
  )
}

function Montant({ nom, montant, children }: { nom: string; montant: number; children: ReactNode }) {
  return (
    <li className="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-x-3 gap-y-1 py-3 first:pt-0 md:flex">
      <div className="contents md:block md:min-w-0 md:flex-1 [&>p:not(:first-child)]:col-span-full"><p className="font-semibold">{nom}</p>{children}</div>
      <p className="col-start-2 row-start-1 shrink-0 text-right font-semibold whitespace-nowrap">{enEuros(montant)}</p>
    </li>
  )
}

function Visa({ dossier: { etat, facture_preparee: facture, facture_historique: origine } }: { dossier: Dossier }) {
  if (facture?.validee_par) return <p>Validé par {facture.validee_par}{facture.validee_le && `, le ${enDate(facture.validee_le)}`}</p>
  if (etat === 'facture_a_valider') return <p>En attente de la comptabilité</p>
  if (facture?.motif) return <p>Pas encore validable : {facture.motif}</p>
  return <p>Aucune validation dans Relais{origine && `. Facture d'origine ${origine.numero}, émise avant Relais`}</p>
}
