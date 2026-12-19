# Projet de contrat Relais

**Document de démonstration.** Brévane est une entreprise fictive. À faire relire par un avocat avant tout usage réel.

**Entre** l'éditeur de Relais (« le Prestataire », TODO : raison sociale)
**et** Brévane Froid & Cuisine (« le Client »), assistée de Me Claire Dorval, administratrice judiciaire.

## 1. Objet
Relais donne un responsable à chaque dossier d'intervention et prépare la facture à partir du compte rendu, du contrat
et du tarif, jusqu'à la validation par un salarié du Client.

## 2. Périmètre de départ
- Agences : Île-de-France et Lyon. L'essai porte sur les deux ; l'abonnement se décide ensuite agence par agence.
- Lecture des exports des logiciels en place. **Relais n'écrit ni dans Sellsy, ni dans Sage, ni dans EBP.**
- Non compris : relances, chantiers et acomptes, contrôles d'étanchéité, reprise de bons papier en photo.

## 3. Prix
- **490 € HT par mois et par agence**, soit 11 760 € HT pour deux agences sur douze mois payants.
- **Chaque agence ne paie que si son propre essai passe le seuil d'achat** et que le Client l'accepte par écrit. Une seule agence
  retenue coûte 5 880 € HT sur douze mois payants.
- Les 30 premiers jours sont gratuits. Aucun frais de mise en service.
- Facturation mensuelle à terme échu. Le prix ne dépend ni du nombre d'utilisateurs, ni des sommes retrouvées.

## 4. Essai de 30 jours et preuve
1. Pour chacune des deux agences, le Client choisit un mois clos et fournit les exports de ce mois.
2. Relais rejoue **toutes les interventions terminées**, pas seulement celles qui ont été facturées.
3. La comptabilité du Client examine les écarts et décide lesquels sont réels.
4. Le bilan présente séparément les écarts confirmés, les erreurs en faveur du client final, les cas à revoir et les
   signalements à tort.

Le bilan est établi séparément pour chaque agence : le résultat de l'une ne compense pas celui de l'autre. Sans accord écrit du Client
pour une agence à la fin de l'essai, le contrat s'arrête pour elle et rien n'est dû. Le contenu du bilan et le seuil
d'achat conseillé sont décrits dans [`ESSAI-30-JOURS.md`](ESSAI-30-JOURS.md).

## 5. Durée et arrêt
Sans engagement : résiliable à tout moment, avec effet à la fin du mois en cours. Le Client reçoit alors ses données, ses
corrections et ses règles de tarif dans un format ouvert. Le Prestataire supprime ses copies sous 30 jours.

## 6. Contrôle humain
- Aucune facture et aucun message ne part sans la validation d'une personne désignée par le Client.
- L'IA comprend la dictée et rédige. Les montants sont calculés par des règles, chacune avec sa source.
- Chaque validation et chaque correction est signée et datée.
- Le Client reste responsable des factures qu'il émet.

## 7. Emploi
Le Prestataire ne demande aucune suppression de poste et n'en compte aucune dans les gains annoncés. Le Client informe
ses salariés, et consulte ses représentants du personnel si la loi l'exige, avant la mise en service.

## 8. Données personnelles
- Le Client est responsable de traitement, le Prestataire est sous-traitant. Un accord de sous-traitance conforme à
  l'article 28 du RGPD est annexé avant tout traitement de données réelles (TODO : annexe).
- Hébergement dans l'Union européenne.
- Pour chaque dictée, Relais transmet à un fournisseur de modèle d'IA : le texte dicté ; le nom et la ville du client du
  dossier ; le type, la marque et le modèle de la machine ; les familles de pièces ; jusqu'à 40 libellés et références du
  catalogue ; et, si la marque de la machine est inconnue, la liste des marques du catalogue. Relais n'ajoute aucun nom de
  salarié ou de contact, aucun autre client et aucun montant. Le texte dicté n'est pas filtré : ce que dit le technicien est
  transmis tel quel.
- Le fournisseur : son nom, son pays et ses conditions figurent
  dans l'annexe. Le Client peut refuser : Relais fonctionne alors sans IA, par règles.

## 9. Engagements et limites
- Le Prestataire corrige une règle fausse dès qu'elle est signalée et indique les dossiers concernés.
- Aucun gain n'est garanti. Les scénarios d'écarts vont de 33 à 95 k€ HT par an pour les deux agences, sans les contrôles
  d'étanchéité, avant abonnement et temps de contrôle. Le haut compte une unité pour chaque pièce dont le bon ne dit pas la quantité ;
  le bas ne valorise pas ces pièces dans les écarts positifs. La décote de 30 % appliquée réduit aussi les avoirs à rendre.
- Scénario prudent, 70 % des sommes dues encaissées et tous les trop-perçus rendus : 16 à 78 k€, soit 4 188 à 65 865 € après
  abonnement. En bas de cette fourchette, l'équilibre demande d'encaisser 66,1 % des sommes dues, et **Lyon seul est négatif :
  −9,0 k€ avant abonnement, −14,9 k€ après**. Paris garde 19,1 k€ après abonnement.
- Le temps de contrôle n'est jamais déduit. Calculs : [`db/MESURES.md`](../db/MESURES.md) et `db/verifier_business.py`.
- Niveau de service, plafond de responsabilité et assurance : TODO, avec l'avocat.

## 10. Entrée en vigueur
Le contrat prend effet à la signature des deux parties, après accord de Me Dorval. Les deux agences coûtent 11 760 € HT par an, plus que
le plafond de 10 k€ fixé pendant la sauvegarde. Ce plafond vise les investissements, et Relais est une charge mensuelle résiliable ;
mais Me Dorval valide les dépenses importantes : **son accord reste à obtenir**, même pour une seule agence.
Droit français.

| Pour le Client | Pour le Prestataire |
|---|---|
| Nom, qualité, date, signature | Nom, qualité, date, signature |
