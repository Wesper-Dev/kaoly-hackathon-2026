import { useState } from 'react'
import { api, type PieceCatalogue } from './api.ts'
import { useLecture, useRetarde } from './donnees.ts'
import { t } from './langue.ts'
import { Alerte, Chargement } from './ui.tsx'

type Props = { candidats: PieceCatalogue[]; choisie?: string | null; surChoix: (piece: PieceCatalogue) => void }

export function ChoixPiece({ candidats, choisie, surChoix }: Props) {
  const [texte, setTexte] = useState('')
  const cherche = useRetarde(texte.trim(), 250)

  function choisirAuCatalogue(piece: PieceCatalogue) {
    setTexte('')
    surChoix(piece)
  }

  return (
    <div className="mt-3 space-y-3">
      {candidats.length > 0 && <p className="font-semibold">{t('Laquelle ?', 'Which one?')}</p>}
      <Boutons pieces={candidats} choisie={choisie} surChoix={surChoix} />
      <label className="block font-semibold">
        {candidats.length > 0 ? t('Pas dans la liste ? Cherche dans le catalogue', 'Not listed? Search the catalogue') : t('Cherche dans le catalogue', 'Search the catalogue')}
        <input type="search" className="champ mt-1 font-normal" placeholder={t('Nom ou référence de la pièce', 'Part name or number')} value={texte} onChange={(e) => setTexte(e.target.value)} />
      </label>
      {texte && cherche && <Trouvees texte={cherche} surChoix={choisirAuCatalogue} />}
    </div>
  )
}

function Trouvees({ texte, surChoix }: { texte: string; surChoix: Props['surChoix'] }) {
  const { donnees, erreur } = useLecture<PieceCatalogue[]>(api.cheminCatalogue(texte))
  if (erreur) return <Alerte>{erreur.message}</Alerte>
  if (!donnees) return <Chargement quoi={t('du catalogue', 'the catalogue')} />
  if (donnees.length === 0) return <p className="text-gris">{t('Aucune pièce du catalogue ne correspond.', 'No matching parts in the catalogue.')}</p>
  return <Boutons pieces={donnees} surChoix={surChoix} />
}

function Boutons({ pieces, choisie, surChoix }: { pieces: PieceCatalogue[]; choisie?: string | null; surChoix: Props['surChoix'] }) {
  return (
    <ul className="space-y-2">
      {pieces.map((piece) => (
        <li key={piece.reference}>
          <button type="button" aria-pressed={piece.reference === choisie} className="min-h-16 w-full rounded-lg border border-relais bg-feuille px-4 py-2 text-left hover:bg-relais-clair aria-pressed:border-2 aria-pressed:bg-relais-clair" onClick={() => surChoix(piece)}>
            <span className="block font-semibold text-relais">{piece.libelle}</span>
            <span className="block text-sm text-gris">{piece.reference}</span>
          </button>
        </li>
      ))}
    </ul>
  )
}
