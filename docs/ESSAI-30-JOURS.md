# L'essai de 30 jours

Pour le dirigeant, en une page. Le cadre juridique est dans [`CONTRAT.md`](CONTRAT.md). Brévane est une entreprise fictive.

## Ce que vous recevez à J+30

1. **Un mois clos que vous choisissez**, recalculé à partir de toutes les interventions terminées, facturées ou non.
2. **Chaque écart classé par votre comptable**, bon et facture en main : confirmé, trop facturé, déjà corrigé sans Relais, ou
   fausse alerte. C'est son classement qui compte, pas celui de Relais.
3. **La liste complète en CSV** : tous les bons du mois, avec le client, le montant calculé, le montant facturé, le verdict et le
   motif. Elle se télécharge depuis la page Preuve.
4. **Le temps passé**, chronométré : contrôle des écarts et ressaisie compris.

Exemple sur les données fictives, Lyon, avril 2026 : 518 bons, 54 écarts potentiels, 16 factures peut-être trop élevées et
73 bons à revoir. Ce sont des montants à vérifier, pas des pertes prouvées.

## Le seuil d'achat

**Vous signez si les encaissements supplémentaires HT d'un mois comparable, moins les avoirs à rendre et moins le coût du
temps passé, dépassent 490 € par agence. Sinon, l'essai s'arrête et vous ne devez rien.**

Trente jours peuvent ne pas suffire pour voir l'argent rentrer. À Lyon, pour avril 2026, 246 des 266 factures réglées qui citent
leur bon ont été payées plus de 30 jours après le passage. Sans recul suffisant, l'essai s'arrête aussi : votre DAF attend les
règlements, puis décide. Aucune économie de poste n'entre dans le calcul.

## Ce que l'année pourrait donner

**De 33 à 95 k€ HT par an pour les deux agences : une hypothèse, pas une promesse**, sans les contrôles d'étanchéité, exclus du
contrat. Si tous les trop-perçus sont rendus et 70 % des oublis encaissés, la fourchette descend à 16 à 78 k€. Ni l'abonnement ni le
temps de contrôle ne sont déduits.

**Lyon est le point fragile.** Sans quantité supposée, et contrôles d'étanchéité compris, Paris porte 29,6 k€ et Lyon 9,7 k€. Dans
le scénario prudent, Lyon seul passe à −7,2 k€. Sa rentabilité dépend donc des quantités : à confirmer une par une pour les
anciens bons, demandées au technicien par Relais pour les nouveaux. Détail : [`db/MESURES.md`](../db/MESURES.md).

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
Paris facture déjà à J+2, et Lyon a reporté l'application : licences non budgétées, EBP non relié. Testons sur les mêmes bons ce
que Relais trouve de plus que vos outils, en comptant la ressaisie.
