# Lot A : livré

Construire la base : `uv run db/build_db.py` (environ 3 s, résultat identique à chaque passage).

| Fonction | État |
|---|---|
| `relais.modele.ouvrir(chemin=None)` | prête ; `RELAIS_DB`, sinon `db/relais.sqlite` |
| `relais.modele.charger_dossier(conn, id)` | prête ; sans `facture_preparee`, ajoutée par `memoire.lire_dossier` ; `LookupError` si le dossier n'existe pas |
| `relais.modele.chercher_dossiers(conn, q, agence, etat, limite)` | prête ; sans accent ni casse, tous les mots exigés |
| `relais.regles.calculer_facture(conn, id, ticket, corrections)` | prête |
| `relais.export_preuve.exporter_mois(conn, agence, mois)` | prête ; texte CSV de tous les bons du mois, hors calcul compris |
| `relais.preuve.rejouer_mois(conn, agence, mois)` | prête ; mois conseillé pour `/preuve` : `lyon`, `2026-04` |

## À savoir

- **États** : `planifie`, `en_cours`, `en_attente_piece`, `facture_a_valider`, `facture_validee` et `paye` (posés par l'API, jamais par la base), `facture`, `clos`.
- **Tables d'écriture** : créées par le lot B, absentes de la base versionnée. `charger_dossier` ne les lit pas ;
  `demande_devis` vaut toujours `None`.
- **Corrections** : une correction s'applique à la ligne de même `regle_code` et de même `regle_source`, jamais par
  libellé (70 références partagent 8 libellés). Champ ou valeur invalide : `ValueError`.
- **Dossier à l'état `facture`** : les corrections venues d'un autre `dossier_id` sont ignorées (clé obligatoire).
- **`reference`** est ajoutée à chaque ligne de facture (`null` hors pièces).
- **État réel** : un ticket termine un passage à venir. Il ne change ni une annulation (facture vide, bloquée) ni un
  client absent (déplacement seul).
- **Ticket** : seules `pieces` et `duree_heures` changent la facture. Référence hors catalogue : `ValueError`.
  Durée absente : on garde celle de l'export. Les pièces du ticket remplacent celles de l'export.
- **`bloquee`** : durée impossible, intervention pas encore faite, ou rien à facturer (`motif` l'explique).
  Corriger la quantité d'heures, ou envoyer un ticket avec une durée, débloque le premier cas.
- **`a_verifier`** (en plus du § 6) : liste de `{code, texte}`. Ces doutes ne bloquent pas, il faut les afficher.
- **Lignes à 0 €** : elles montrent ce que le contrat inclut. Les garder à l'écran.
- **`facture_historique`** porte en plus `date` et `rapprochement` (`reference` ou `client_date_montant`).
- **`planning`** (créneau, pièce attendue, note) est rempli pour les dossiers `PLAN-…`.

## Forme de `rejouer_mois`

Ne montrer comme preuve qu'un mois ancien : une facture de Lyon peut partir jusqu'à 85 jours après le passage, donc
les oublis des mois d'octobre et novembre 2026 ne sont pas définitifs.

`total`, `exclus` {motif: nombre}, `juste`, `oublie`, `a_tort`, `a_revoir`,
`euros` {juste, oublie, a_tort, a_revoir, oublie_bons, oublie_pieces, oublie_quantite_ecrite, oublie_quantite_supposee},
`oublie_quantite_supposee` (nombre de bons), `justesse_avec_pieces_retrouvees` (même forme que `justesse`),
`couverture` {nombre, sur, taux}, `justesse` {ensemble, hors_contrat, sous_contrat} de même forme,
`faux_positifs_ecartes` {nombre, euros}, `exemples` (5 au plus par classe, dont `faux_positif_ecarte`),
`bons` (tous les bons classés, pour vérification ; à retirer de la réponse web si elle est trop lourde).
À l'écran, dire « écart potentiel », pas « oublié ». Chaque bon porte `id, client, date, classement, motif, ecart, montant_du, montant_facture, facture, compte_rendu`.
