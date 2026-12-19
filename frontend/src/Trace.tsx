import { useState, type ReactNode } from 'react'
import type { Dossier, Evenement, LigneFacture, Piece, Ticket } from './api.ts'
import { t } from './langue.ts'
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
          {t('Qui a décidé du prix ?', 'Who set the price?')}
        </button>
      </h2>
      <p className="note">{t("L'IA lit le texte. Des règles calculent chaque montant. Un humain valide.", 'AI reads the text. Rules calculate every amount. A person approves.')}</p>
      {ouverte && (
        <ol className="col-span-full mt-4 list-inside list-decimal space-y-6 bg-feuille p-4 marker:font-semibold marker:text-relais md:p-6">
          <Etape titre={t('Le texte du technicien', 'The technician’s words')}><Texte ticket={ticket} evenements={dossier.evenements} /></Etape>
          {ticket && <Etape titre={t('La lecture du texte', 'How the text was read')}><Lecture ticket={ticket} /></Etape>}
          <Etape titre={t('Les règles et les montants', 'Rules and amounts')}><Regles lignes={facture.lignes} aCommander={ticket?.pieces_a_commander ?? []} total={facture.total_ht} /></Etape>
          <Etape titre={t('La validation', 'Approval')}><Visa dossier={dossier} /></Etape>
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
        {extraits.map((extrait) => <p key={extrait}>{t(`« ${extrait} »`, `“${extrait}”`)}</p>)}
        <p className="text-sm text-gris">{extraits.length > 0 ? t('Extraits retenus de la dictée. Le texte entier n’est pas conservé.', 'Excerpts kept from the dictation. The full text is not stored.') : t('Aucun extrait de pièce retenu. Le texte entier n’est pas conservé.', 'No part excerpts kept. The full text is not stored.')}</p>
      </>
    )
  }
  const rendu = evenements.filter((e) => e.type === 'intervention').at(-1)
  if (!rendu) return <p className="text-gris">{t('Aucun compte rendu dans ce dossier.', 'No job report in this file.')}</p>
  return (
    <>
      <p>{t(`« ${rendu.texte} »`, `“${rendu.texte}”`)}</p>
      <p className="text-sm break-words text-gris">{[rendu.auteur, enDate(rendu.date), rendu.source].filter(Boolean).join(' · ')}</p>
    </>
  )
}

function Lecture({ ticket }: { ticket: TicketConfirme }) {
  return (
    <>
      <p>{ticket.mode === 'ia' ? t("Lu par l'IA.", 'Read by AI.') : t('Lu par le mode de secours, sans IA.', 'Read in backup mode, without AI.')}{ticket.mode === 'secours' && ticket.motif_secours && <span className="block text-sm text-gris">{ticket.motif_secours}</span>}</p>
      <ul className="space-y-2">
        {ticket.pieces.map((piece, rang) => <PieceLue key={rang} piece={piece} sort={t('posée', 'fitted')} />)}
        {ticket.pieces_a_commander.map((piece, rang) => <PieceLue key={rang} piece={piece} sort={t('à commander', 'to order')} />)}
      </ul>
      <p className="text-sm text-gris">{t('Confirmé par ', 'Confirmed by ')}{ticket.auteur ?? t('le technicien', 'the technician')}{ticket.date && t(`, le ${enDate(ticket.date)}`, ` on ${enDate(ticket.date)}`)}</p>
    </>
  )
}

function PieceLue({ piece, sort }: { piece: Piece; sort: string }) {
  return (
    <li>
      {piece.extrait && t(`« ${piece.extrait} » : `, `“${piece.extrait}”: `)}<strong className="inline-block max-w-full">{piece.reference ?? t('référence non choisie', 'part number not selected')}</strong>, {sort}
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
              <p className="text-sm">{t(
                `${libelle(ligne.correction.champ)} corrigé par ${ligne.correction.auteur} (avant : ${enNombre(ligne.correction.ancienne_valeur)}). Raison : ${ligne.correction.raison}`,
                `${libelle(ligne.correction.champ)} corrected by ${ligne.correction.auteur} (was: ${enNombre(ligne.correction.ancienne_valeur)}). Reason: ${ligne.correction.raison}`,
              )}</p>
            )}
          </Montant>
        ))}
        {aCommander.map((piece, rang) => (
          <Montant key={'commande' + rang} nom={piece.reference ? `${piece.libelle} (${piece.reference})` : piece.libelle} montant={0}>
            <p>{t('À commander, pas encore posée : aucune ligne sur la facture.', 'To order, not fitted yet: no line on the invoice.')}</p>
          </Montant>
        ))}
      </ul>
      <p className="solde pb-3 text-right text-lg font-bold">{t(`Total : ${enEuros(total)} HT`, `Total: ${enEuros(total)} excl. VAT`)}</p>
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
  if (facture?.validee_par) return <p>{t('Validé par ', 'Approved by ')}{facture.validee_par}{facture.validee_le && t(`, le ${enDate(facture.validee_le)}`, ` on ${enDate(facture.validee_le)}`)}</p>
  if (etat === 'facture_a_valider') return <p>{t('En attente de la comptabilité', 'Waiting for accounting')}</p>
  if (facture?.motif) return <p>{t('Pas encore validable : ', 'Not ready for approval: ')}{facture.motif}</p>
  return <p>{t('Aucune validation dans Relais', 'No approval in Relais')}{origine && t(`. Facture d'origine ${origine.numero}, émise avant Relais`, `. Original invoice ${origine.numero}, issued before Relais`)}</p>
}
