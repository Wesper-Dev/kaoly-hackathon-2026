# Projet de contrat Relais

**Document de démonstration.** Brévane est une entreprise fictive. À faire relire par un avocat avant tout usage réel.

**Entre** l'éditeur de Relais (« le Prestataire », TODO : raison sociale)
**et** Brévane Froid & Cuisine (« le Client »), assistée de Me Claire Dorval, administratrice judiciaire.

## 1. Objet
Relais donne un responsable à chaque dossier d'intervention et prépare la facture à partir du compte rendu, du contrat
et du tarif, jusqu'à la validation par un salarié du Client.

## 2. Périmètre
- Agences : Île-de-France et Lyon. **Chaque agence décide séparément** : essai, formule, arrêt.
- Lecture des exports des logiciels en place. **Relais n'écrit ni dans Sellsy, ni dans Sage, ni dans EBP.**
- Non compris : envoi des factures, relances, encaissement, chantiers et acomptes, contrôles d'étanchéité.

| | Essai, 30 jours | Essential | Premium |
|---|---|---|---|
| Comptes rendus dictés, tapés ou photographiés, lus par l'IA | Oui | Oui | Oui |
| Contrôle du contrat et du prix, préparation de la facture | Oui | Oui | Oui |
| Alertes sur les informations manquantes | Oui | Oui | Oui |
| Indicateurs de facturation sur les nouveaux dossiers | Oui | Oui | Oui |
| Demandes de devis : repérage et prise en charge | Oui, pour les mesurer | Non | Oui |
| **Audit de l'historique** : factures manquées, pièces absentes, trop-facturations | **Non** | **Non** | **Oui** |
| Garanties des fabricants : pièces à réclamer, demande préparée | Non | Non | Oui |
| Vue des deux agences ensemble | Non | Non | Oui |

Un **nouveau dossier** est une intervention dont le compte rendu est confirmé dans Relais après le début de l'essai ou de l'abonnement.

## 3. Prix
**Ces prix sont des hypothèses à tester, pas des tarifs validés par des clients.**

| HT | Par agence et par mois | Une agence, douze mois | Deux agences, douze mois |
|---|---:|---:|---:|
| Essential | **299 €** | 3 588 € | 7 176 € |
| Premium | **490 €** | 5 880 € | 11 760 € |

- Les 30 premiers jours sont gratuits. Aucun frais de mise en service.
- Facturation mensuelle à terme échu. Le prix ne dépend ni du nombre d'utilisateurs, ni des sommes retrouvées.
- Le Client peut changer de formule à la fin de chaque mois.

## 4. Essai gratuit de 30 jours
1. L'essai porte sur les **nouveaux dossiers uniquement**. Il ne recherche pas les anciennes factures manquées, ne corrige pas les anciens
   oublis et ne chiffre pas de récupération : cet audit fait partie de la formule Premium.
2. Le Client fournit ses clients, machines, contrats et tarifs. L'export des anciennes factures n'est pas demandé.
3. La comptabilité garde son circuit habituel en parallèle et valide chaque facture.
4. Toute erreur constatée sur un dossier de l'essai est montrée et expliquée au Client, y compris une erreur de Relais.
5. Le bilan donne, pour chaque agence, les six indicateurs décrits dans [`ESSAI-30-JOURS.md`](ESSAI-30-JOURS.md).

Sans accord écrit du Client pour une agence à la fin de l'essai, le contrat s'arrête pour elle et rien n'est dû. Une agence ne s'engage
jamais pour l'autre.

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
- Si le technicien photographie un bon papier, l'image entière est transmise à ce fournisseur, avec tout ce qui y est écrit : noms,
  téléphones, signature. Relais ne garde pas la photo.
- Le fournisseur : son nom, son pays et ses conditions figurent
  dans l'annexe. Le Client peut refuser : Relais fonctionne alors sans IA, par règles, et sans lecture de photo.

## 9. Engagements et limites
- Le Prestataire corrige une règle fausse dès qu'elle est signalée et indique les dossiers concernés.
- Aucun gain n'est garanti. Les cibles des six indicateurs sont des objectifs à vérifier, pas des résultats.
- **Formule Premium.** Sur douze mois d'historique, les scénarios d'écarts vont de 33 à 95 k€ HT pour les deux agences, sans les contrôles
  d'étanchéité, avant abonnement et temps de contrôle. Le haut compte une unité pour chaque pièce dont le bon ne dit pas la quantité ;
  le bas ne valorise pas ces pièces dans les écarts positifs. La décote de 30 % appliquée réduit aussi les avoirs à rendre.
- Scénario prudent, 70 % des sommes dues encaissées et tous les trop-perçus rendus : 16 à 78 k€, soit 4 188 à 65 865 € après
  un an de Premium. En bas de cette fourchette, l'équilibre demande d'encaisser 66,1 % des sommes dues, et **Lyon seul est négatif :
  −9,0 k€ avant abonnement, −14,9 k€ après**. Paris garde 19,1 k€ après abonnement.
- Récupérer d'anciens oublis ne se fait qu'une fois. Un ancien oubli peut aussi ne plus être facturable. L'audit signale les
  trop-perçus à rendre au même titre que les sommes manquées.
- Le temps de contrôle n'est jamais déduit. Calculs : [`db/MESURES.md`](../db/MESURES.md) et `db/verifier_business.py`.
- Niveau de service, plafond de responsabilité et assurance : TODO, avec l'avocat.

## 10. Entrée en vigueur
Le contrat prend effet à la signature des deux parties, après accord de Me Dorval. Pendant la sauvegarde, aucun investissement de plus de
10 k€ ne se fait sans son accord, et elle valide les dépenses importantes. Deux agences en Premium coûtent 11 760 € HT par an, au-dessus
de ce montant ; en Essential, 7 176 €, en dessous. Relais est une charge mensuelle résiliable, pas un investissement, mais **l'accord de
Me Dorval reste à obtenir dans tous les cas**.
Droit français.

| Pour le Client | Pour le Prestataire |
|---|---|
| Nom, qualité, date, signature | Nom, qualité, date, signature |
