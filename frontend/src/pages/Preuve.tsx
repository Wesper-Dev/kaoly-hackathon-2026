import { Link, useSearchParams } from 'react-router-dom'
import { type ExemplePreuve, type Preuve, type Sante } from '../api.ts'
import { useLecture } from '../donnees.ts'
import { enEuros, enMois, enNombre, enPourcent, libelle } from '../libelles.ts'
import { Alerte, Chargement, Titre } from '../ui.tsx'

/** Au-delà de six semaines, un bon n'est en principe plus facturé (conditions de Brévane) : le mois est clos. */
const CLOTURE_JOURS = 42
const MOIS_PROPOSES = 12

function moisClos(dateBase: string): string[] {
  const limite = new Date(dateBase.slice(0, 10) + 'T00:00:00Z')
  limite.setUTCDate(limite.getUTCDate() - CLOTURE_JOURS)
  return Array.from({ length: MOIS_PROPOSES }, (_, i) =>
    new Date(Date.UTC(limite.getUTCFullYear(), limite.getUTCMonth() - 1 - i, 1)).toISOString().slice(0, 7))
}

export function PagePreuve() {
  const [parametres, setParametres] = useSearchParams()
  const { donnees: sante, erreur } = useLecture<Sante>('/sante')
  const proposes = sante ? moisClos(sante.date_base) : []
  const mois = parametres.get('mois') ?? proposes[0]
  return (
    <>
      <Titre aide="Toutes les interventions terminées du mois sont recalculées, puis comparées aux factures réellement émises.">
        Un mois clos à Lyon, refait en entier
      </Titre>
      {erreur && <Alerte>{erreur.message}</Alerte>}
      {!sante && !erreur && <Chargement quoi="des mois clos" />}
      {sante && (
        <>
          <label className="mb-8 flex flex-wrap items-center gap-3 font-semibold">
            Mois
            <select className="champ w-auto" value={mois} onChange={(e) => setParametres({ mois: e.target.value })}>
              {[...new Set([mois, ...proposes])].sort().reverse().map((m) => <option key={m} value={m}>{enMois(m)}</option>)}
            </select>
          </label>
          <MoisRejoue key={mois} mois={mois} />
        </>
      )}
    </>
  )
}

function MoisRejoue({ mois }: { mois: string }) {
  const { donnees: preuve, erreur } = useLecture<Preuve>('/preuve?' + new URLSearchParams({ agence: 'lyon', mois }))
  if (erreur) return <Alerte>{erreur.message}</Alerte>
  if (!preuve) return <Chargement quoi="du mois recalculé" />
  if (preuve.total === 0) return <p className="text-gris">Aucune intervention terminée ce mois-là.</p>
  return <Resultat preuve={preuve} />
}

const somme = (valeurs: Record<string, number>) => Object.values(valeurs).reduce((a, b) => a + b, 0)

function Resultat({ preuve }: { preuve: Preuve }) {
  const { juste, oublie, a_tort, a_revoir } = preuve
  const tranches = juste + oublie + a_tort
  return (
    <div className="space-y-10">
      <dl className="grid gap-6 md:grid-cols-3">
        <Mesure nom="Couverture" part={tranches} sur={tranches + a_revoir} aide="bons calculés sans revue humaine, sur les bons à facturer" />
        <Mesure nom="Justesse" part={juste} sur={juste + a_tort} aide="factures émises retrouvées à 1 € près, sur celles recalculées" />
        <div className="border-t-4 border-alerte pt-3">
          <dt className="font-semibold">Oublis</dt>
          <dd className="text-5xl font-bold tabular-nums">{enNombre(oublie)}</dd>
          {preuve.euros.oublie !== undefined && <dd className="mt-2 text-gris">{enEuros(preuve.euros.oublie)} HT observés sur le mois</dd>}
        </div>
      </dl>
      <Classement preuve={preuve} />
      <Exemples exemples={preuve.exemples} />
    </div>
  )
}

function Mesure({ nom, part, sur, aide }: { nom: string; part: number; sur: number; aide: string }) {
  return (
    <div className="border-t-4 border-relais pt-3">
      <dt className="font-semibold">{nom}</dt>
      <dd className="text-5xl font-bold tabular-nums">{sur > 0 ? enPourcent(part / sur) : 'Sans objet'}</dd>
      <dd className="mt-2 text-gris">{enNombre(part)} sur {enNombre(sur)} {aide}</dd>
    </div>
  )
}

function Classement({ preuve }: { preuve: Preuve }) {
  const lignes = (['juste', 'oublie', 'a_tort', 'a_revoir'] as const).map((code) => ({ code, bons: preuve[code], euros: preuve.euros[code] }))
  return (
    <section>
      <h2 className="text-xl font-bold">Où sont passés les {enNombre(preuve.total)} bons</h2>
      <table className="mt-3 w-full max-w-2xl tabular-nums">
        <thead className="text-left text-sm text-gris">
          <tr><th className="py-2 font-normal">Classement</th><th className="text-right font-normal">Bons</th><th className="text-right font-normal">Montant HT</th></tr>
        </thead>
        <tbody className="divide-y divide-filet border-y border-filet">
          {lignes.map(({ code, bons, euros }) => (
            <tr key={code}>
              <th scope="row" className="py-3 text-left font-semibold">{libelle(code)}</th>
              <td className="text-right">{enNombre(bons)}</td>
              <td className="text-right">{euros === undefined ? '' : enEuros(euros)}</td>
            </tr>
          ))}
          {Object.entries(preuve.exclus).map(([code, bons]) => (
            <tr key={code} className="text-gris">
              <th scope="row" className="py-3 text-left font-normal">Exclu : {libelle(code).toLowerCase()}</th>
              <td className="text-right">{enNombre(bons)}</td>
              <td />
            </tr>
          ))}
        </tbody>
        <tfoot><tr><th scope="row" className="py-3 text-left">Total classé</th><td className="text-right font-bold">{enNombre(preuve.juste + preuve.oublie + preuve.a_tort + preuve.a_revoir + somme(preuve.exclus))}</td><td /></tr></tfoot>
      </table>
    </section>
  )
}

function Exemples({ exemples }: { exemples: ExemplePreuve[] }) {
  return (
    <section>
      <h2 className="text-xl font-bold">Des bons à vérifier soi-même</h2>
      {exemples.length === 0 && <p className="mt-2 text-gris">Aucun exemple pour ce mois.</p>}
      <ul className="mt-3 divide-y divide-filet border-y border-filet">
        {exemples.map((e) => (
          <li key={e.id} className="grid gap-x-6 gap-y-1 py-4 sm:grid-cols-[9rem_12rem_1fr_auto]">
            <Link className="lien" to={'/d/' + encodeURIComponent(e.id)}>{e.id}</Link>
            <span className="font-semibold">{libelle(e.classement)}</span>
            <span className="text-gris">{e.motif}</span>
            {typeof e.ecart === 'number' && <span className="tabular-nums">écart {enEuros(e.ecart)}</span>}
          </li>
        ))}
      </ul>
    </section>
  )
}
