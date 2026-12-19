import { useState } from 'react'
import { api, type LigneFacture } from './api.ts'
import { useLecture } from './donnees.ts'
import { enEuros, enNombre } from './libelles.ts'
import { Alerte } from './ui.tsx'

type Variante = { formule: string | null; nom: string; actuelle: boolean; total_ht: number; lignes: LigneFacture[] }

/** La même intervention sous chaque contrat possible du client : l'API recalcule, rien n'est enregistré. */
export function AutreContrat({ id }: { id: string }) {
  const { donnees, erreur } = useLecture<{ variantes: Variante[] }>(api.cheminDossier(id) + '/simulation')
  const [choisie, setChoisie] = useState<string | null>(null)
  if (erreur) return <div className="mt-6"><Alerte>{erreur.message}</Alerte></div>
  const reelle = donnees?.variantes.find((v) => v.actuelle)
  const variante = donnees?.variantes.find((v) => v.nom === choisie) ?? reelle
  if (!donnees || !reelle || !variante || variante.lignes.length === 0) return null
  return (
    <section className="mt-6 border-t border-filet bg-papier p-3 sm:p-5" aria-labelledby="autre-contrat">
      <h3 id="autre-contrat" className="titre-section">Et avec un autre contrat ?</h3>
      <p className="note mt-2">La même intervention, recalculée par les mêmes règles. Simulation : rien n'est enregistré.</p>
      <div role="group" aria-label="Contrat simulé" className="mt-4 grid gap-2 sm:grid-cols-2 [&>button]:px-3 [&>button]:text-balance">
        {donnees.variantes.map((v) => (
          <button key={v.nom} type="button" aria-pressed={v === variante} className={v === variante ? 'bouton-plein' : 'bouton-clair'} onClick={() => setChoisie(v.nom)}>
            {v.nom}{v.actuelle && ' (ce dossier)'}
          </button>
        ))}
      </div>
      <ul aria-label="Lignes simulées" className="mt-4 divide-y divide-filet border-y border-filet">
        {variante.lignes.map((ligne, rang) => {
          const avant = reelle.lignes[rang]?.montant
          return (
            <li key={ligne.id} className="grid min-w-0 gap-x-3 gap-y-1 py-3 sm:grid-cols-[minmax(0,1fr)_auto]">
              <div className="min-w-0 flex-1">
                <p className="font-semibold">{ligne.libelle}</p>
                <p className="text-sm text-gris tabular-nums">{enNombre(ligne.quantite)} × {enEuros(ligne.prix_unitaire)}</p>
                <p className="text-sm wrap-anywhere text-gris">{ligne.regle.source}</p>
              </div>
              <p className="text-right text-lg font-bold whitespace-nowrap">
                {enEuros(ligne.montant)}
                {avant !== undefined && avant !== ligne.montant && <span className="block text-sm font-normal text-gris">ce dossier : {enEuros(avant)}</span>}
              </p>
            </li>
          )
        })}
      </ul>
      <p aria-live="polite" className="solde flex flex-wrap items-baseline justify-between gap-x-4 gap-y-2 py-4">
        <span>{variante.nom}{variante.total_ht === 0 && ' : rien à facturer'}</span>
        <span className="chiffre ml-auto whitespace-nowrap">{enEuros(variante.total_ht)} <span className="text-base font-normal">HT</span></span>
      </p>
    </section>
  )
}
