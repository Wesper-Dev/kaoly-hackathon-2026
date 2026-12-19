import { Link } from 'react-router-dom'
import { api, type Agence, type Indicateur, type Indicateurs, type Recurrence } from '../api.ts'
import { Courbe } from '../Courbe.tsx'
import { useLecture } from '../donnees.ts'
import { enEurosRonds, enMois, enMoisCourt, enNombre, enPourcent, libelle } from '../libelles.ts'
import { Alerte, Chargement, Titre } from '../ui.tsx'

const AGENCES: Agence[] = ['idf', 'lyon']
const EXPLIQUES_PAR_LA_PREUVE = ['capture', 'justesse', 'capture_pieces', 'fuite']
const AVEC_COURBE = ['capture_pieces', 'fuite']

const ECRITURES: Record<Indicateur['unite'], (valeur: number) => string> = {
  taux: enPourcent,
  jours: (valeur) => enNombre(valeur) + (valeur > 1 ? ' jours' : ' jour'),
  heures: (valeur) => enNombre(valeur) + ' h',
  euros: enEurosRonds,
}

type Releve = { agence: Agence; mesure: Indicateur }

export function PageDirigeant() {
  const idf = useLecture<Indicateurs>(api.cheminIndicateurs('idf'))
  const lyon = useLecture<Indicateurs>(api.cheminIndicateurs('lyon'))
  const erreur = idf.erreur ?? lyon.erreur
  return (
    <>
      <Titre aide="Six indicateurs, calculés sur les bons et les factures des deux agences.">Où en est Brévane</Titre>
      {erreur && <Alerte>{erreur.message}</Alerte>}
      {!erreur && !(idf.donnees && lyon.donnees) && <Chargement quoi="des indicateurs" />}
      {idf.donnees && lyon.donnees && <Tableau idf={idf.donnees} lyon={lyon.donnees} />}
    </>
  )
}

function Tableau(parAgence: Record<Agence, Indicateurs>) {
  const { debut, fin, indicateurs, recurrence } = parAgence.idf
  // Les tuiles avec courbe, plus hautes, se suivent : les rangées restent pleines.
  const rangees = [...indicateurs].sort((a, b) => Number(AVEC_COURBE.includes(a.cle)) - Number(AVEC_COURBE.includes(b.cle)))
  const incomplets = indicateurs[0].serie.filter((point) => point.partiel).map((point) => enMois(point.mois))
  return (
    <>
      <p className="mb-4 text-gris">
        De {enMois(debut)} à {enMois(fin)}.{incomplets.length > 0 && ` Mois incomplets, car encore en cours de facturation : ${incomplets.join(', ')}.`}
      </p>
      <div className="grid gap-4 md:grid-cols-2">
        {rangees.map(({ cle }) => (
          <Tuile key={cle} releves={AGENCES.map((agence) => ({ agence, mesure: parAgence[agence].indicateurs.find((i) => i.cle === cle)! }))} />
        ))}
      </div>
      <SeReproduit {...recurrence} />
    </>
  )
}

function Tuile({ releves }: { releves: Releve[] }) {
  const { cle, libelle: nom, unite, definition, cible } = releves[0].mesure
  const ecrire = ECRITURES[unite]
  const menePreuve = EXPLIQUES_PAR_LA_PREUVE.includes(cle)
  return (
    <section aria-labelledby={cle} className={'feuille ' + (menePreuve ? 'relative transition-colors hover:border-relais' : '')}>
      <h2 id={cle} className="text-lg font-bold">
        {menePreuve ? <Link to="/preuve" className="after:absolute after:inset-0 after:rounded-xl">{nom} <span aria-hidden="true" className="text-relais">→</span></Link> : nom}
      </h2>
      <dl className="mt-3 grid grid-cols-2 gap-4">
        {releves.map((releve) => <Valeur key={releve.agence} {...releve} ecrire={ecrire} />)}
      </dl>
      <p className="mt-4 font-semibold">Cible proposée : {cible.texte}</p>
      <p className="mt-1 text-sm">{definition}</p>
      <Precisions releves={releves} />
      {AVEC_COURBE.includes(cle) && (
        <div className="relative">
          <Courbe nom={nom} points={assembler(releves)} enTexte={(valeur) => (valeur === null ? 'non mesurable' : ecrire(valeur))} />
        </div>
      )}
    </section>
  )
}

function Valeur({ agence, mesure, ecrire }: Releve & { ecrire: (valeur: number) => string }) {
  const { valeur, numerateur, denominateur, quantite_supposee } = mesure
  return (
    <div>
      <dt className="text-sm text-gris">{libelle(agence)}</dt>
      {valeur === null
        ? <dd className="text-lg leading-snug font-semibold text-gris">non mesurable sur l'historique</dd>
        : <dd className="text-3xl font-bold tracking-tight whitespace-nowrap">{ecrire(valeur)}</dd>}
      {valeur !== null && <dd className="text-sm text-gris">{enNombre(numerateur)} sur {enNombre(denominateur)}</dd>}
      {quantite_supposee !== undefined && <dd className="text-sm text-gris">dont {ecrire(quantite_supposee)} à quantité supposée</dd>}
    </div>
  )
}

/** Les deux agences partagent souvent la même précision : elle n'est alors écrite qu'une fois. */
function Precisions({ releves }: { releves: Releve[] }) {
  const distinctes = new Set(releves.map(({ mesure }) => mesure.precision))
  return releves.slice(0, distinctes.size).map(({ agence, mesure }) => mesure.precision && (
    <p key={agence} className="mt-2 text-xs text-gris">{distinctes.size > 1 && <strong>{libelle(agence)} : </strong>}{mesure.precision}</p>
  ))
}

function assembler([idf, lyon]: Releve[]) {
  return idf.mesure.serie.map(({ mois, partiel, valeur }, rang) => {
    const point = lyon.mesure.serie[rang]
    return { mois, partiel: partiel || point.partiel, idf: valeur, lyon: point.valeur }
  })
}

function SeReproduit({ definition, agences }: Indicateurs['recurrence']) {
  const maximum = Math.max(...AGENCES.flatMap((agence) => agences[agence].serie.map((mois) => mois.montant)))
  return (
    <section aria-labelledby="recurrence" className="mt-12">
      <h2 id="recurrence" className="titre-section">Est-ce que ça se reproduit ?</h2>
      <p className="mt-2 max-w-2xl text-gris">{definition}</p>
      <div className="mt-4 grid gap-4 md:grid-cols-2">
        {AGENCES.map((agence) => <MoisParMois key={agence} agence={agence} maximum={maximum} {...agences[agence]} />)}
      </div>
      <p className="mt-3 max-w-2xl text-sm text-gris">
        Chaque mois ouvre sa Preuve. Elle affiche un total plus grand, car elle compte aussi les quantités supposées et les contrôles d'étanchéité.
      </p>
    </section>
  )
}

/** Les barres des deux agences partagent la même échelle, pour se comparer. */
function MoisParMois({ agence, maximum, nombre, montant, serie }: Recurrence & { agence: Agence; maximum: number }) {
  return (
    <div className="feuille">
      <h3 className="font-semibold">{libelle(agence)}</h3>
      <p className="text-3xl font-bold tracking-tight">{enEurosRonds(montant)}</p>
      <p className="text-sm text-gris">{enNombre(nombre)} écarts potentiels sur les {serie.length} mois clos disponibles</p>
      <ol className="mt-4">
        {serie.map((mois) => (
          <li key={mois.mois}>
            <Link to={`/preuve?agence=${agence}&mois=${mois.mois}`} className="-mx-2 grid min-h-11 grid-cols-[4.5rem_1fr_auto] items-center gap-3 rounded-lg px-2 text-sm hover:bg-relais-clair">
              <span>{enMoisCourt(mois.mois)}</span>
              <span aria-hidden="true" className="h-3"><span className="block h-full rounded-r bg-relais" style={{ width: `${maximum ? (100 * mois.montant) / maximum : 0}%` }} /></span>
              <span className="text-right tabular-nums">{enEurosRonds(mois.montant)} <span className="block text-gris">{enNombre(mois.nombre)} {mois.nombre > 1 ? 'écarts' : 'écart'}</span></span>
            </Link>
          </li>
        ))}
      </ol>
    </div>
  )
}
