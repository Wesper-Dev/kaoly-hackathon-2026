import { useId } from 'react'
import { t } from './langue.ts'
import './pop-art.css'

const bleu = 'var(--pop-bleu)'
const rouge = 'var(--pop-rouge)'
const jaune = 'var(--pop-jaune)'

/** Deux points par maille, décalés d'une demi-période comme sur une planche imprimée. */
function Points({ id, couleur, rayon }: { id: string; couleur: string; rayon: number }) {
  return (
    <pattern id={id} width="6" height="6" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r={rayon} fill={couleur} />
      <circle cx="4.5" cy="4.5" r={rayon} fill={couleur} />
    </pattern>
  )
}

export function Trame() {
  const id = useId()
  return (
    <svg className="relais-trame" aria-hidden="true" focusable="false">
      <defs><Points id={id} couleur={bleu} rayon={0.9} /></defs>
      <rect width="100%" height="12" fill={'url(#' + id + ')'} />
      <path d="M0 0H43L37 12H0Z" fill={bleu} />
      <path d="M43 0H75L69 12H37Z" fill={jaune} />
      <path d="M75 0H91L85 12H69Z" fill={rouge} />
    </svg>
  )
}

export function BandeDessinee() {
  return (
    <div
      className="relais-bd"
      role="img"
      aria-label={t('Le technicien devant la vitrine : « J’ai changé le compresseur ! » La facture part. La comptable s’étonne : « Facturé : 86 € ?! » Le dirigeant avec Relais : « La pièce est sur le bon. On vérifie avant l’envoi. »', 'The technician by the display case: “I replaced the compressor!” The invoice goes out. The accountant is surprised: “Invoiced: €86?!” The owner, with Relais: “The part’s on the job sheet. Let’s check it first.”')}
    >
      <div className="relais-case reparation" aria-hidden="true">
        <img src="/pop/02-repair.webp" width="756" height="502" alt="" />
        <p className="bulle">{t("J'ai changé le ", 'I replaced the ')}<br />{t('compresseur !', 'compressor!')}</p>
      </div>
      <div className="relais-case surprise" aria-hidden="true">
        <img src="/pop/03-invoice-surprise.webp" width="756" height="502" alt="" />
        <span className="bang">{t('ZIP !', 'ZIP!')}</span>
        <p className="bulle">{t('Facturé : ', 'Invoiced: ')}<strong>{t('86 € ?!', '€86?!')}</strong></p>
      </div>
      <div className="relais-case verification" aria-hidden="true">
        <img src="/pop/07-approve.webp" width="756" height="502" alt="" />
        <p className="bulle">{t('La pièce est ', "The part's on ")}<br />{t('sur le bon. ', 'the job sheet. ')}<br />{t('On vérifie ', "Let's check ")}<br />{t("avant l'envoi.", 'it first.')}</p>
      </div>
    </div>
  )
}
