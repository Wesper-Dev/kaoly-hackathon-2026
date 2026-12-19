import { api, type Ticket } from './api.ts'
import { t } from './langue.ts'
import { enNombre } from './libelles.ts'

type Lecture = { texte: string; secondes: number }
type EtatPiece = 'posee' | 'a-commander'
type Passage = { debut: number; fin: number; etat: EtatPiece }

/** Le texte envoyé et le temps mesuré dans le navigateur, retrouvés à partir du ticket reçu. */
const lectures = new WeakMap<Ticket, Lecture>()
const comprendre = api.comprendre
api.comprendre = async (texte, id) => {
  const depart = performance.now()
  const ticket = await comprendre(texte, id)
  lectures.set(ticket, { texte, secondes: (performance.now() - depart) / 1000 })
  return ticket
}

const COULEURS: Record<EtatPiece, string> = {
  posee: 'bg-posee border-b-2 border-relais',
  'a-commander': 'bg-commande border-b-2 border-dotted border-encre',
}

/** `recu` : le ticket tel que lu. `ticket` : sa version relue, dont les couleurs suivent les corrections. */
export function LectureSurlignee({ recu, ticket }: { recu: Ticket; ticket: Ticket }) {
  const lecture = lectures.get(recu)
  if (!lecture) return null
  return (
    <section aria-labelledby="texte-lu" className="feuille space-y-3 border-t-relais">
      <h3 id="texte-lu" className="font-semibold">{recu.mode === 'ia' ? t("Ce que l'IA a lu", 'What the AI read') : t('Ce que Relais a lu', 'What Relais read')}</h3>
      <p className="text-lg leading-relaxed whitespace-pre-wrap">{surligner(lecture.texte, reperer(lecture.texte, ticket))}</p>
      <p className="note flex flex-wrap gap-x-4 gap-y-1 border-t border-filet pt-3">
        <span><span aria-hidden="true" className={'mr-1.5 inline-block size-3 rounded-sm ' + COULEURS.posee} />{t('Pièce posée', 'Part fitted')}</span>
        <span><span aria-hidden="true" className={'mr-1.5 inline-block size-3 rounded-sm ' + COULEURS['a-commander']} />{t('À commander', 'To order')}</span>
        <span>{recu.mode === 'ia' ? t("Lu par l'IA", 'Read by AI') : t('Lu en mode secours, sans IA,', 'Read in backup mode, without AI,')} {t('en', 'in')} {enSecondes(lecture.secondes)}</span>
      </p>
    </section>
  )
}

const enSecondes = (secondes: number) => (secondes < 0.1 ? t('moins de 0,1 s', 'under 0.1 s') : enNombre(Math.round(secondes * 10) / 10) + ' s')

/** Même longueur que l'original, comme `sans_accents` côté serveur : les positions restent justes. */
const simplifier = (texte: string) =>
  texte.split('').map((c) => c.normalize('NFD')[0].toLowerCase()[0]).join('').replaceAll('’', "'")

/** Un extrait vide, introuvable ou déjà couvert par un autre n'est pas surligné. */
function reperer(texte: string, { pieces, pieces_a_commander }: Ticket): Passage[] {
  const simple = simplifier(texte)
  const passages: Passage[] = []
  const ajouter = (extrait: string, etat: EtatPiece) => {
    const cherche = simplifier(extrait.trim())
    if (!cherche) return
    for (let debut = simple.indexOf(cherche); debut >= 0; debut = simple.indexOf(cherche, debut + 1)) {
      const fin = debut + cherche.length
      if (passages.every((p) => fin <= p.debut || p.fin <= debut)) {
        passages.push({ debut, fin, etat })
        return
      }
    }
  }
  pieces.forEach((p) => ajouter(p.extrait, 'posee'))
  pieces_a_commander.forEach((p) => ajouter(p.extrait, 'a-commander'))
  return passages.sort((a, b) => a.debut - b.debut)
}

function surligner(texte: string, passages: Passage[]) {
  return (
    <>
      {passages.map(({ debut, fin, etat }, i) => (
        <span key={debut}>
          {texte.slice(passages[i - 1]?.fin ?? 0, debut)}
          <mark data-etat={etat} title={etat === 'posee' ? t('Pièce posée', 'Part fitted') : t('À commander', 'To order')} className={'rounded px-0.5 text-encre ' + COULEURS[etat]}>{texte.slice(debut, fin)}</mark>
        </span>
      ))}
      {texte.slice(passages.at(-1)?.fin ?? 0)}
    </>
  )
}
