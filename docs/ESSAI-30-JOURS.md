# L'essai de 30 jours

Pour le dirigeant, en une page. Le cadre juridique est dans [`CONTRAT.md`](CONTRAT.md). Brévane est une entreprise fictive.

## Ce que vous recevez à J+30

1. **Un mois clos par agence, Paris et Lyon**, que vous choisissez, recalculé à partir de toutes les interventions terminées, facturées ou non.
2. **Chaque écart classé par votre comptable**, bon et facture en main : confirmé, trop facturé, déjà corrigé sans Relais, ou
   fausse alerte. C'est son classement qui compte, pas celui de Relais.
3. **La liste complète en CSV** : tous les bons du mois, avec le client, le montant calculé, le montant facturé, le verdict et le
   motif. Elle se télécharge depuis la page Preuve.
4. **Le temps passé**, chronométré : contrôle des écarts et ressaisie compris.

Exemple sur les données fictives, Lyon, avril 2026 : 518 bons, 54 écarts potentiels, 16 factures peut-être trop élevées et
73 bons à revoir. Ce sont des montants à vérifier, pas des pertes prouvées.

## Le seuil d'achat

**L'essai porte sur les deux agences, et chacune est jugée seule. Vous signez pour une agence si ses encaissements supplémentaires
HT d'un mois comparable, moins ses avoirs à rendre et moins le coût du temps passé, dépassent 490 €. Sinon, l'essai s'arrête pour elle
et vous ne devez rien.** Un bon résultat à Paris ne fait pas payer Lyon.

Trente jours peuvent ne pas suffire pour voir l'argent rentrer. À Lyon, pour avril 2026, 246 des 266 factures réglées qui citent
leur bon ont été payées plus de 30 jours après le passage. Sans recul suffisant, l'essai s'arrête aussi : votre DAF attend les
règlements, puis décide. Aucune économie de poste n'entre dans le calcul.

## Ce que l'année pourrait donner

**Scénarios d'écarts : de 33 à 95 k€ HT par an pour les deux agences, avant abonnement et temps de contrôle. C'est une hypothèse, pas
une promesse**, sans les contrôles d'étanchéité, exclus du contrat. Le bas ne valorise pas les pièces à quantité supposée dans les
écarts positifs. La décote de 30 % utilisée ici réduit aussi les avoirs à rendre.

Le scénario prudent rend tous les trop-perçus et n'encaisse que 70 % des oublis :

| Par an, HT | Avant abonnement | Après abonnement |
|---|---:|---:|
| Les deux agences, bas / haut | 15 948 / 77 625 € | **4 188 / 65 865 €** |
| Paris | 24 948 € | **19 068 €** |
| Lyon, bas / haut | −9 000 / 52 677 € | **−14 880 / 46 797 €** |

**Lyon seul perd de l'argent en bas du scénario prudent, même si Relais était gratuit.** Sa rentabilité dépend des quantités : à confirmer
une par une pour les anciens bons, demandées au technicien par Relais pour les nouveaux.

**La marge d'erreur est mince.** En bas de la fourchette, les deux agences ensemble sont à l'équilibre si 66,1 % des oublis sont encaissés ;
notre hypothèse est de 70 %. Le temps de contrôle n'est pas déduit : l'essai doit le chronométrer. Détail :
[`db/MESURES.md`](../db/MESURES.md), et `uv run --project backend python db/verifier_business.py`.

## L'accord à obtenir

Deux agences coûtent 11 760 € HT par an, plus que le plafond de 10 k€ de la sauvegarde. Ce plafond vise les investissements, et Relais est
une charge mensuelle résiliable. Mais l'administratrice judiciaire valide les dépenses importantes : demandez son accord avant de
signer, même pour une seule agence.

## Ce qui n'est pas encore en place

À obtenir avant de confier des données réelles ou de payer :

- l'éditeur identifié et l'annexe sur les données personnelles, avec le nom, le pays et les conditions du fournisseur d'IA ;
- des accès nominatifs : aujourd'hui, chacun choisit son profil à l'écran ;
- un engagement de service et une assurance ;
- un essai de restitution : relire vos dossiers et vos corrections sans nous ;
- le classement par la comptable dans Relais : aujourd'hui, elle le note dans le tableur exporté ;
- l'ajout de nouveaux exports sans perdre les saisies déjà faites.

## Cinq objections

**« Mes techniciens garderont le papier. »**
Celui qui oublie son bon dans le camion peut dicter ou taper sur son téléphone, puis relire. Mesurons le temps total et les bons
reçus le jour même, et arrêtons si cela ajoute une corvée.

**« Ma comptable va se sentir surveillée. »**
C'est elle qui tranche, corrige et écarte les fausses alertes. Au comité de direction, présentons les erreurs évitées dans les deux
sens, sans classement des salariés.

**« Et si votre société disparaît ? »**
Vous gardez vos outils, la sortie est mensuelle, et le projet de contrat prévoit la restitution dans un format ouvert et la
suppression de nos copies sous 30 jours. Avant de payer, exigez que nous vous montrions comment relire vos dossiers sans nous.

**« Mes données partent chez qui ? »**
Avec l'IA, le fournisseur reçoit notamment le texte brut, le nom et la ville du client et les informations sur la machine. Tant que
son identité, son pays et ses conditions ne sont pas dans l'annexe, restons sur du texte fictif, en mode sans IA.

**« On a déjà l'application terrain, Sage et EBP. »**
C'est le vrai concurrent. Étendre à Lyon l'application de Paris coûterait 702 € par mois de licences (18 techniciens à 39 €), non
budgétées, et EBP n'y est pas relié. Le délai médian entre le passage et la facture est de 2 jours à Paris et de 15 jours à Lyon, sur les
factures émises. Pour les interventions oubliées, l'application est peut-être le meilleur choix. Testons donc sur les mêmes bons ce que
Relais trouve de plus, en comptant la ressaisie. S'il ne trouve rien de plus, prenez l'application.
