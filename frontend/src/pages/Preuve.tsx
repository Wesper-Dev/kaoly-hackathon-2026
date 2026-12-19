import type { ReactNode } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, type BonRejoue, type Classe, type Preuve, type Sante, type Taux } from '../api.ts'
import { useLecture } from '../donnees.ts'
import { t } from '../langue.ts'
import { enEuros, enJour, enMois, enNombre, enPourcent, libelle } from '../libelles.ts'
import { Trame } from '../PopArt.tsx'
import { Alerte, Chargement, EtatVide, Formule, Titre } from '../ui.tsx'

/** Au-delà de six semaines, un bon n'est en principe plus facturé (conditions de Brévane) : le mois est clos. */
const CLOTURE_JOURS = 42
const MOIS_PROPOSES = 12
/** Mois retenu pour la démonstration : les bons de Lyon saisis avec retard y sont arrivés. */
const MOIS_PAR_DEFAUT = '2026-04'
const AGENCES = ['lyon', 'idf']

function moisClos(dateBase: string): string[] {
  const limite = new Date(dateBase.slice(0, 10) + 'T00:00:00Z')
  limite.setUTCDate(limite.getUTCDate() - CLOTURE_JOURS)
  return Array.from({ length: MOIS_PROPOSES }, (_, i) =>
    new Date(Date.UTC(limite.getUTCFullYear(), limite.getUTCMonth() - 1 - i, 1)).toISOString().slice(0, 7))
}

export function PagePreuve() {
  const [parametres, setParametres] = useSearchParams()
  const { donnees: sante, erreur } = useLecture<Sante>('/sante')
  const proposes = sante ? moisClos(sante.date_base) : []
  const mois = parametres.get('mois') ?? MOIS_PAR_DEFAUT
  const agence = parametres.get('agence') ?? AGENCES[0]
  return (
    <>
      <Formule nom="Premium">{t("Audit de l'historique", 'Historical audit')}</Formule>
      <Trame />
      <Titre aide={t('Toutes les interventions terminées du mois sont recalculées, puis comparées aux factures réellement émises.', 'Every job completed in the month is recalculated, then compared with the invoices actually issued.')}>
        {t('Quels écarts entre les bons et les factures du mois ?', 'Where do job sheets and invoices differ this month?')}
      </Titre>
      {erreur && <Alerte>{erreur.message}</Alerte>}
      {!sante && !erreur && <Chargement quoi={t('des mois clos', 'closed months')} />}
      {sante && (
        <>
          <div className="filtres">
            <label className="filtre">
              {t('Agence', 'Branch')}
              <select className="champ md:w-auto" value={agence} onChange={(e) => setParametres({ agence: e.target.value, mois })}>
                {AGENCES.map((a) => <option key={a} value={a}>{libelle(a)}</option>)}
              </select>
            </label>
            <label className="filtre">
              {t('Mois', 'Month')}
              <select className="champ md:w-auto" value={mois} onChange={(e) => setParametres({ agence, mois: e.target.value })}>
                {[...new Set([mois, ...proposes])].sort().reverse().map((m) => <option key={m} value={m}>{enMois(m)}</option>)}
              </select>
            </label>
          </div>
          {agence === 'lyon' && <p className="note mt-2">{t('Les mois récents ne sont pas définitifs : des bons de Lyon sont saisis avec retard.', 'Recent months are not final: some Lyon job sheets are entered late.')}</p>}
          <MoisRejoue key={agence + mois} agence={agence} mois={mois} />
        </>
      )}
    </>
  )
}

function MoisRejoue({ agence, mois }: { agence: string; mois: string }) {
  const { donnees: preuve, erreur } = useLecture<Preuve>(api.cheminPreuve(agence, mois))
  if (erreur) return <Alerte>{erreur.message}</Alerte>
  if (!preuve) return <Chargement quoi={t('du mois recalculé', 'the recalculated month')} />
  if (preuve.total === 0) return <div className="mt-8"><EtatVide>{t('Aucune intervention terminée ce mois-là.', 'No jobs completed that month.')}</EtatVide></div>
  return (
    <div className="mt-6 space-y-8 md:space-y-10">
      <Resultat preuve={preuve} />
      <a className="bouton-clair" href={api.adresseExportPreuve(agence, mois)} download>{t('Télécharger la liste complète (CSV)', 'Download the full list (CSV)')}</a>
      <Exemples exemples={preuve.exemples} />
    </div>
  )
}

const CLASSES: Classe[] = ['juste', 'oublie', 'a_tort', 'a_revoir']

function Resultat({ preuve }: { preuve: Preuve }) {
  const { couverture, justesse } = preuve
  return (
    <>
      <dl className="grid gap-4 md:grid-cols-2 md:gap-6">
        <Mesure nom={t('Couverture', 'Coverage')} {...couverture}>{t('bons relevant de la grille, calculés sans revue humaine', 'job sheets covered by the price list, calculated without human review')}</Mesure>
        <Mesure nom={t('Justesse', 'Accuracy')} {...justesse.ensemble}>{t("factures dont le total correspond au calcul à 1 € près, avec les seules pièces saisies à l'époque", 'invoices whose total matches the calculation to within €1, using only the parts recorded at the time')}</Mesure>
      </dl>
      <AControler preuve={preuve} />
      <JustesseParContrat justesse={justesse} />
      <Classement preuve={preuve} />
      <FauxPositifs {...preuve.faux_positifs_ecartes} />
    </>
  )
}

function Mesure({ nom, nombre, sur, taux, children }: Taux & { nom: string; children: ReactNode }) {
  return (
    <div className="feuille">
      <dt className="font-semibold">{nom}</dt>
      <dd className="chiffre mt-2">{taux === null ? t('Sans objet', 'N/A') : enPourcent(taux)}</dd>
      <dd className="note mt-2">{t(`${enNombre(nombre)} sur ${enNombre(sur)}`, `${enNombre(nombre)} of ${enNombre(sur)}`)} {children}</dd>
    </div>
  )
}

function AControler({ preuve: { euros, oublie, a_tort, a_revoir, hors_contrat, au_contrat } }: { preuve: Preuve }) {
  return (
    <section>
      <h2 className="titre-section">{t('À contrôler par la comptabilité', 'For accounting to check')}</h2>
      <dl className="indicateurs mt-4">
        <Alertes nom={t('Écarts potentiels', 'Potential gaps')} bons={oublie}>
          <Montant euros={euros.oublie_quantite_ecrite}>{t('sans quantité supposée', 'with no assumed quantity')}</Montant>
          <Montant euros={euros.oublie_quantite_supposee}>{t('à quantité supposée. Quand la quantité manque, Relais compte une unité.', 'with an assumed quantity. When the quantity is missing, Relais counts one unit.')}</Montant>
          <dd className="text-gris">{t(`Ces mêmes écarts concernent des bons sans facture retrouvée (${enEuros(euros.oublie_bons)}) ou des pièces absentes du total facturé (${enEuros(euros.oublie_pieces)}).`, `These same gaps come from job sheets with no matching invoice found (${enEuros(euros.oublie_bons)}) or parts missing from the invoiced total (${enEuros(euros.oublie_pieces)}).`)}</dd>
          {hors_contrat.nombre > 0 && (
            <dd className="text-gris">
              {t(
                `dont ${enNombre(hors_contrat.nombre)} ${hors_contrat.nombre > 1 ? 'contrôles' : 'contrôle'} d'étanchéité, hors de notre offre : ${enNombre(au_contrat.nombre)} ${au_contrat.nombre > 1 ? 'écarts' : 'écart'}, ${enEuros(au_contrat.montant)} au périmètre de notre offre`,
                `including ${enNombre(hors_contrat.nombre)} leak ${hors_contrat.nombre > 1 ? 'checks' : 'check'}, outside our offer: ${enNombre(au_contrat.nombre)} ${au_contrat.nombre > 1 ? 'gaps' : 'gap'}, ${enEuros(au_contrat.montant)} within the scope of our offer`,
              )}
            </dd>
          )}
        </Alertes>
        <Alertes nom={t('Trop-facturations possibles', 'Possible overbilling')} bons={a_tort}>
          <Montant euros={euros.a_tort}>{t('facturés comme hors contrat à des clients sous contrat', 'billed as non-contract work to customers under contract')}</Montant>
        </Alertes>
        <Alertes nom={t('À revoir', 'To review')} bons={a_revoir}>
          <Montant euros={euros.a_revoir}>{t('en jeu sur ces bons. Ce montant est exclu des écarts potentiels.', 'at stake on these job sheets. This amount is excluded from potential gaps.')}</Montant>
        </Alertes>
      </dl>
    </section>
  )
}

function Alertes({ nom, bons, children }: { nom: string; bons: number; children: ReactNode }) {
  return (
    <div className="feuille @container space-y-3 text-note text-gris [&>dt]:text-corps [&>dt]:text-encre [&>dt]:md:min-h-12 [&>dt]:lg:min-h-6">
      <dt className="font-semibold">{nom}</dt>
      <dd className="chiffre mt-2">{enNombre(bons)} <span className="text-base font-normal tracking-normal text-gris">{bons > 1 ? t('bons', 'job sheets') : t('bon', 'job sheet')}</span></dd>
      {children}
    </div>
  )
}

function Montant({ euros, children }: { euros: number; children: ReactNode }) {
  return <dd className="total border-t border-filet pt-3 text-[length:min(var(--text-total),15cqi)] text-encre">{enEuros(euros)} <span className="note mt-1 block font-normal tracking-normal">{children}</span></dd>
}

function JustesseParContrat({ justesse: { hors_contrat, sous_contrat } }: { justesse: Preuve['justesse'] }) {
  return (
    <section>
      <h2 className="titre-section">{t('Où le calcul et la facture se séparent', 'Where calculation and invoice diverge')}</h2>
      <p className="mt-2 max-w-prose">
        {t(
          `Sans contrat, ${enNombre(hors_contrat.nombre)} factures sur ${enNombre(hors_contrat.sur)} concordent. Sous contrat, ${enNombre(sous_contrat.nombre)} sur ${enNombre(sous_contrat.sur)}. Ces nombres ne comptent que les visites facturées : les visites sous contrat restées sans facture, normales, n'y sont pas.`,
          `Without a contract, ${enNombre(hors_contrat.nombre)} of ${enNombre(hors_contrat.sur)} invoices match. Under contract, ${enNombre(sous_contrat.nombre)} of ${enNombre(sous_contrat.sur)}. These figures only count invoiced visits: contract visits with no invoice, which are normal, are not included.`,
        )}
      </p>
    </section>
  )
}

function Classement({ preuve }: { preuve: Preuve }) {
  return (
    <section>
      <h2 className="titre-section">{t(`Où sont passés les ${enNombre(preuve.total)} bons`, `Breakdown of the ${enNombre(preuve.total)} job sheets`)}</h2>
      <table className="mt-4 w-full text-sm md:text-base">
        <thead className="text-left text-sm text-gris">
          <tr><th className="font-semibold">{t('Classement', 'Category')}</th><th className="text-right font-semibold">{t('Bons', 'Job sheets')}</th><th className="pl-3 text-right font-semibold">{t('Montant HT', 'Amount excl. VAT')}</th></tr>
        </thead>
        <tbody className="divide-y divide-filet border-y border-filet">
          {CLASSES.map((classe) => (
            <tr key={classe}>
              <th scope="row" className="py-3 text-left font-semibold">{libelle(classe)}</th>
              <td className="pl-3 text-right whitespace-nowrap">{enNombre(preuve[classe])}</td>
              <td className="pl-3 text-right whitespace-nowrap">{enEuros(preuve.euros[classe])}</td>
            </tr>
          ))}
          {Object.entries(preuve.exclus).map(([motif, bons]) => (
            <tr key={motif} className="text-gris">
              <th scope="row" className="py-3 pr-3 text-left font-normal">{t('Exclu : ', 'Excluded: ')}{libelle(motif)}</th>
              <td className="pl-3 text-right whitespace-nowrap">{enNombre(bons)}</td>
              <td />
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

function FauxPositifs({ nombre, euros }: Preuve['faux_positifs_ecartes']) {
  if (nombre === 0) return null
  return (
    <section className="max-w-prose">
      <h2 className="titre-section">{t(`${enNombre(nombre)} faux écarts écartés`, `${enNombre(nombre)} false ${nombre > 1 ? 'gaps' : 'gap'} ruled out`)}</h2>
      <p className="mt-2">
        {t(
          `Ces bons semblaient sans facture, car leur facture ne cite aucun numéro de bon. Relais l'a retrouvée par client, date et montant. Sans ce contrôle, on annoncerait ${enEuros(euros)} d'écarts qui n'existent pas.`,
          `These job sheets seemed to have no invoice, because the invoice quotes no job sheet number. Relais found it by customer, date and amount. Without this check, we would report ${enEuros(euros)} of gaps that do not exist.`,
        )}
      </p>
    </section>
  )
}

function Exemples({ exemples }: { exemples: BonRejoue[] }) {
  const classes = [...new Set(exemples.map((e) => e.classement))]
  return (
    <section>
      <h2 className="titre-section">{t('Des bons à vérifier soi-même', 'Job sheets to check yourself')}</h2>
      {exemples.length === 0 && <p className="note mt-2">{t('Aucun exemple pour ce mois.', 'No examples for this month.')}</p>}
      {classes.map((classe) => (
        <div key={classe} className="mt-6">
          <h3 className="font-semibold text-relais">{libelle(classe)}</h3>
          <ul className="liste mt-3">
            {exemples.filter((e) => e.classement === classe).map((bon) => <Bon key={bon.id} bon={bon} />)}
          </ul>
        </div>
      ))}
    </section>
  )
}

function Bon({ bon }: { bon: BonRejoue }) {
  return (
    <li className="grid min-w-0 gap-x-6 gap-y-3 px-4 py-3 md:grid-cols-[minmax(0,1fr)_auto] md:px-6">
      <div className="min-w-0">
        <p><Link className="lien font-bold" to={'/d/' + encodeURIComponent(bon.id)}>{bon.id}</Link> · {bon.client} · {enJour(bon.date)}</p>
        {bon.compte_rendu && <p className="max-w-prose">{t(`« ${bon.compte_rendu} »`, `“${bon.compte_rendu}”`)}</p>}
        <p className="mt-1 text-sm text-gris">{bon.motif}</p>
      </div>
      <dl className="grid grid-cols-2 grid-rows-2 grid-flow-col content-start gap-x-4 border-t border-filet pt-3 text-right md:min-w-64 md:grid-flow-row md:grid-cols-[auto_1fr] md:gap-y-1 md:border-0 md:pt-2 [&>dt]:text-note [&>dd]:font-bold">
        <dt className="text-gris">{t('Calculé', 'Calculated')}</dt><dd className="font-semibold">{enEuros(bon.montant_du)}</dd>
        <dt className="text-gris">{t('Facturé', 'Invoiced')}</dt><dd className="font-semibold">{bon.montant_facture === null ? t('aucune facture', 'no invoice') : enEuros(bon.montant_facture)}</dd>
      </dl>
    </li>
  )
}
