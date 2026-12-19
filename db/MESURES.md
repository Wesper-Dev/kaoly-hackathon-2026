# Mesures du lot A

Fichier écrit par `uv run db/mesurer.py`. Ne pas modifier à la main.
Données 100 % synthétiques. Montants HT.

## La base

- Taille : 23,1 Mo.
- `client` : 4152 idf, 1229 lyon.
- `machine` : 21778 idf, 6802 lyon.
- `contrat` : 1290 idf, 385 lyon.
- `intervention` : 21123 idf, 12989 lyon.
- `planning` : 143 idf, 47 lyon.
- `piece_posee` : 3980 idf, 2475 lyon.
- `facture` : 16603 idf, 9661 lyon.
- Pièces écrites sur un bon et jamais saisies : 1111.
- Initiales de Lyon rattachées à une seule personne : 77,8 % (10074 sur 12948). Le reste garde ses initiales.
- Factures dont la TVA n'est pas de 20% à 2 centimes près : 0.

## Couverture et justesse, 2025-12 à 2026-09

Couverture : part des bons relevant de la grille calculée sans demander de revue.
Justesse : accord à 1 € près avec la facture émise, sur les seules pièces saisies et les seules factures
qui citent leur bon.

| Agence | Couverture | Justesse hors contrat | Justesse sous contrat |
|---|---|---|---|
| idf | 96,8 % (15362 sur 15862) | 99,4 % (10575 sur 10634) | 100,0 % (1629 sur 1629) |
| lyon | 85,6 % (4316 sur 5044) | 99,7 % (2580 sur 2587) | 46,7 % (128 sur 274) |

À Lyon, sous contrat, part des désaccords où la facture est exactement celle d'un client hors contrat : 95,2 % (139 sur 146).

## Le mois de preuve : Lyon, 2026-04

Choix : à Lyon, un bon est saisi au plus 105 jours après le passage et facturé au plus 85 jours
après. Au 1er décembre, tout ce qui concerne ce mois est donc arrivé.

518 interventions faites (client absent compris, annulées exclues).

| Classement | Bons | Euros HT |
|---|---:|---:|
| juste | 260 | 55 300 € |
| oublie | 54 | 9 259 € |
| a_tort | 16 | 2 660 € |
| a_revoir | 73 | 7 248 € |
| exclu : installation | 10 | |
| exclu : preventive | 62 | |
| exclu : rien_a_facturer | 43 | |

- Bons jamais facturés : 27 (5 305 €).
- Factures parties sans la pièce : 27 (3 954 €, à une pièce par bon).
- Faux positifs écartés : 52 bons (11 115 €) que la jointure par référence aurait déclarés oubliés.
- Euros « a_tort » : trop facturé, à rendre. Euros « a_revoir » : montants en jeu, pas des pertes.
- À revoir, 66 bons : Machine non identifiée : vérifier qu'elle est rattachée au contrat du client.
- À revoir, 4 bons : Les conditions prévoient le seul déplacement ; les factures passées comptent davantage.
- À revoir, 2 bons : une facture sans référence du même montant, attribuée à un autre bon
- À revoir, 1 bons : montant émis inexpliqué

## Factures de Lyon sans référence de bon

- 1721 factures rapprochées par client, date et montant, dont 1708 à 1 € près.
- Contrôle : on masque 1721 références connues, puis on les cherche de la même façon.
  Bon exact retrouvé : 98,0 % (1686 sur 1721) ; 97,2 % (1672 sur 1721) ; 98,5 % (1695 sur 1721).
- Limite : deux bons du même client au même montant peuvent être confondus. Un bon sans facture qui pourrait
  correspondre à une facture ainsi rapprochée passe « à revoir », jamais « oublié ».
