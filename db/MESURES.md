# Mesures du lot A

Fichier écrit par `uv run db/mesurer.py`. Ne pas modifier à la main.
Données 100 % synthétiques. Montants HT.

## La base

- Taille : 23,3 Mo.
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
Justesse : accord à 1 € près avec la facture émise, sur les seules factures qui citent leur bon. Deux versions :
avec les seules pièces saisies à l'époque, puis avec les pièces retrouvées dans le texte du bon. La seconde est
la facture que Relais prépare ; elle s'écarte de l'émis chaque fois qu'une pièce écrite n'a pas été facturée.

| Agence | Couverture | Hors contrat, pièces saisies | Hors contrat, pièces retrouvées | Sous contrat, pièces saisies | Sous contrat, pièces retrouvées |
|---|---|---|---|---|---|
| idf | 96,8 % (15362 sur 15862) | 99,4 % (10575 sur 10634) | 99,4 % (10575 sur 10634) | 100,0 % (1629 sur 1629) | 100,0 % (1629 sur 1629) |
| lyon | 85,6 % (4316 sur 5044) | 99,7 % (2580 sur 2587) | 89,5 % (2315 sur 2587) | 46,7 % (128 sur 274) | 45,3 % (124 sur 274) |

À Lyon, sous contrat, part des désaccords classés « facturé à tort », au tarif hors contrat à 1 € près : 95,2 % (139 sur 146).

## Le mois de preuve : Lyon, 2026-04

Choix : à Lyon, un bon est saisi au plus 105 jours après le passage et facturé au plus 85 jours
après. Au 1er décembre, tout ce qui concerne ce mois est donc arrivé.

518 interventions faites (client absent compris, annulées exclues).

| Classement | Bons | Euros HT |
|---|---:|---:|
| juste | 260 | 55 300 € |
| écart potentiel | 54 | 9 259 € |
| facturé à tort | 16 | 2 660 € |
| à revoir | 73 | 7 248 € |
| exclu : installation | 10 | |
| exclu : preventive | 62 | |
| exclu : rien_a_facturer | 43 | |

- Au périmètre du contrat : 52 écarts, 8 988,87 €. Les 2 autres sont des contrôles d'étanchéité, hors contrat (270 €).
- Écarts potentiels à quantité écrite ou sans pièce : 3 507 €.
- Écarts potentiels à quantité supposée : 5 752 €, sur 35 bons, dont 158 € de fluide compté 1 kg sans poids écrit.
- Bons sans facture retrouvée : 27 (5 305 €).
- Factures dont le total n'inclut pas la pièce écrite : 27 (3 954 €, à une pièce par bon).
- Faux positifs écartés : 52 bons (11 115 €) que la jointure par référence aurait comptés comme écarts.
- Euros « facturé à tort » : trop facturé, à rendre. Euros « à revoir » : montants en jeu, pas des pertes.
- À revoir, 66 bons : Machine non identifiée : vérifier qu'elle est rattachée au contrat du client.
- À revoir, 4 bons : Les conditions prévoient le seul déplacement ; les factures passées comptent davantage.
- À revoir, 2 bons : une facture sans référence du même montant, attribuée à un autre bon
- À revoir, 1 bons : montant émis inexpliqué

## Factures de Lyon sans référence de bon

- 1721 factures rapprochées par client, date et montant, dont 1708 à 1 € près.
- Contrôle : on masque 1721 références connues, puis on les cherche de la même façon.
  Bon exact retrouvé : 98,0 % (1686 sur 1721) ; 97,2 % (1672 sur 1721) ; 98,5 % (1695 sur 1721).
- Limite : deux bons du même client au même montant peuvent être confondus. Un bon sans facture qui pourrait
  correspondre à une facture ainsi rapprochée passe « à revoir », jamais en écart potentiel.

## Indicateurs du dirigeant, 2025-12 à 2026-11

Mêmes bons et mêmes verdicts que la page de preuve, recomptés par `uv run db/verifier_indicateurs.py`.

| Indicateur | Paris | Lyon | Les deux | Cible proposée |
|---|---|---|---|---|
| Interventions avec facture | 98,4 % (13018 sur 13226) | 91,3 % (3612 sur 3957) | 96,8 % (16630 sur 17183) | 98 % ou plus |
| Justesse des factures | 99,5 % (14326 sur 14397) | 85,2 % (2737 sur 3211) | 96,9 % (17063 sur 17608) | 98 % ou plus |
| Pièces posées et facturées | 99,0 % (3270 sur 3303) | 51,6 % (488 sur 945) | 88,5 % (3758 sur 4248) | 98 % ou plus |
| Délai de facturation | 2 jours (2754 le jour même sur 13324) | 15 jours (0 le jour même sur 3262) | 3 jours (2754 le jour même sur 16586) | le jour même |
| Prise des demandes de devis | non mesurable | non mesurable | non mesurable | le jour même |
| Écarts potentiels à vérifier (HT) | 43 526 € dont 0 € à quantité supposée, 208 bons | 145 796 € dont 81 273 € à quantité supposée, 719 bons | 189 322 € dont 81 273 € à quantité supposée, 927 bons | suivie chaque mois, à réduire |

- Interventions avec facture : part des passages facturables qui ont une facture.
- Justesse des factures : part des factures égales au calcul des règles, pièces écrites sur le bon comprises.
- Pièces posées et facturées : part des pièces posées et facturables que la facture du passage compte.
- Délai de facturation : délai médian entre le passage et sa facture. Compté : les factures du jour même, sur le total.
- Prise des demandes de devis : délai médian avant qu'une personne prenne la demande. Compté : les prises du jour même, sur le total.
- Écarts potentiels à vérifier (HT) : somme HT des écarts potentiels : passages sans facture et pièces absentes du total. Compté : les bons en écart, sur les bons classés.
- Les passages de moins de six semaines ne comptent ni dans les captures ni dans le délai. Octobre est donc
  incomplet et novembre n'est pas mesurable pour ces trois indicateurs.
- Prise des devis : aucun export ne la date. Elle ne se mesure que sur les demandes passées par Relais.
- La fuite laisse de côté les bons à revoir, comme la page de preuve. L'hypothèse annuelle, plus bas, les reprend :
  son total est donc plus élevé.

### Est-ce que ça se reproduit ?

Écarts potentiels de chaque mois clos, dans le périmètre de l'offre, sans quantité supposée. L'export de Paris commence en décembre 2025 : 10 mois clos, pas douze.

| Mois | Paris, bons | Paris, euros HT | Lyon, bons | Lyon, euros HT |
|---|---:|---:|---:|---:|
| 2025-12 | 23 | 4 777 € | 37 | 6 422 € |
| 2026-01 | 12 | 2 798 € | 23 | 4 723 € |
| 2026-02 | 12 | 2 798 € | 21 | 4 296 € |
| 2026-03 | 10 | 1 953 € | 28 | 6 746 € |
| 2026-04 | 12 | 2 964 € | 18 | 3 237 € |
| 2026-05 | 14 | 2 941 € | 31 | 7 321 € |
| 2026-06 | 24 | 6 317 € | 26 | 5 666 € |
| 2026-07 | 15 | 3 207 € | 31 | 6 708 € |
| 2026-08 | 19 | 4 183 € | 39 | 7 416 € |
| 2026-09 | 21 | 4 459 € | 35 | 7 400 € |
| **Total** | 162 | 36 398 € | 289 | 59 935 € |

## Hypothèse annuelle

Section écrite par `uv run db/hypothese_annuelle.py`. **Une hypothèse, pas un résultat.**

Interventions de 2025-12 à 2026-11, montants HT. Un bon de moins de six semaines à la date de l'export n'est
pas compté tant qu'il n'a pas de facture : elle peut encore partir. S'il en a déjà une, il est comparé comme les
autres ; c'est le cas de 52 bons en écart. Une facture de Lyon peut aussi partir jusqu'à 85 jours après le
passage : quelques écarts d'octobre peuvent encore se résorber.

| Écart potentiel | Paris | Lyon | Total | dont sans aucun doute à lever |
|---|---:|---:|---:|---:|
| Bons sans facture retrouvée, hors pièces à quantité supposée | 44 434 € | 70 054 € | 114 488 € | 108 049 € |
| Pièces écrites à Lyon, absentes des montants facturés, quantité supposée à 1 | 0 € | 88 109 € | 88 109 € | 81 273 € |
| Clients sous contrat facturés comme hors contrat, à rendre | -2 198 € | -56 194 € | -58 391 € | -28 113 € |
| **Net** | 42 236 € | 101 970 € | 144 206 € | 161 210 € |
| **Net après décote de 30%** | 29 565 € | 71 379 € | 100 944 € | 112 847 € |
| **Net après décote de 30%, sans aucune pièce à quantité supposée** | 29 565 € | 9 702 € | 39 268 € | 55 956 € |
| **Prudent : 70% des sommes dues encaissées, 100% des trop-perçus rendus** | 28 906 € | 54 521 € | 83 427 € | 104 413 € |
| **Prudent : 70% des sommes dues encaissées, 100% des trop-perçus rendus, sans aucune pièce à quantité supposée** | 28 906 € | -7 156 € | 21 750 € | 47 522 € |

Les contrôles d'étanchéité sont hors du périmètre de départ du contrat (`docs/CONTRAT.md`), mais comptés ci-dessus :
59 bons sans facture retrouvée, 2 634 € à Lyon et 5 655 € à Paris. Fourchette, les deux agences réunies :

| Scénario | Contrôles | Sans quantité supposée | Avec une unité par quantité supposée |
|---|---|---:|---:|
| Net après décote de 30% | comptés | 39 268 € | 100 944 € |
| Net après décote de 30% | exclus | 33 465 € | 95 142 € |
| Prudent : 70% des sommes dues encaissées, 100% des trop-perçus rendus | comptés | 21 750 € | 83 427 € |
| Prudent : 70% des sommes dues encaissées, 100% des trop-perçus rendus | exclus | 15 948 € | 77 625 € |

- **Le mois affiché et l'année ne comptent pas pareil.** Le mois laisse de côté les bons à vérifier (machine non
  identifiée, durée impossible, absence). L'année les reprend avec leur classement probable. Pour Lyon en
  2026-04, les trop-perçus passent ainsi de 2 660,11 € (le mois) à 5 208,11 € (l'année).
- La dernière colonne du premier tableau retire ces bons, comme le mois. Elle retire aussi la moitié des sommes à
  rendre, d'où un net plus haut.
- La décote de 30% réduit aussi les trop-perçus à rendre. Le scénario prudent ne le fait pas.
- Ces taux sont des choix, pas des mesures. Aucun poste ne prouve une somme récupérable. L'abonnement et le temps
  de contrôle ne sont pas déduits.
