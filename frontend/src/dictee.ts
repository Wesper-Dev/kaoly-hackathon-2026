import { useEffect, useRef, useState } from 'react'

type Resultat = { isFinal: boolean; 0: { transcript: string } }
type Reconnaissance = {
  lang: string
  continuous: boolean
  interimResults: boolean
  onresult: (e: { results: ArrayLike<Resultat> }) => void
  onerror: (e: { error: string }) => void
  onend: () => void
  start: () => void
  stop: () => void
  abort: () => void
}
type FenetreVocale = Window & {
  SpeechRecognition?: new () => Reconnaissance
  webkitSpeechRecognition?: new () => Reconnaissance
}

const { SpeechRecognition, webkitSpeechRecognition } = window as FenetreVocale
const Moteur = SpeechRecognition ?? webkitSpeechRecognition
export const dicteeDisponible = Moteur !== undefined

const ERREURS: Record<string, string> = {
  'not-allowed': 'Le micro est bloqué. Autorise-le dans le navigateur, ou tape ton compte rendu.',
  'service-not-allowed': 'La dictée est désactivée sur cet appareil. Tape ton compte rendu.',
  'audio-capture': 'Aucun micro trouvé. Tape ton compte rendu.',
  network: 'La dictée a besoin du réseau. Tape ton compte rendu.',
}

const assembler = (...morceaux: string[]) => morceaux.map((m) => m.trim()).filter(Boolean).join(' ')

/** Écrit la parole dans `texte` au fil de l'eau, à la suite de ce qui y est déjà. */
export function useDictee(texte: string, setTexte: (texte: string) => void) {
  const [enEcoute, setEnEcoute] = useState(false)
  const [erreur, setErreur] = useState<string | null>(null)
  const session = useRef<Reconnaissance | null>(null)

  useEffect(() => () => session.current?.abort(), [])

  function ouvrirSession(debut: string) {
    if (!Moteur) return
    const ecoute = new Moteur()
    let courant = debut
    ecoute.lang = 'fr-FR'
    ecoute.interimResults = true
    // Chrome Android répète les phrases en écoute continue : on y enchaîne des sessions courtes.
    ecoute.continuous = !/Android/i.test(navigator.userAgent)
    ecoute.onresult = ({ results }) => {
      courant = assembler(debut, ...Array.from(results, (r) => r[0].transcript))
      setTexte(courant)
    }
    ecoute.onerror = ({ error }) => {
      if (error === 'no-speech' || error === 'aborted') return
      setErreur(ERREURS[error] ?? "La dictée s'est arrêtée. Tape la suite.")
      session.current = null
    }
    ecoute.onend = () => {
      // Le navigateur coupe après un silence : on reprend tant que la personne n'a pas appuyé sur Arrêter.
      if (session.current === ecoute) ouvrirSession(courant)
      else setEnEcoute(false)
    }
    session.current = ecoute
    ecoute.start()
  }

  function demarrer() {
    setErreur(null)
    setEnEcoute(true)
    ouvrirSession(texte)
  }

  function arreter() {
    const ecoute = session.current
    session.current = null
    ecoute?.stop()
  }

  return { enEcoute, erreur, demarrer, arreter }
}
