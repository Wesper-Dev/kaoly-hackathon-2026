# L'essai gratuit de 30 jours

Pour le dirigeant, en une page. Le cadre juridique est dans [`CONTRAT.md`](CONTRAT.md). Brévane est une entreprise fictive.

## Ce que l'essai couvre

**La facturation du quotidien, sur les nouveaux dossiers uniquement.** Le technicien dicte ou tape son compte rendu. L'IA le lit, des
règles vérifient le contrat et le prix, Relais prépare la facture, et votre comptable la valide.

**L'essai ne fouille pas le passé.** Retrouver d'anciennes factures manquées, corriger d'anciens oublis ou chiffrer une récupération
relève de la formule payante Premium. En revanche, toute erreur vue sur un dossier de l'essai vous est montrée, même si elle vient de Relais.

## Les deux formules ensuite

| HT, par agence et par mois | Pour quoi |
|---|---|
| **Essential, 299 €** | Le quotidien : comptes rendus, contrôle du contrat et du prix, factures préparées, alertes, indicateurs |
| **Premium, 490 €** | Essential, plus l'audit de l'historique, les garanties des fabricants à réclamer, le suivi des demandes de devis et la vue des deux agences |

Ces prix sont des hypothèses à tester. Pour deux agences sur un an : 7 176 € en Essential, 11 760 € en Premium.

## Ce que vous recevez à J+30 : six indicateurs, par agence

| # | Indicateur | Ce qu'il mesure pendant l'essai | Cible à vérifier |
|---|---|---|---|
| 1 | Interventions facturées | Part des interventions terminées **et facturables** qui ont une facture validée | 98 % ou plus |
| 2 | Factures justes du premier coup | Part des factures validées sans correction, contrôlées sur le bon et le contrat | 98 % ou plus |
| 3 | Pièces facturées | Part des pièces posées et facturables présentes sur la facture | 98 % ou plus |
| 4 | Délai de préparation | Temps entre la fin de l'intervention et la facture prête à valider | Le jour même |
| 5 | Réponse aux demandes de devis | Temps entre la demande et le nom de la personne qui s'en charge | Le jour même |
| 6 | Pertes évitées | Montants manquants, repérés **et** corrigés avant l'envoi de la facture | Suivi chaque mois |

**Le point de départ, sur douze mois passés** (données fictives, page Dirigeant, [`db/MESURES.md`](../db/MESURES.md)) :

| Indicateur | Paris | Lyon |
|---|---:|---:|
| Interventions facturées | 98,4 % | 91,3 % |
| Factures égales au calcul des règles | 99,5 % | 85,2 % |
| Pièces facturées, déduites du total de la facture | 99,0 % | 51,6 % |
| Délai médian jusqu'à la facture | 2 jours | 15 jours |
| Réponse aux demandes de devis | non mesurable | non mesurable |
| Écarts signalés, pas des pertes évitées | 43 526 € | 145 796 €, dont 81 273 € à quantité supposée |

Paris atteint déjà les trois premières cibles : la marge de progrès est surtout à Lyon. Votre propre point de départ se mesure pendant l'essai,
sur les nouveaux dossiers, avec votre circuit habituel.

**Les cibles sont des objectifs, pas des résultats.** Pour l'indicateur 6, le bilan sépare quatre montants : repéré, corrigé, facturé,
encaissé. Une intervention couverte par un contrat n'est pas une perte. Les trop-facturations évitées sont comptées à part : elles
évitent un litige, pas un manque à gagner.

**Comment comparer.** Votre comptabilité garde son circuit habituel en parallèle et note d'abord sa propre facture. L'écart entre les deux
est ce que Relais apporte. Le temps passé, contrôle et ressaisie compris, est chronométré.

## Comment décider

**Chaque agence décide seule. Elle continue si ce que Relais a corrigé sur les nouveaux dossiers, une fois vérifié par votre comptable et
moins le coût du temps passé, dépasse le prix de la formule choisie : 299 ou 490 € par mois. Sinon, l'essai s'arrête pour elle et elle ne
doit rien.** Un bon résultat à Paris n'engage pas Lyon. L'abonnement se résilie chaque mois.

Trente jours ne suffisent souvent pas pour voir l'argent rentrer. À Lyon, pour avril 2026, 246 des 266 factures réglées qui citent leur
bon ont été payées plus de 30 jours après le passage. L'essai juge donc des factures corrigées, pas des encaissements : ceux-ci se
vérifient ensuite. Aucune économie de poste n'entre dans le calcul.

## Ce que montre Premium : un mois passé, relu

La page Preuve est la démonstration de cette formule. Données fictives, Lyon, avril 2026 : 518 bons, 54 écarts potentiels, 16 factures
peut-être trop élevées et 73 bons à revoir. La liste complète se télécharge en CSV. Ce sont des montants à vérifier, pas des pertes prouvées.

**Sur douze mois d'historique, les scénarios d'écarts vont de 33 à 95 k€ HT pour les deux agences**, avant abonnement et temps de contrôle.
C'est une hypothèse, pas une promesse, sans les contrôles d'étanchéité, exclus du contrat. Le bas ne valorise pas les pièces à quantité
supposée dans les écarts positifs. La décote de 30 % utilisée ici réduit aussi les avoirs à rendre.

Le scénario prudent rend tous les trop-perçus et n'encaisse que 70 % des oublis :

| Sur douze mois, HT | Avant abonnement | Après un an de Premium |
|---|---:|---:|
| Les deux agences, bas / haut | 15 948 / 77 625 € | **4 188 / 65 865 €** |
| Paris | 24 948 € | **19 068 €** |
| Lyon, bas / haut | −9 000 / 52 677 € | **−14 880 / 46 797 €** |

- **Lyon seul perd de l'argent en bas du scénario prudent, même si Relais était gratuit.** Tout dépend des quantités, à confirmer une par
  une sur les anciens bons.
- **La marge d'erreur est mince.** En bas de la fourchette, l'équilibre des deux agences demande d'encaisser 66,1 % des oublis ; notre
  hypothèse est de 70 %.
- **Une récupération ne se fait qu'une fois**, et un ancien oubli peut ne plus être facturable. Premium ne se justifie dans la durée que s'il
  évite de nouveaux oublis.

Détail : [`db/MESURES.md`](../db/MESURES.md), et `uv run --project backend python db/verifier_business.py`.

## L'accord à obtenir

Deux agences en Premium coûtent 11 760 € HT par an, plus que le plafond de 10 k€ de la sauvegarde ; en Essential, 7 176 €, moins que ce
plafond. Il vise les investissements, et Relais est une charge mensuelle résiliable. Mais l'administratrice judiciaire valide les dépenses
importantes : demandez son accord avant de signer, quelle que soit la formule.

## Ce qui n'est pas encore en place

À obtenir avant de confier des données réelles ou de payer :

- l'éditeur identifié et l'annexe sur les données personnelles, avec le nom, le pays et les conditions du fournisseur d'IA ;
- des accès nominatifs : aujourd'hui, chacun choisit son profil à l'écran ;
- un engagement de service et une assurance ;
- un essai de restitution : relire vos dossiers et vos corrections sans nous ;
- la séparation des formules dans le logiciel : la démo en ligne montre tout, y compris la page Preuve, réservée à Premium ;
- le classement des écarts par la comptable dans Relais : aujourd'hui, elle le note dans le tableur exporté ;
- l'ajout de nouveaux exports sans perdre les saisies déjà faites.

## Cinq objections

**« Mes techniciens garderont le papier. »**
Celui qui oublie son bon dans le camion peut dicter ou taper sur son téléphone, puis relire. Mesurons le temps total et les bons
reçus le jour même, et arrêtons si cela ajoute une corvée.

**« Ma comptable va se sentir surveillée. »**
C'est elle qui tranche, corrige et valide. Au comité de direction, présentons les erreurs évitées dans les deux
sens, sans classement des salariés.

**« Et si votre société disparaît ? »**
Vous gardez vos outils, la sortie est mensuelle, et le projet de contrat prévoit la restitution dans un format ouvert et la
suppression de nos copies sous 30 jours. Avant de payer, exigez que nous vous montrions comment relire vos dossiers sans nous.

**« Mes données partent chez qui ? »**
Avec l'IA, le fournisseur reçoit notamment le texte brut, le nom et la ville du client et les informations sur la machine. Une photo de bon papier lui est
transmise entière, avec tout ce qui y est écrit. Tant que
son identité, son pays et ses conditions ne sont pas dans l'annexe, restons sur du texte fictif, en mode sans IA.

**« On a déjà l'application terrain, Sage et EBP. »**
C'est le vrai concurrent. Étendre à Lyon l'application de Paris coûterait 702 € par mois de licences (18 techniciens à 39 €), non
budgétées, et EBP n'y est pas relié. Le délai médian entre le passage et la facture est de 2 jours à Paris et de 15 jours à Lyon, sur les
factures émises. Pour les interventions oubliées, l'application est peut-être le meilleur choix. Comparons donc pendant l'essai, sur les
nouveaux dossiers, en comptant la ressaisie. Si Relais n'apporte rien de plus, prenez l'application.
