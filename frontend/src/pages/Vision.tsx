import { Titre } from '../ui.tsx'
import { t } from '../langue.ts'

const SUITES = [
  { titre: t('Transmettre la facture à Sellsy, Sage ou EBP', 'Send invoices to Sellsy, Sage or EBP'), texte: t('La facture validée partirait dans le logiciel de chaque agence, sans nouvelle saisie.', "Approved invoices would go straight into each branch's software, with no re-entry.") },
  { titre: t('Relancer les factures impayées', 'Chase unpaid invoices'), texte: t('Un responsable par relance, et aucune relance sur une facture contestée.', 'One owner per reminder, and no reminders on disputed invoices.') },
  { titre: t('Suivre les chantiers et les acomptes', 'Track projects and deposits'), texte: t('Le même dossier, du devis signé au solde, avec une prochaine action à chaque étape.', 'One file from signed quote to final payment, with a next action at every stage.') },
  { titre: t("Préparer les contrôles d'hiver", 'Plan winter check-ups'), texte: t('Proposer les visites avant la panne, à partir des machines et des contrats connus.', 'Offer visits before breakdowns happen, based on known machines and contracts.') },
  { titre: t('Alerter le service devis quand une demande attend', 'Alert the quotes team when a request is waiting'), texte: t('Le service recevrait une alerte pour chaque demande de devis sans responsable.', 'The team would get an alert for every quote request with no one assigned.') },
  { titre: t('Limiter les accès selon le rôle de chacun', 'Limit access by role'), texte: t('Remplacer le choix « Je suis » par une vraie connexion, avec des droits par métier.', "Replace the 'I am' selector with a real sign-in and role-based permissions.") },
]

export function Vision() {
  return (
    <>
      <Titre aide={t("Aujourd'hui, Relais va jusqu'à la facture validée. Voici les évolutions envisagées, par ordre de priorité.", 'Today, Relais takes you as far as the approved invoice. Here is what we plan next, in order of priority.')}>
        {t('La suite de Relais', "What's next for Relais")}
      </Titre>
      <ol className="grid grid-cols-1 gap-4 md:grid-cols-2 md:gap-6 lg:grid-cols-3">
        {SUITES.map(({ titre, texte }, rang) => (
          <li key={titre} className="feuille flex flex-col items-start gap-6">
            <div className="flex-1">
              <p aria-hidden="true" className="mb-4 font-titre text-[42px] leading-none tracking-tight text-relais">{rang + 1}</p>
              <h2 className="titre-section">{titre}</h2>
              <p className="mt-3 text-gris">{texte}</p>
            </div>
            <span className="note w-full border-t border-filet pt-3 font-semibold">{t('Non développé', 'Not built yet')}</span>
          </li>
        ))}
      </ol>
    </>
  )
}
