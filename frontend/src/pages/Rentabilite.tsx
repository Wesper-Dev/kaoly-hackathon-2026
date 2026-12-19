import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, type Preuve, type Sante } from '../api.ts'
import { useLecture } from '../donnees.ts'
import { enEuros, enMois, enNombre, enPourcent, libelle } from '../libelles.ts'
import { Alerte, Chargement, EtatVide, Titre } from '../ui.tsx'

/** Prix HT par agence et par mois : des hypothèses à tester (docs/CONTRAT.md). */
const PRIX = { Essential: 299, Premium: 490 }
/** L'API renvoie aussi l'agence demandée, absente du type partagé. */
type PreuveAgence = Preuve & { agence: string }
type Offre = keyof typeof PRIX
const OFFRES = Object.keys(PRIX) as Offre[]
const AGENCES = ['lyon', 'idf']
const ENSEMBLE = 'ensemble'
/** Comme la page Preuve : un mois est clos six semaines après sa fin. */
const CLOTURE_JOURS = 42
const MOIS_PROPOSES = 12
const MOIS_PAR_DEFAUT = '2026-04'
/** Position de départ du curseur : un choix, pas une mesure. */
const PART_DE_DEPART = 70

function moisClos(dateBase: string): string[] {
  const limite = new Date(dateBase.slice(0, 10) + 'T00:00:00Z')
  limite.setUTCDate(limite.getUTCDate() - CLOTURE_JOURS)
  return Array.from({ length: MOIS_PROPOSES }, (_, i) =>
    new Date(Date.UTC(limite.getUTCFullYear(), limite.getUTCMonth() - 1 - i, 1)).toISOString().slice(0, 7))
}

export function PageRentabilite() {
  const [parametres, setParametres] = useSearchParams()
  const { donnees: sante, erreur: erreurSante } = useLecture<Sante>('/sante')
  const mois = parametres.get('mois') ?? MOIS_PAR_DEFAUT
  const agence = parametres.get('agence') ?? ENSEMBLE
  const choisies = agence === ENSEMBLE ? AGENCES : [agence]
  const premiere = useLecture<PreuveAgence>(api.cheminPreuve(choisies[0], mois))
  const seconde = useLecture<PreuveAgence>(choisies[1] ? api.cheminPreuve(choisies[1], mois) : null)
  const erreur = premiere.erreur ?? seconde.erreur
  const preuves = [premiere.donnees, seconde.donnees].filter((preuve) => preuve !== null)
  const pretes = preuves.length === choisies.length
  const vide = preuves.every((preuve) => preuve.total === 0)
  const proposes = [...new Set([mois, ...(sante ? moisClos(sante.date_base) : [])])].sort().reverse()
  const echec = erreur ?? erreurSante
  return (
    <>
      <Titre aide="L'abonnement serait-il couvert ? Cette simulation utilise un mois passé. L'essai porte sur les nouveaux dossiers.">
        À vérifier pendant l'essai
      </Titre>
      <div className="filtres">
        <label className="filtre">
          Agence
          <select className="champ md:w-auto" value={agence} onChange={(e) => setParametres({ agence: e.target.value, mois })}>
            <option value={ENSEMBLE}>Les deux agences</option>
            {AGENCES.map((a) => <option key={a} value={a}>{libelle(a)}</option>)}
          </select>
        </label>
        <label className="filtre">
          Mois
          <select className="champ md:w-auto" value={mois} onChange={(e) => setParametres({ agence, mois: e.target.value })}>
            {proposes.map((m) => <option key={m} value={m}>{enMois(m)}</option>)}
          </select>
        </label>
      </div>
      <div className="mt-6">
        {echec && <Alerte>{echec.message}</Alerte>}
        {!pretes && !erreur && <Chargement quoi="du mois recalculé" />}
        {pretes && vide && <EtatVide>Aucune intervention terminée ce mois-là.</EtatVide>}
        {pretes && !vide && <Calcul preuves={preuves} />}
      </div>
    </>
  )
}

const somme = (preuves: Preuve[], valeur: (preuve: Preuve) => number) => preuves.reduce((total, preuve) => total + valeur(preuve), 0)

function Calcul({ preuves }: { preuves: PreuveAgence[] }) {
  const [pourcentage, setPourcentage] = useState(PART_DE_DEPART)
  const [supposees, setSupposees] = useState(false)
  const [offre, setOffre] = useState<Offre>('Essential')
  const part = pourcentage / 100
  const ecartsDe = ({ euros }: Preuve) => euros.oublie_quantite_ecrite + (supposees ? euros.oublie_quantite_supposee : 0)
  const netDe = (preuve: Preuve) => part * ecartsDe(preuve) - preuve.euros.a_tort - PRIX[offre]
  const ecarts = somme(preuves, ecartsDe)
  const net = somme(preuves, netDe)
  const a_tort = somme(preuves, (p) => p.a_tort)
  const a_revoir = somme(preuves, (p) => p.a_revoir)
  const controles = somme(preuves, (p) => p.hors_contrat.montant)
  return (
    <div className="grid grid-cols-1 items-start gap-4 md:grid-cols-2 md:gap-6">
      <section aria-labelledby="hypotheses" className="feuille space-y-4 md:space-y-6">
        <h2 id="hypotheses" className="titre-section">Tes hypothèses</h2>
        <label className="block font-semibold">
          Part des écarts que tu penses encaisser : <span className="inline-block text-lg font-bold whitespace-nowrap text-relais">{enPourcent(part)}</span>
          <input type="range" min={0} max={100} step={5} value={pourcentage} onChange={(e) => setPourcentage(Number(e.target.value))} className="mt-1 block h-cible w-full cursor-pointer accent-relais" />
        </label>
        <label className="flex min-h-cible items-start gap-3 border-y border-filet py-4 font-semibold">
          <input type="checkbox" className="size-6 shrink-0 accent-relais" checked={supposees} onChange={(e) => setSupposees(e.target.checked)} />
          <span>Inclure les pièces à quantité supposée <span className="note mt-1 block font-normal">{enEuros(somme(preuves, (p) => p.euros.oublie_quantite_supposee))} en comptant une unité quand la quantité manque</span></span>
        </label>
        <fieldset>
          <legend className="font-semibold">Formule, prix à tester</legend>
          <div className="mt-2 grid gap-2 lg:grid-cols-2">
            {OFFRES.map((nom) => (
              <label key={nom} className="flex min-h-12 items-center gap-3 rounded-lg border border-contour bg-feuille p-3 font-semibold has-checked:border-relais has-checked:bg-relais-clair">
                <input type="radio" name="offre" className="size-5 shrink-0 accent-relais" checked={offre === nom} onChange={() => setOffre(nom)} />
                <span>{nom} <span className="note mt-1 block font-normal">{enNombre(PRIX[nom])} € HT par agence et par mois</span></span>
              </label>
            ))}
          </div>
          {offre === 'Essential' && <p className="mt-2 text-sm text-gris">Essential ne comprend pas l'audit des mois passés : le calcul suppose des écarts semblables sur les nouveaux dossiers.</p>}
        </fieldset>
      </section>
      <section aria-labelledby="gain" className="feuille @container">
        <h2 id="gain" className="titre-section">Résultat mensuel estimé après abonnement</h2>
        <p role="status" aria-labelledby="gain" className={'total solde mt-2 pb-4 text-[length:min(var(--text-total),14cqi)] whitespace-nowrap ' + (net < 0 ? 'text-refus' : 'text-relais')}>{enEuros(net)}</p>
        <p className="mt-2 text-gris">{net < 0 ? "Résultat négatif : avec ces hypothèses, Relais ne se paie pas ce mois-là." : "Potentiel, à vérifier : aucune de ces sommes n'est encaissée."}</p>
        {preuves.length > 1 && (
          <p aria-label="Détail par agence" className="mt-4 flex flex-wrap justify-between gap-x-4 gap-y-1 font-semibold">
            {preuves.map((p) => <span key={p.agence}>{libelle(p.agence)} : <span className="whitespace-nowrap text-encre">{enEuros(netDe(p))}</span></span>)}
          </p>
        )}
        <dl className="mt-4 divide-y divide-filet border-y border-filet">
          <Poste nom="Écarts potentiels retenus" montant={ecarts} />
          <Poste nom={'Encaissement estimé, ' + enPourcent(part)} montant={part * ecarts} />
          <Poste nom={`Trop-perçus possibles à rembourser, en entier (${enNombre(a_tort)} ${a_tort > 1 ? 'bons' : 'bon'})`} montant={0 - somme(preuves, (p) => p.euros.a_tort)} />
          <Poste nom={'Abonnement ' + offre + (preuves.length > 1 ? `, ${preuves.length} agences` : '')} montant={-PRIX[offre] * preuves.length} />
        </dl>
        <ul className="mt-4 list-disc space-y-1 pl-5 text-sm text-gris">
          <li>Montants HT. Le temps de contrôle n'est pas déduit.</li>
          {a_revoir > 0 && <li>{enNombre(a_revoir)} {a_revoir > 1 ? 'bons à revoir ne sont pas comptés' : "bon à revoir n'est pas compté"}.</li>}
          {controles > 0 && <li>Les écarts comprennent {enEuros(controles)} de contrôles d'étanchéité, hors de notre offre.</li>}
        </ul>
      </section>
    </div>
  )
}

function Poste({ nom, montant }: { nom: string; montant: number }) {
  return (
    <div className="flex items-baseline justify-between gap-3 py-3 text-note lg:text-corps">
      <dt>{nom}</dt>
      <dd className="font-semibold whitespace-nowrap tabular-nums">{enEuros(montant)}</dd>
    </div>
  )
}
