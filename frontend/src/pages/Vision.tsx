import { Titre } from '../ui.tsx'

const SUITES = [
  { titre: 'Écrire dans Sellsy, Sage et EBP', texte: 'La facture validée partirait dans le logiciel de chaque agence, sans nouvelle saisie.' },
  { titre: 'Relancer les factures impayées', texte: 'Un responsable par relance, et aucune relance sur une facture contestée.' },
  { titre: 'Suivre les chantiers et les acomptes', texte: 'Le même dossier, du devis signé au solde, avec une prochaine action à chaque étape.' },
  { titre: "Préparer les contrôles d'hiver", texte: 'Proposer les visites avant la panne, à partir des machines et des contrats connus.' },
  { titre: "Lire la photo d'un bon papier", texte: 'Pour les techniciens qui gardent le carnet : une photo, puis la même relecture.' },
  { titre: 'Ouvrir des comptes utilisateurs', texte: 'Remplacer le choix « Je suis » par une vraie connexion, avec des droits par métier.' },
]

export function Vision() {
  return (
    <>
      <Titre aide="Rien de cette page n'existe dans l'application aujourd'hui. C'est l'ordre dans lequel nous la prolongerions.">
        La suite de Relais
      </Titre>
      <ol className="divide-y divide-filet border-y border-filet">
        {SUITES.map(({ titre, texte }) => (
          <li key={titre} className="grid gap-2 py-5 md:grid-cols-[1fr_auto] md:items-start md:gap-8">
            <div>
              <h2 className="text-xl font-bold">{titre}</h2>
              <p className="mt-1 max-w-2xl text-gris">{texte}</p>
            </div>
            <span className="justify-self-start rounded-md border border-alerte bg-alerte-clair px-3 py-1 text-sm font-semibold text-alerte">Non développé</span>
          </li>
        ))}
      </ol>
    </>
  )
}
