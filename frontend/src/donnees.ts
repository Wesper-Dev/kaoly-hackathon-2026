import { useCallback, useEffect, useRef, useState } from 'react'
import { api, ErreurApi } from './api.ts'

type Etat<T> = { donnees: T | null; erreur: ErreurApi | null }

/** Lit une route, puis la relit toutes les `periode` ms. L'écran ne change que si la réponse change. */
export function useLecture<T>(chemin: string | null, periode?: number) {
  const [etat, setEtat] = useState<Etat<T>>({ donnees: null, erreur: null })
  const version = useRef(0)

  useEffect(() => {
    if (chemin === null) return
    let minuteur: ReturnType<typeof setTimeout>
    let actif = true
    let derniere = ''
    setEtat({ donnees: null, erreur: null })

    async function lire(adresse: string) {
      const depart = version.current
      try {
        const donnees = await api.lire<T>(adresse)
        const brut = JSON.stringify(donnees)
        if (actif && depart === version.current) {
          const inchangee = brut === derniere
          derniere = brut
          setEtat((avant) => (inchangee && !avant.erreur ? avant : { donnees, erreur: null }))
        }
      } catch (erreur) {
        if (actif) setEtat((avant) => ({ ...avant, erreur: erreur as ErreurApi }))
      }
      if (actif && periode) minuteur = setTimeout(lire, periode, adresse)
    }
    lire(chemin)
    return () => {
      actif = false
      clearTimeout(minuteur)
    }
  }, [chemin, periode])

  /** Affiche la réponse d'une écriture et ignore une lecture partie avant elle. */
  const remplacer = useCallback((donnees: T) => {
    version.current++
    setEtat({ donnees, erreur: null })
  }, [])

  return { ...etat, remplacer }
}

export function useEnvoi() {
  const [enCours, setEnCours] = useState(false)
  const [erreur, setErreur] = useState<string | null>(null)

  async function envoyer(action: () => Promise<void>) {
    setEnCours(true)
    setErreur(null)
    try {
      await action()
    } catch (e) {
      setErreur((e as Error).message)
    } finally {
      setEnCours(false)
    }
  }
  return { enCours, erreur, envoyer }
}

export function useRetarde<T>(valeur: T, delai: number): T {
  const [retardee, setRetardee] = useState(valeur)
  useEffect(() => {
    const minuteur = setTimeout(setRetardee, delai, valeur)
    return () => clearTimeout(minuteur)
  }, [valeur, delai])
  return retardee
}
