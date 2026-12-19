import { useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { useLecture } from '../donnees.ts'
import { enEuros, enJour, enNombre, enPourcent, libelle } from '../libelles.ts'
import { Alerte, Attention, Chargement, EtatVide, Formule, Titre } from '../ui.tsx'

type Total = { nombre: number; montant: number }

type Piece = {
  dossier: string
  agence: string
  client: string
  reference: string
  libelle: string
  machine: string | null
  fabricant: string
  demarche: string
  mise_en_service: string
  fin_garantie: string
  posee_le: string
  limite: string
  jours_restants: number
  montant: number
  texte: string
}

type Garanties = {
  date: string
  regle: { delai_jours: number; forfait: number; source: string }
  reclamables: Total
  douze_mois: { eligibles: number; non_reclamees: Total }
  acceptation: { acceptees: number; tranchees: number; taux: number | null; hors_delai: number; en_attente: number }
  pieces: Piece[]
  /** Pièces écrites dans un compte rendu, jamais saisies : hors des totaux. */
  a_confirmer: Piece[]
}

const URGENT = 7

export function PageGaranties() {
  const { donnees, erreur } = useLecture<Garanties>('/garanties')
  return (
    <>
      <Formule nom="Premium">Suivi des garanties fabricants</Formule>
      <Titre aide="Aucune demande enregistrée pour ces pièces. Le service achats vérifie et envoie le texte préparé par Relais.">
        Quels avoirs demander aux fabricants ?
      </Titre>
      {erreur && <Alerte>{erreur.message}</Alerte>}
      {!donnees && !erreur && <Chargement quoi="des garanties" />}
      {donnees && <Contenu garanties={donnees} />}
    </>
  )
}

function Contenu({ garanties }: { garanties: Garanties }) {
  const { date, regle, reclamables, douze_mois, acceptation, pieces, a_confirmer } = garanties
  return (
    <div className="space-y-8 md:space-y-10">
      <dl className="indicateurs">
        <Chiffre nom="Avoirs potentiels dans les délais" valeur={enEuros(reclamables.montant)}>
          Potentiel sur {enNombre(reclamables.nombre)} pièces, au {enJour(date)}, date des données.
        </Chiffre>
        <Chiffre nom="Sur douze mois, délais dépassés inclus" valeur={enEuros(douze_mois.non_reclamees.montant)}>
          Potentiel sur {enNombre(douze_mois.non_reclamees.nombre)} pièces sans demande, parmi {enNombre(douze_mois.eligibles)} sous
          garantie. Comprend celles dont le délai est passé.
        </Chiffre>
        <Chiffre nom="Taux d'acceptation des demandes déposées à temps" valeur={acceptation.taux === null ? 'non mesurable' : enPourcent(acceptation.taux)}>
          {enNombre(acceptation.acceptees)} demandes acceptées sur {enNombre(acceptation.tranchees)} tranchées, sans
          compter {enNombre(acceptation.hors_delai)} refus pour retard. {enNombre(acceptation.en_attente)} attendent une réponse.
        </Chiffre>
      </dl>

      <section aria-labelledby="a-reclamer">
        <h2 id="a-reclamer" className="titre-section">Par urgence</h2>
        <p className="mt-2 mb-4 max-w-prose text-gris">
          Demande à faire dans les {regle.delai_jours} jours après la pose. Montant HT : prix d'achat et forfait
          de {enEuros(regle.forfait)}. Source : {regle.source}.
        </p>
        {pieces.length === 0
          ? <EtatVide>Aucune pièce à réclamer dans le délai.</EtatVide>
          : <ul aria-labelledby="a-reclamer" className="liste">{pieces.map((piece) => <Ligne key={piece.dossier + piece.reference} piece={piece} />)}</ul>}
      </section>

      {a_confirmer.length > 0 && (
        <Attention>
          <strong>À vérifier, hors des totaux.</strong> Pièces écrites dans un compte rendu mais jamais saisies :
          <ul>
            {a_confirmer.map((piece) => (
              <li key={piece.dossier + piece.reference}>
                <Link to={'/d/' + piece.dossier} className="lien">{piece.dossier}</Link> : {piece.libelle}, {enEuros(piece.montant)}
              </li>
            ))}
          </ul>
        </Attention>
      )}
    </div>
  )
}

function Chiffre({ nom, valeur, children }: { nom: string; valeur: string; children: ReactNode }) {
  return (
    <div className="indicateur">
      <dt>{nom}</dt>
      <dd>{valeur}</dd>
      <dd>{children}</dd>
    </div>
  )
}

function Ligne({ piece }: { piece: Piece }) {
  const { dossier, jours_restants: jours } = piece
  return (
    <li className="px-4 py-3 md:px-6">
      <div className="grid gap-x-6 gap-y-1 md:grid-cols-[minmax(0,1fr)_auto]">
        <div className="min-w-0">
          <p className="font-bold">{piece.libelle}</p>
          <p className="note mt-1">
            {piece.machine} {piece.fabricant}, {piece.client}, {libelle(piece.agence)}
          </p>
          <p className="note mt-1">
            Posée le {enJour(piece.posee_le)}, machine garantie jusqu'au {enJour(piece.fin_garantie)}
          </p>
          <Link to={'/d/' + dossier} className="lien text-note">{dossier}</Link>
        </div>
        <div className="grid grid-cols-[1fr_auto] items-center gap-x-2 gap-y-1 md:block md:space-y-1 md:text-right">
          <p className="text-xl font-bold whitespace-nowrap">{enEuros(piece.montant)}</p>
          <p className={'pastille font-bold ' + (jours <= URGENT ? 'bg-relais-clair text-relais' : 'bg-papier text-gris')}>{enDelai(jours)}</p>
          <p className="note col-span-full">limite le {enJour(piece.limite)}</p>
        </div>
      </div>
      <details className="mt-1">
        <summary className="lien min-h-cible content-center">Préparer la demande</summary>
        <Demande piece={piece} />
      </details>
    </li>
  )
}

function enDelai(jours: number): string {
  if (jours === 0) return 'Dernier jour'
  return jours === 1 ? '1 jour restant' : `${jours} jours restants`
}

function Demande({ piece }: { piece: Piece }) {
  const [resultat, setResultat] = useState('')

  async function copier() {
    try {
      await navigator.clipboard.writeText(piece.texte)
      setResultat('Copié.')
    } catch {
      setResultat('Le navigateur refuse la copie : sélectionne le texte.')
    }
  }

  return (
    <div className="mt-2 space-y-3 bg-papier p-3 md:p-4">
      <p className="note mt-1">{piece.fabricant} : {piece.demarche}. À relire et à compléter avant l'envoi.</p>
      <textarea
        aria-label={'Demande pour ' + piece.dossier} readOnly rows={18} className="champ block py-3"
        value={piece.texte} onFocus={(e) => e.target.select()}
      />
      <div className="flex flex-wrap items-center gap-3">
        <button type="button" className="bouton-clair" onClick={copier}>Copier la demande</button>
        <p role="status" className="note mt-1">{resultat}</p>
      </div>
    </div>
  )
}
