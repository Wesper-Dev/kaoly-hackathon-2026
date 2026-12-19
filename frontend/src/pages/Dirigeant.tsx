import { Link } from 'react-router-dom'
import { api, type Agence, type Indicateur, type Indicateurs, type Recurrence } from '../api.ts'
import { Courbe } from '../Courbe.tsx'
import { useLecture } from '../donnees.ts'
import { langue, t } from '../langue.ts'
import { enEuros, enEurosRonds, enMois, enMoisCourt, enNombre, enPourcent, libelle } from '../libelles.ts'
import { Trame } from '../PopArt.tsx'
import { Alerte, Chargement, Titre } from '../ui.tsx'

const AGENCES: Agence[] = ['idf', 'lyon']
const EXPLIQUES_PAR_LA_PREUVE = ['capture', 'justesse', 'capture_pieces', 'fuite']
const AVEC_COURBE = ['capture_pieces', 'fuite']

const ECRITURES: Record<Indicateur['unite'], (valeur: number) => string> = {
  taux: enPourcent,
  jours: (valeur) => enNombre(valeur) + t(valeur > 1 ? ' jours' : ' jour', valeur === 1 ? ' day' : ' days'),
  heures: (valeur) => enNombre(valeur) + ' h',
  euros: enEurosRonds,
}

type Releve = { agence: Agence; mesure: Indicateur }

type Anglais = { libelle: string; definition: string; cible: string; note: RegExp; precision: (...nombres: number[]) => string }

/** Le serveur écrit en français : la version anglaise se lit ici par code, et reprend les nombres de la note. */
const ANGLAIS: Record<string, Anglais> = {
  capture: {
    libelle: 'Jobs with an invoice', cible: '98% or more',
    definition: 'Share of billable visits that have an invoice.',
    note: /^Passages de moins de six semaines et bons à revoir laissés de côté\.$/,
    precision: () => 'Visits less than six weeks old and job sheets to review are left out.',
  },
  justesse: {
    libelle: 'Invoice accuracy', cible: '98% or more',
    definition: 'Share of invoices that match the amount calculated from the rules, including parts written on the job sheet.',
    note: /^Factures qui citent leur bon, à 1 € près\. .* : (\d+) sur (\d+)\.$/,
    precision: (justes, total) => `Invoices that quote their job sheet, to within €1. Without the parts mentioned only in the job sheet text: ${enNombre(justes)} of ${enNombre(total)}.`,
  },
  capture_pieces: {
    libelle: 'Parts fitted and invoiced', cible: '98% or more',
    definition: 'Share of billable parts fitted that are included in the invoice for the visit.',
    note: /^Déduit du total de la facture, .* Une pièce incluse au contrat ne compte pas\.$/,
    precision: () => 'Inferred from the invoice total, as the export does not include invoice lines. Parts covered by the contract are not counted.',
  },
  delai_facture: {
    libelle: 'Time to invoice', cible: 'same day',
    definition: 'Median time between the visit and its invoice. Counted: invoices issued the same day, out of the total.',
    note: /^Factures qui citent leur bon, passages de plus de six semaines\.$/,
    precision: () => 'Invoices that quote their job sheet, for visits more than six weeks old.',
  },
  delai_devis: {
    libelle: 'Quote request pick-up', cible: 'same day',
    definition: 'Median time before someone picks up the request. Counted: requests picked up the same day, out of the total.',
    note: /^Sur l'historique : non mesurable, .* : (\d+) prises, (\d+) en attente\.$/,
    precision: (prises, attente) => `Not measurable on past data: no export records when a request is picked up. Measured on entries made in Relais: ${enNombre(prises)} picked up, ${enNombre(attente)} waiting.`,
  },
  fuite: {
    libelle: 'Potential gaps to check (excl. VAT)', cible: 'tracked monthly, to be reduced',
    definition: 'Total of potential gaps, excl. VAT: visits without an invoice and parts missing from the total. Counted: job sheets with a gap, out of those classified.',
    note: /^Écarts à vérifier, .* : (-?\d+,\d+) € HT sur (\d+) bons\.$/,
    precision: (montant, bons) => `Gaps to check, not recoverable amounts. Overbilled, not deducted: ${enEuros(montant)} excl. VAT on ${enNombre(bons)} job ${bons === 1 ? 'sheet' : 'sheets'}.`,
  },
}

/** Une note dont le gabarit a changé est masquée en anglais, plutôt qu'affichée en français. */
function traduire(mesure: Indicateur): Indicateur {
  const anglais = ANGLAIS[mesure.cle]
  if (langue !== 'en' || !anglais) return mesure
  const nombres = mesure.precision?.match(anglais.note)?.slice(1).map((texte) => Number(texte.replace(',', '.')))
  return { ...mesure, libelle: anglais.libelle, definition: anglais.definition, cible: { ...mesure.cible, texte: anglais.cible }, precision: nombres ? anglais.precision(...nombres) : null }
}

export function PageDirigeant() {
  const idf = useLecture<Indicateurs>(api.cheminIndicateurs('idf'))
  const lyon = useLecture<Indicateurs>(api.cheminIndicateurs('lyon'))
  const erreur = idf.erreur ?? lyon.erreur
  return (
    <>
      <Trame />
      <Titre aide={t('Six indicateurs, calculés sur les bons et les factures des deux agences.', 'Six metrics, based on job sheets and invoices from both branches.')}>{t('Où vérifier la facturation en priorité ?', 'Where should you check invoicing first?')}</Titre>
      {erreur && <Alerte>{erreur.message}</Alerte>}
      {!erreur && !(idf.donnees && lyon.donnees) && <Chargement quoi={t('des indicateurs', 'metrics')} />}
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
      <p className="note mb-4">
        {t(`De ${enMois(debut)} à ${enMois(fin)}.`, `${enMois(debut)} to ${enMois(fin)}.`)}{incomplets.length > 0 && t(` Mois incomplets, car encore en cours de facturation : ${incomplets.join(', ')}.`, ` Incomplete months, still being invoiced: ${incomplets.join(', ')}.`)}
      </p>
      <div className="grid gap-4 md:grid-cols-2 md:gap-6">
        {rangees.map(({ cle }) => (
          <Tuile key={cle} releves={AGENCES.map((agence) => ({ agence, mesure: traduire(parAgence[agence].indicateurs.find((i) => i.cle === cle)!) }))} />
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
    <section aria-labelledby={cle} className={'feuille flex flex-col ' + (menePreuve ? 'relative transition-colors hover:border-relais' : '')}>
      <h2 id={cle} className="text-corps font-bold">
        {menePreuve ? <Link to="/preuve" className="flex items-center justify-between gap-2 after:absolute after:inset-0 hover:text-relais">{nom} <span aria-hidden="true" className="text-xl leading-none text-relais">→</span></Link> : nom}
      </h2>
      <dl className="@container mt-4 grid grid-cols-2 gap-x-2 border-b border-filet pb-4">
        {releves.map((releve) => <Valeur key={releve.agence} {...releve} ecrire={ecrire} />)}
      </dl>
      <p className="mt-3 font-semibold">{t('Cible proposée : ', 'Suggested target: ')}{cible.texte}</p>
      <p className="mt-1 text-note leading-snug">{definition}</p>
      <Precisions releves={releves} />
      {AVEC_COURBE.includes(cle) && (
        <div className="relative mt-auto pt-4">
          <Courbe nom={nom} points={assembler(releves)} enTexte={(valeur) => (valeur === null ? t('non mesurable', 'not measurable') : ecrire(valeur))} />
        </div>
      )}
    </section>
  )
}

function Valeur({ agence, mesure, ecrire }: Releve & { ecrire: (valeur: number) => string }) {
  const { valeur, numerateur, denominateur, quantite_supposee } = mesure
  return (
    <div className="min-w-0 last:border-l last:border-filet last:pl-3 last:text-relais lg:last:pl-6">
      <dt className="font-semibold">{libelle(agence)}</dt>
      {valeur === null
        ? <dd className="mt-2 max-w-[19ch] text-corps leading-snug font-semibold text-balance">{t("non mesurable sur l'historique", 'not measurable on past data')}</dd>
        : <dd className="chiffre mt-2 text-[length:min(var(--text-chiffre),8.2cqi)] whitespace-nowrap">{ecrire(valeur)}</dd>}
      {valeur !== null && <dd className="note mt-1">{t(`${enNombre(numerateur)} sur ${enNombre(denominateur)}`, `${enNombre(numerateur)} of ${enNombre(denominateur)}`)}</dd>}
      {quantite_supposee !== undefined && <dd className="note mt-1">{t(`dont ${ecrire(quantite_supposee)} à quantité supposée`, `including ${ecrire(quantite_supposee)} with assumed quantities`)}</dd>}
    </div>
  )
}

/** Les deux agences partagent souvent la même précision : elle n'est alors écrite qu'une fois. */
function Precisions({ releves }: { releves: Releve[] }) {
  const distinctes = new Set(releves.map(({ mesure }) => mesure.precision))
  return releves.slice(0, distinctes.size).map(({ agence, mesure }) => mesure.precision && (
    <p key={agence} className="note mt-2">{distinctes.size > 1 && <strong>{libelle(agence)}{t(' : ', ': ')}</strong>}{mesure.precision}</p>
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
    <section aria-labelledby="recurrence" className="mt-10">
      <h2 id="recurrence" className="titre-section">{t('Est-ce que ça se reproduit ?', 'Does it keep happening?')}</h2>
      <p className="mt-2 max-w-prose text-gris">{t(definition, 'Potential gaps for each closed month, within the scope of our offer, excluding assumed quantities.')}</p>
      <div className="mt-4 grid gap-4 md:grid-cols-2 md:gap-6">
        {AGENCES.map((agence) => <MoisParMois key={agence} agence={agence} maximum={maximum} {...agences[agence]} />)}
      </div>
      <p className="note mt-4 max-w-prose">
        {t("Chaque mois ouvre sa Preuve. Elle affiche un total plus grand, car elle compte aussi les quantités supposées et les contrôles d'étanchéité.", 'Each month opens its Proof page. The total there is higher because it also includes assumed quantities and leak checks.')}
      </p>
    </section>
  )
}

/** Les barres des deux agences partagent la même échelle, pour se comparer. */
function MoisParMois({ agence, maximum, nombre, montant, serie }: Recurrence & { agence: Agence; maximum: number }) {
  return (
    <div className="feuille last:text-relais">
      <h3 className="font-semibold">{libelle(agence)}</h3>
      <p className="chiffre mt-2">{enEurosRonds(montant)}</p>
      <p className="note mt-1">{t(`${enNombre(nombre)} écarts potentiels sur les ${serie.length} mois clos disponibles`, `${enNombre(nombre)} potential ${nombre === 1 ? 'gap' : 'gaps'} over the ${serie.length} closed months available`)}</p>
      <ol className="mt-4 divide-y divide-filet border-t border-filet">
        {serie.map((mois) => (
          <li key={mois.mois}>
            <Link to={`/preuve?agence=${agence}&mois=${mois.mois}`} className="grid min-h-cible grid-cols-[4rem_1fr_auto] items-center gap-2 py-2 text-note hover:bg-relais-clair">
              <span>{enMoisCourt(mois.mois)}</span>
              <span aria-hidden="true" className="h-2"><span className="block h-full bg-current" style={{ width: `${maximum ? (100 * mois.montant) / maximum : 0}%` }} /></span>
              <span className="text-right font-semibold">{enEurosRonds(mois.montant)} <span className="note block font-normal">{enNombre(mois.nombre)} {t(mois.nombre > 1 ? 'écarts' : 'écart', mois.nombre === 1 ? 'gap' : 'gaps')}</span></span>
            </Link>
          </li>
        ))}
      </ol>
    </div>
  )
}
