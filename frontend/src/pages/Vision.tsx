import { Titre } from '../ui.tsx'

const SUITES = [
  { titre: 'Transmettre la facture à Sellsy, Sage ou EBP', texte: 'La facture validée partirait dans le logiciel de chaque agence, sans nouvelle saisie.' },
  { titre: 'Relancer les factures impayées', texte: 'Un responsable par relance, et aucune relance sur une facture contestée.' },
  { titre: 'Suivre les chantiers et les acomptes', texte: 'Le même dossier, du devis signé au solde, avec une prochaine action à chaque étape.' },
  { titre: "Préparer les contrôles d'hiver", texte: 'Proposer les visites avant la panne, à partir des machines et des contrats connus.' },
  { titre: 'Alerter le service devis quand une demande attend', texte: 'Le service recevrait une alerte pour chaque demande de devis sans responsable.' },
  { titre: 'Limiter les accès selon le rôle de chacun', texte: 'Remplacer le choix « Je suis » par une vraie connexion, avec des droits par métier.' },
]

export function Vision() {
  return (
    <>
      <Titre aide="Aujourd'hui, Relais va jusqu'à la facture validée. Voici les évolutions envisagées, par ordre de priorité.">
        La suite de Relais
      </Titre>
      <ol className="grid grid-cols-1 gap-4 md:grid-cols-2 md:gap-6 lg:grid-cols-3">
        {SUITES.map(({ titre, texte }, rang) => (
          <li key={titre} className="feuille flex flex-col items-start gap-6">
            <div className="flex-1">
              <p aria-hidden="true" className="mb-4 font-titre text-[42px] leading-none tracking-tight text-relais">{rang + 1}</p>
              <h2 className="titre-section">{titre}</h2>
              <p className="mt-3 text-gris">{texte}</p>
            </div>
            <span className="note w-full border-t border-filet pt-3 font-semibold">Non développé</span>
          </li>
        ))}
      </ol>
    </>
  )
}
