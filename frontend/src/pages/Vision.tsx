import { Titre } from '../ui.tsx'

const SUITES = [
  { titre: 'Écrire dans Sellsy, Sage et EBP', texte: 'La facture validée partirait dans le logiciel de chaque agence, sans nouvelle saisie.' },
  { titre: 'Relancer les factures impayées', texte: 'Un responsable par relance, et aucune relance sur une facture contestée.' },
  { titre: 'Suivre les chantiers et les acomptes', texte: 'Le même dossier, du devis signé au solde, avec une prochaine action à chaque étape.' },
  { titre: "Préparer les contrôles d'hiver", texte: 'Proposer les visites avant la panne, à partir des machines et des contrats connus.' },
  { titre: "Lire la photo d'un bon papier", texte: 'Pour les techniciens qui gardent le carnet : une photo, puis la même relecture.' },
  { titre: 'Ouvrir des comptes utilisateurs', texte: 'Remplacer le choix « Je suis » par une vraie connexion, avec des droits par métier.' },
]

export function Vision() {
  return (
    <>
      <Titre aide="Rien de cette page n'existe dans l'application aujourd'hui. C'est l'ordre dans lequel nous la prolongerions.">
        La suite de Relais
      </Titre>
      <ol className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {SUITES.map(({ titre, texte }, rang) => (
          <li key={titre} className="feuille flex flex-col items-start gap-3">
            <div className="flex-1">
              <p aria-hidden="true" className="text-sm font-semibold text-relais">{rang + 1}</p>
              <h2 className="titre-section">{titre}</h2>
              <p className="mt-2 text-gris">{texte}</p>
            </div>
            <span className="pastille bg-alerte-clair text-alerte">Non développé</span>
          </li>
        ))}
      </ol>
    </>
  )
}
