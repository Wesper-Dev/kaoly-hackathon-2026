import { useState } from 'react'

export function LienACopier({ nom, adresse }: { nom: string; adresse: string }) {
  const [resultat, setResultat] = useState('')

  async function copier() {
    try {
      await navigator.clipboard.writeText(adresse)
      setResultat('Copié.')
    } catch {
      setResultat("Le navigateur refuse la copie : sélectionne l'adresse.")
    }
  }

  return (
    <div className="mt-3">
      <div className="flex gap-2">
        <input aria-label={nom} readOnly className="champ min-w-0" value={adresse} onFocus={(e) => e.target.select()} />
        <button type="button" className="bouton-clair shrink-0" onClick={copier}>Copier</button>
      </div>
      <p role="status" className="mt-1 text-sm text-gris">{resultat}</p>
      <a className="lien inline-flex min-h-11 items-center" href={adresse} target="_blank" rel="noreferrer">Ouvrir le lien</a>
    </div>
  )
}
