import type { ReactNode } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, type BonRejoue, type Classe, type Preuve, type Sante, type Taux } from '../api.ts'
import { useLecture } from '../donnees.ts'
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
      <Formule nom="Premium">Audit de l'historique</Formule>
      <Trame />
      <Titre aide="Toutes les interventions terminées du mois sont recalculées, puis comparées aux factures réellement émises.">
        Quels écarts entre les bons et les factures du mois ?
      </Titre>
      {erreur && <Alerte>{erreur.message}</Alerte>}
      {!sante && !erreur && <Chargement quoi="des mois clos" />}
      {sante && (
        <>
          <div className="filtres">
            <label className="filtre">
              Agence
              <select className="champ md:w-auto" value={agence} onChange={(e) => setParametres({ agence: e.target.value, mois })}>
                {AGENCES.map((a) => <option key={a} value={a}>{libelle(a)}</option>)}
              </select>
            </label>
            <label className="filtre">
              Mois
              <select className="champ md:w-auto" value={mois} onChange={(e) => setParametres({ agence, mois: e.target.value })}>
                {[...new Set([mois, ...proposes])].sort().reverse().map((m) => <option key={m} value={m}>{enMois(m)}</option>)}
              </select>
            </label>
          </div>
          {agence === 'lyon' && <p className="note mt-2">Les mois récents ne sont pas définitifs : des bons de Lyon sont saisis avec retard.</p>}
          <MoisRejoue key={agence + mois} agence={agence} mois={mois} />
        </>
      )}
    </>
  )
}

function MoisRejoue({ agence, mois }: { agence: string; mois: string }) {
  const { donnees: preuve, erreur } = useLecture<Preuve>(api.cheminPreuve(agence, mois))
  if (erreur) return <Alerte>{erreur.message}</Alerte>
  if (!preuve) return <Chargement quoi="du mois recalculé" />
  if (preuve.total === 0) return <div className="mt-8"><EtatVide>Aucune intervention terminée ce mois-là.</EtatVide></div>
  return (
    <div className="mt-6 space-y-8 md:space-y-10">
      <Resultat preuve={preuve} />
      <a className="bouton-clair" href={api.adresseExportPreuve(agence, mois)} download>Télécharger la liste complète (CSV)</a>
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
        <Mesure nom="Couverture" {...couverture}>bons relevant de la grille, calculés sans revue humaine</Mesure>
        <Mesure nom="Justesse" {...justesse.ensemble}>factures dont le total correspond au calcul à 1 € près, avec les seules pièces saisies à l'époque</Mesure>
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
      <dd className="chiffre mt-2">{taux === null ? 'Sans objet' : enPourcent(taux)}</dd>
      <dd className="note mt-2">{enNombre(nombre)} sur {enNombre(sur)} {children}</dd>
    </div>
  )
}

function AControler({ preuve: { euros, oublie, a_tort, a_revoir, hors_contrat, au_contrat } }: { preuve: Preuve }) {
  return (
    <section>
      <h2 className="titre-section">À contrôler par la comptabilité</h2>
      <dl className="indicateurs mt-4">
        <Alertes nom="Écarts potentiels" bons={oublie}>
          <Montant euros={euros.oublie_quantite_ecrite}>sans quantité supposée</Montant>
          <Montant euros={euros.oublie_quantite_supposee}>à quantité supposée. Quand la quantité manque, Relais compte une unité.</Montant>
          <dd className="text-gris">Ces mêmes écarts concernent des bons sans facture retrouvée ({enEuros(euros.oublie_bons)}) ou des pièces absentes du total facturé ({enEuros(euros.oublie_pieces)}).</dd>
          {hors_contrat.nombre > 0 && (
            <dd className="text-gris">
              dont {enNombre(hors_contrat.nombre)} {hors_contrat.nombre > 1 ? 'contrôles' : 'contrôle'} d'étanchéité, hors de notre offre : {enNombre(au_contrat.nombre)} {au_contrat.nombre > 1 ? 'écarts' : 'écart'}, {enEuros(au_contrat.montant)} au périmètre de notre offre
            </dd>
          )}
        </Alertes>
        <Alertes nom="Trop-facturations possibles" bons={a_tort}>
          <Montant euros={euros.a_tort}>facturés comme hors contrat à des clients sous contrat</Montant>
        </Alertes>
        <Alertes nom="À revoir" bons={a_revoir}>
          <Montant euros={euros.a_revoir}>en jeu sur ces bons. Ce montant est exclu des écarts potentiels.</Montant>
        </Alertes>
      </dl>
    </section>
  )
}

function Alertes({ nom, bons, children }: { nom: string; bons: number; children: ReactNode }) {
  return (
    <div className="feuille @container space-y-3 text-note text-gris [&>dt]:text-corps [&>dt]:text-encre [&>dt]:md:min-h-12 [&>dt]:lg:min-h-6">
      <dt className="font-semibold">{nom}</dt>
      <dd className="chiffre mt-2">{enNombre(bons)} <span className="text-base font-normal tracking-normal text-gris">{bons > 1 ? 'bons' : 'bon'}</span></dd>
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
      <h2 className="titre-section">Où le calcul et la facture se séparent</h2>
      <p className="mt-2 max-w-prose">
        Sans contrat, {enNombre(hors_contrat.nombre)} factures sur {enNombre(hors_contrat.sur)} concordent. Sous contrat, {enNombre(sous_contrat.nombre)} sur {enNombre(sous_contrat.sur)}.
        Ces nombres ne comptent que les visites facturées : les visites sous contrat restées sans facture, normales, n'y sont pas.
      </p>
    </section>
  )
}

function Classement({ preuve }: { preuve: Preuve }) {
  return (
    <section>
      <h2 className="titre-section">Où sont passés les {enNombre(preuve.total)} bons</h2>
      <table className="mt-4 w-full text-sm md:text-base">
        <thead className="text-left text-sm text-gris">
          <tr><th className="font-semibold">Classement</th><th className="text-right font-semibold">Bons</th><th className="pl-3 text-right font-semibold">Montant HT</th></tr>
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
              <th scope="row" className="py-3 pr-3 text-left font-normal">Exclu : {libelle(motif)}</th>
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
      <h2 className="titre-section">{enNombre(nombre)} faux écarts écartés</h2>
      <p className="mt-2">
        Ces bons semblaient sans facture, car leur facture ne cite aucun numéro de bon. Relais l'a retrouvée par client, date et montant.
        Sans ce contrôle, on annoncerait {enEuros(euros)} d'écarts qui n'existent pas.
      </p>
    </section>
  )
}

function Exemples({ exemples }: { exemples: BonRejoue[] }) {
  const classes = [...new Set(exemples.map((e) => e.classement))]
  return (
    <section>
      <h2 className="titre-section">Des bons à vérifier soi-même</h2>
      {exemples.length === 0 && <p className="note mt-2">Aucun exemple pour ce mois.</p>}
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
        {bon.compte_rendu && <p className="max-w-prose">« {bon.compte_rendu} »</p>}
        <p className="mt-1 text-sm text-gris">{bon.motif}</p>
      </div>
      <dl className="grid grid-cols-2 grid-rows-2 grid-flow-col content-start gap-x-4 border-t border-filet pt-3 text-right md:min-w-64 md:grid-flow-row md:grid-cols-[auto_1fr] md:gap-y-1 md:border-0 md:pt-2 [&>dt]:text-note [&>dd]:font-bold">
        <dt className="text-gris">Calculé</dt><dd className="font-semibold">{enEuros(bon.montant_du)}</dd>
        <dt className="text-gris">Facturé</dt><dd className="font-semibold">{bon.montant_facture === null ? 'aucune facture' : enEuros(bon.montant_facture)}</dd>
      </dl>
    </li>
  )
}
