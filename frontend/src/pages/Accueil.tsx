import { Link } from 'react-router-dom'
import { api } from '../api.ts'
import { useEnvoi } from '../donnees.ts'
import { Recherche } from '../Recherche.tsx'
import { Alerte, Titre } from '../ui.tsx'

/** Le bon réel retenu pour la démonstration (SPEC.md, § 2, étape 8). */
const BON_DEMO = 'LY25-0646'

export function Accueil() {
  return (
    <>
      <Titre aide="Relais nomme un responsable, prépare la facture et garde la trace de chaque décision.">
        Chaque dossier a quelqu'un qui le tient.
      </Titre>
      <section aria-labelledby="demo" className="mb-12">
        <h2 id="demo" className="text-xl font-bold">Voir la démonstration</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <Moment vers={'/t?dossier=' + BON_DEMO} titre="Dicter un compte rendu">
            Au téléphone, dans la camionnette : parler, relire, confirmer. La facture se prépare seule.
          </Moment>
          <Moment vers={'/d/' + BON_DEMO} titre="Retrouver la pièce absente de la facture">
            Le bon {BON_DEMO}, à Lyon : la facture préparée, règle par règle, face à celle d'origine.
          </Moment>
        </div>
      </section>
      <h2 className="mb-4 text-xl font-bold">Chercher un dossier</h2>
      <Recherche lien={(id) => '/d/' + encodeURIComponent(id)} />
      <RemiseAZero />
    </>
  )
}

function Moment({ vers, titre, children }: { vers: string; titre: string; children: React.ReactNode }) {
  return (
    <Link to={vers} className="feuille block hover:border-relais">
      <span className="lien text-lg">{titre}</span>
      <span className="mt-2 block text-gris">{children}</span>
    </Link>
  )
}

function RemiseAZero() {
  const { enCours, erreur, envoyer } = useEnvoi()
  function remettre() {
    if (!window.confirm('Effacer toutes les saisies de démonstration, y compris celles des autres visiteurs ?')) return
    envoyer(async () => {
      await api.remettreAZero()
      window.location.reload()
    })
  }
  return (
    <div className="mt-6 space-y-3">
      <button type="button" className="lien min-h-11" disabled={enCours} onClick={remettre}>Remettre la démonstration à zéro</button>
      {erreur && <Alerte>{erreur}</Alerte>}
    </div>
  )
}
