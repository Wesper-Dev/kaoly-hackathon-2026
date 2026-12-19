import { useEffect, useRef, useState } from 'react'
import { t } from './langue.ts'
import { mesurerMicro } from './micro.ts'
import { estAndroid, estChromiumDeBureau, estIOS } from './navigateur.ts'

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
  'not-allowed': t('Le micro est bloqué. Autorise-le dans le navigateur, ou tape ton compte rendu.', 'The mic is blocked. Allow it in your browser, or type your job report.'),
  'service-not-allowed': t('La dictée est désactivée sur cet appareil. Tape ton compte rendu.', 'Dictation is turned off on this device. Type your job report.'),
  'audio-capture': t('Aucun micro trouvé. Tape ton compte rendu.', 'No mic found. Type your job report.'),
  network: t('La dictée a besoin du réseau. Tape ton compte rendu.', 'Dictation needs a connection. Type your job report.'),
}

const assembler = (...morceaux: string[]) => morceaux.map((m) => m.trim()).filter(Boolean).join(' ')

const SON_SANS_TEXTE = t("J'entends du son mais le navigateur ne transcrit pas. Essaie Chrome (Android, ordinateur) ou Safari (iPhone), ou tape ton compte rendu.", "I can hear sound but the browser isn't transcribing it. Try Chrome (Android, computer) or Safari (iPhone), or type your job report.")
const MICRO_MUET = t("Le micro ne capte rien : vérifie le micro choisi et l'autorisation du navigateur.", "The mic isn't picking anything up: check which mic is selected and your browser's permission.")
const MICRO_INACCESSIBLE = t("Le navigateur ne donne pas accès au micro. Vérifie son autorisation, ou tape ton compte rendu.", "The browser can't access the mic. Check its permission, or type your job report.")
const ERREURS_MICRO: Record<string, string> = { NotAllowedError: ERREURS['not-allowed'], NotFoundError: ERREURS['audio-capture'] }

const DELAI_SANS_TEXTE_MS = 6000
const DUREE_VERIFICATION_MS = 3000
const DELAI_ARRET_MS = 1500
const SILENCES_MAX = 3
/** En dessous, c'est le bruit de fond d'un micro ouvert dans une pièce calme. */
const SEUIL_SON = 0.01

type Phase = 'repos' | 'ecoute' | 'verification'
type Ecoute = {
  moteur: Reconnaissance | null
  minuteur?: ReturnType<typeof setTimeout>
  fermerMicro?: () => void
  arretDemande: boolean
  transcrit: boolean
  sonEntendu: boolean
  silences: number
  refus?: string
  diagnostic?: string
}

/** Écrit la parole dans `texte` au fil de l'eau, à la suite de ce qui y est déjà. */
export function useDictee(texte: string, setTexte: (texte: string) => void) {
  const [phase, setPhase] = useState<Phase>('repos')
  const [niveau, setNiveau] = useState<number | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const courante = useRef<Ecoute | null>(null)

  useEffect(() => () => { if (courante.current) liberer(courante.current) }, [])

  function liberer(ecoute: Ecoute) {
    const { moteur } = ecoute
    ecoute.moteur = null
    clearTimeout(ecoute.minuteur)
    moteur?.abort()
    ecoute.fermerMicro?.()
    ecoute.fermerMicro = undefined
  }

  function terminer(ecoute: Ecoute, message: string | null = null) {
    if (courante.current !== ecoute) return
    courante.current = null
    liberer(ecoute)
    setNiveau(null)
    setPhase('repos')
    setErreur(message)
  }

  function ouvrirSession(ecoute: Ecoute, debut: string) {
    if (!Moteur) return
    const moteur = new Moteur()
    let courant = debut
    ecoute.moteur = moteur
    moteur.lang = 'fr-FR'
    moteur.interimResults = true
    // Chrome Android répète les phrases en écoute continue, et iOS la gère mal : sessions courtes.
    moteur.continuous = !estAndroid && !estIOS
    moteur.onresult = ({ results }) => {
      const dit = assembler(...Array.from(results, (r) => r[0].transcript))
      if (ecoute.moteur !== moteur || !dit) return
      ecoute.transcrit = true
      // La fin d'une session qui a donné du texte ne compte pas comme un silence.
      ecoute.silences = -1
      courant = assembler(debut, dit)
      setErreur(null)
      setTexte(courant)
    }
    moteur.onerror = ({ error }) => {
      if (ecoute.moteur !== moteur || error === 'no-speech' || error === 'aborted') return
      terminer(ecoute, ERREURS[error] ?? t("La dictée s'est arrêtée. Tape la suite.", 'Dictation stopped. Type the rest.'))
    }
    moteur.onend = () => {
      if (ecoute.moteur === moteur) enchainer(ecoute, courant)
    }
    try {
      moteur.start()
    } catch {
      terminer(ecoute, t("La dictée n'a pas pu démarrer. Réessaie, ou tape ton compte rendu.", "Dictation couldn't start. Try again, or type your job report."))
    }
  }

  /** Le navigateur coupe après un silence : on reprend, sauf sur iOS, qui exige un nouvel appui. */
  function enchainer(ecoute: Ecoute, texteActuel: string) {
    ecoute.silences++
    if (ecoute.arretDemande) return conclureArret(ecoute)
    if (!estIOS && ecoute.silences < SILENCES_MAX) return ouvrirSession(ecoute, texteActuel)
    if (ecoute.transcrit) return terminer(ecoute)
    void verifierMicro(ecoute)
  }

  const conclureArret = (ecoute: Ecoute) =>
    terminer(ecoute, ecoute.transcrit ? null : ecoute.diagnostic ?? t("Rien n'a été transcrit. Réessaie, ou tape ton compte rendu.", 'Nothing was transcribed. Try again, or type your job report.'))

  async function suivreNiveau(ecoute: Ecoute) {
    try {
      const fermer = await mesurerMicro((mesure) => {
        if (mesure > SEUIL_SON) ecoute.sonEntendu = true
        setNiveau(mesure)
      })
      if (courante.current === ecoute && !ecoute.arretDemande) ecoute.fermerMicro = fermer
      else fermer()
    } catch (refus) {
      const { name } = refus as Error
      ecoute.refus = ERREURS_MICRO[name] ?? MICRO_INACCESSIBLE
      // Un micro occupé ailleurs n'empêche pas forcément la reconnaissance : seul un refus l'arrête.
      if (!ecoute.moteur || (name === 'NotAllowedError' && !ecoute.transcrit)) terminer(ecoute, ecoute.refus)
    }
  }

  function verdict({ refus, sonEntendu }: Ecoute): string {
    if (refus) return refus
    if (!sonEntendu) return MICRO_MUET
    return estChromiumDeBureau ? SON_SANS_TEXTE : `${SON_SANS_TEXTE} ${t("Tu peux aussi réessayer en parlant dès l'appui.", 'You can also try again, talking as soon as you tap.')}`
  }

  /** Reconnaissance coupée, le micro s'écoute seul : on sait alors lequel des deux ne marche pas. */
  async function verifierMicro(ecoute: Ecoute) {
    const { moteur } = ecoute
    ecoute.moteur = null
    moteur?.abort()
    clearTimeout(ecoute.minuteur)
    if (ecoute.sonEntendu) return terminer(ecoute, verdict(ecoute))
    setPhase('verification')
    if (!ecoute.fermerMicro) await suivreNiveau(ecoute)
    if (courante.current === ecoute) ecoute.minuteur = setTimeout(() => terminer(ecoute, verdict(ecoute)), DUREE_VERIFICATION_MS)
  }

  function surveiller(ecoute: Ecoute) {
    ecoute.minuteur = setTimeout(() => {
      if (ecoute.transcrit) return
      if (!estChromiumDeBureau) return void verifierMicro(ecoute)
      ecoute.diagnostic = verdict(ecoute)
      setErreur(ecoute.diagnostic)
      surveiller(ecoute)
    }, DELAI_SANS_TEXTE_MS)
  }

  function demarrer() {
    const ecoute: Ecoute = { moteur: null, arretDemande: false, transcrit: false, sonEntendu: false, silences: 0 }
    courante.current = ecoute
    setErreur(null)
    setPhase('ecoute')
    ouvrirSession(ecoute, texte)
    surveiller(ecoute)
    // Sur téléphone et dans Safari, ouvrir le micro pendant la reconnaissance peut la priver de son.
    if (estChromiumDeBureau) void suivreNiveau(ecoute)
  }

  function arreter() {
    const ecoute = courante.current
    if (!ecoute) return
    ecoute.arretDemande = true
    clearTimeout(ecoute.minuteur)
    if (!ecoute.moteur) return terminer(ecoute)
    ecoute.minuteur = setTimeout(() => conclureArret(ecoute), DELAI_ARRET_MS)
    ecoute.moteur.stop()
  }

  return { phase, niveau, erreur, demarrer, arreter }
}
