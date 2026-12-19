import { useRef, type ChangeEvent } from 'react'
import type { useEnvoi } from './donnees.ts'
import { t } from './langue.ts'
import { Alerte } from './ui.tsx'

const COTE_MAX = 1600
const OCTETS_MAX = 4 * 1024 * 1024
const QUALITES = [0.85, 0.6, 0.4]
/** Au-delà, le réseau est coupé : les boutons ne doivent pas rester bloqués. */
const ATTENTE_MAX_MS = 30_000

type Props = { texte: string; setTexte: (texte: string) => void; inactif: boolean; envoi: ReturnType<typeof useEnvoi> }

/** Le texte lu s'ajoute au compte rendu ; la page tient `envoi` pour bloquer le micro et la suite pendant la lecture. */
export function BoutonPhoto({ texte, setTexte, inactif, envoi }: Props) {
  const champ = useRef<HTMLInputElement>(null)
  const { enCours, erreur, envoyer } = envoi
  // Le texte a pu changer pendant la lecture de la photo.
  const actuel = useRef(texte)
  actuel.current = texte

  function choisir(evenement: ChangeEvent<HTMLInputElement>) {
    const photo = evenement.target.files?.[0]
    evenement.target.value = ''
    if (!photo) return
    envoyer(async () => {
      const lu = await lirePhoto(await reduire(photo))
      setTexte([actuel.current.trim(), lu].filter(Boolean).join('\n'))
    })
  }

  return (
    <div className="space-y-2">
      <input ref={champ} type="file" accept="image/*" capture="environment" aria-label={t('Photo du bon', 'Photo of the job sheet')} hidden onChange={choisir} />
      <button type="button" className="bouton-clair w-full" disabled={enCours || inactif} onClick={() => champ.current?.click()}>
        {t('Photographier le bon', 'Take a photo of the job sheet')}
      </button>
      <p aria-live="polite" className="text-center text-sm text-gris">
        {enCours ? t('Lecture du bon en cours…', 'Reading the job sheet…') : t("Le texte lu par l'IA est à relire. Relais ne garde pas la photo.", "Check the text read by the AI. Relais doesn't keep the photo.")}
      </p>
      {erreur && <Alerte>{erreur}</Alerte>}
    </div>
  )
}

/** JPEG de 1 600 px au plus, à l'endroit ; un HEIC passe si le navigateur sait l'ouvrir ; redessiner l'image retire aussi ses métadonnées, dont la position. */
async function reduire(photo: File): Promise<string> {
  const image = await createImageBitmap(photo, { imageOrientation: 'from-image' }).catch(() => {
    throw new Error(t('Format non lu : prends la photo depuis le bouton.', "Can't read this format: take the photo using the button."))
  })
  const echelle = Math.min(1, COTE_MAX / Math.max(image.width, image.height))
  const toile = document.createElement('canvas')
  toile.width = Math.max(1, Math.round(image.width * echelle))
  toile.height = Math.max(1, Math.round(image.height * echelle))
  const dessin = toile.getContext('2d')!
  dessin.fillStyle = 'white'
  dessin.fillRect(0, 0, toile.width, toile.height)
  dessin.drawImage(image, 0, 0, toile.width, toile.height)
  image.close()
  for (const qualite of QUALITES) {
    const base64 = toile.toDataURL('image/jpeg', qualite).split(',')[1]
    if (base64.length * 0.75 <= OCTETS_MAX) return base64
  }
  throw new Error(t('Photo trop lourde. Reprends-la de plus près.', 'Photo too large. Retake it from closer up.'))
}

async function lirePhoto(image: string): Promise<string> {
  const reponse = await fetch('/api/photo', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ image }),
    signal: AbortSignal.timeout(ATTENTE_MAX_MS),
  }).catch(() => {
    throw new Error(t('Relais ne répond pas. Vérifie la connexion.', "Relais isn't responding. Check your connection."))
  })
  const corps = await reponse.json().catch(() => null)
  if (!reponse.ok) throw new Error(typeof corps?.detail === 'string' ? corps.detail : t(`Relais a rencontré une erreur (${reponse.status}).`, `Relais ran into an error (${reponse.status}).`))
  return corps.texte
}
