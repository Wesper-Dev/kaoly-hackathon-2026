import { useState } from 'react'
import { t } from './langue.ts'

export function LienACopier({ nom, adresse }: { nom: string; adresse: string }) {
  const [resultat, setResultat] = useState('')

  async function copier() {
    try {
      await navigator.clipboard.writeText(adresse)
      setResultat(t('Copié.', 'Copied.'))
    } catch {
      setResultat(t("Le navigateur refuse la copie : sélectionne l'adresse.", 'Your browser blocked the copy: select the address instead.'))
    }
  }

  return (
    <div className="mt-3">
      <div className="flex gap-2">
        <input aria-label={nom} readOnly className="champ min-w-0" value={adresse} onFocus={(e) => e.target.select()} />
        <button type="button" className="bouton-clair shrink-0" onClick={copier}>{t('Copier', 'Copy')}</button>
      </div>
      <p role="status" className="mt-1 text-sm text-gris">{resultat}</p>
      <a className="lien inline-flex min-h-11 items-center" href={adresse} target="_blank" rel="noreferrer">{t('Ouvrir le lien', 'Open link')}</a>
    </div>
  )
}
