import { useState, type PointerEvent } from 'react'
import type { Agence } from './api.ts'
import { t } from './langue.ts'
import { enMois, libelle } from './libelles.ts'

const LARGEUR = 300
const HAUTEUR = 72
const MARGE = 6

const SERIES: { agence: Agence; trait: string; fond: string }[] = [
  { agence: 'idf', trait: 'stroke-serie-idf', fond: 'bg-serie-idf' },
  { agence: 'lyon', trait: 'stroke-serie-lyon', fond: 'bg-serie-lyon' },
]

export type PointMensuel = Record<Agence, number | null> & { mois: string; partiel: boolean }

type Props = { nom: string; points: PointMensuel[]; enTexte: (valeur: number | null) => string }

/** Deux agences sur la même échelle, qui part de zéro. Le mois survolé se lit sous la courbe ; un mois incomplet est en pointillé. */
export function Courbe({ nom, points, enTexte }: Props) {
  const dernierComplet = points.map((point) => point.partiel).lastIndexOf(false)
  const parDefaut = dernierComplet === -1 ? points.length - 1 : dernierComplet
  const [survole, setSurvole] = useState(parDefaut)
  const maximum = Math.max(...points.flatMap(({ idf, lyon }) => [idf ?? 0, lyon ?? 0])) || 1
  const x = (rang: number) => MARGE + (rang * (LARGEUR - 2 * MARGE)) / Math.max(1, points.length - 1)
  const y = (valeur: number) => HAUTEUR - MARGE - (valeur * (HAUTEUR - 2 * MARGE)) / maximum

  /** Un mois non mesuré laisse un trou : le trait ne relie que deux mois voisins mesurés. */
  function trace(agence: Agence, partiel: boolean): string {
    return points.slice(1).map((point, rang) => {
      const [debut, fin] = [points[rang][agence], point[agence]]
      if (debut === null || fin === null || point.partiel !== partiel) return ''
      return `M${x(rang)} ${y(debut)}L${x(rang + 1)} ${y(fin)}`
    }).join('')
  }

  function survoler(e: PointerEvent<SVGSVGElement>) {
    const { left, width } = e.currentTarget.getBoundingClientRect()
    const rang = Math.round(((e.clientX - left) / width) * (points.length - 1))
    setSurvole(Math.min(points.length - 1, Math.max(0, rang)))
  }

  const point = points[survole]
  return (
    <figure className="border-t border-filet pt-4">
      <svg
        role="img" aria-label={t(`${nom}, de ${enMois(points[0].mois)} à ${enMois(points[points.length - 1].mois)}`, `${nom}, ${enMois(points[0].mois)} to ${enMois(points[points.length - 1].mois)}`)}
        viewBox={`0 0 ${LARGEUR} ${HAUTEUR}`} preserveAspectRatio="none" className="h-20 w-full touch-pan-y"
        onPointerMove={survoler} onPointerDown={survoler} onPointerLeave={() => setSurvole(parDefaut)}
      >
        <path d={`M0 ${y(0)}H${LARGEUR}`} className="stroke-filet" vectorEffect="non-scaling-stroke" />
        <path d={`M${x(survole)} 0V${HAUTEUR}`} className="stroke-gris/40" vectorEffect="non-scaling-stroke" />
        {SERIES.map(({ agence, trait }) => (
          <g key={agence} className={trait} fill="none" strokeWidth="2" strokeLinecap="round">
            <path d={trace(agence, false)} vectorEffect="non-scaling-stroke" />
            <path d={trace(agence, true)} strokeDasharray="2 5" vectorEffect="non-scaling-stroke" />
          </g>
        ))}
      </svg>
      <figcaption className="note mt-2 flex flex-wrap gap-x-4 gap-y-1">
        <span className="w-full font-semibold text-encre">{enMois(point.mois)}{point.partiel && t(' (mois incomplet)', ' (incomplete month)')}</span>
        {SERIES.map(({ agence, fond }) => (
          <span key={agence} className="inline-flex items-center gap-2 text-encre last:text-relais">
            <span aria-hidden="true" className={'h-0.5 w-4 ' + fond} />{libelle(agence)} {enTexte(point[agence])}
          </span>
        ))}
      </figcaption>
      <details className="mt-1 text-sm">
        <summary className="lien flex min-h-cible items-center">{t(`Voir les ${points.length} mois`, `View all ${points.length} months`)}</summary>
        <table className="w-full tabular-nums">
          <thead className="text-gris"><tr><th className="text-left font-semibold">{t('Mois', 'Month')}</th>{SERIES.map(({ agence }) => <th key={agence} className="text-right font-semibold last:text-relais">{libelle(agence)}</th>)}</tr></thead>
          <tbody className="divide-y divide-filet border-t border-filet">
            {points.map((p) => (
              <tr key={p.mois}><th scope="row" className="text-left font-normal">{enMois(p.mois)}{p.partiel && t(' (incomplet)', ' (incomplete)')}</th>{SERIES.map(({ agence }) => <td key={agence} className="pl-3 text-right wrap-normal last:text-relais">{enTexte(p[agence])}</td>)}</tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  )
}
