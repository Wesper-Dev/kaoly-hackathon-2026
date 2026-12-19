# Projet de contrat Relais

**Document de démonstration.** Brévane est une entreprise fictive. À faire relire par un avocat avant tout usage réel.

**Entre** l'éditeur de Relais (« le Prestataire », TODO : raison sociale)
**et** Brévane Froid & Cuisine (« le Client »), assistée de Me Claire Dorval, administratrice judiciaire.

## 1. Objet
Relais donne un responsable à chaque dossier d'intervention et prépare la facture à partir du compte rendu, du contrat
et du tarif, jusqu'à la validation par un salarié du Client.

## 2. Périmètre de départ
- Agences : Île-de-France et Lyon. Le Client peut commencer par une seule.
- Lecture des exports des logiciels en place. **Relais n'écrit ni dans Sellsy, ni dans Sage, ni dans EBP.**
- Non compris : relances, chantiers et acomptes, contrôles d'étanchéité, reprise de bons papier en photo.

## 3. Prix
- **490 € HT par mois et par agence**, soit 11 760 € HT pour deux agences sur douze mois payants.
- Les 30 premiers jours sont gratuits. Aucun frais de mise en service.
- Facturation mensuelle à terme échu. Le prix ne dépend ni du nombre d'utilisateurs, ni des sommes retrouvées.

## 4. Essai de 30 jours et preuve
1. Le Client choisit un mois clos et fournit les exports de ce mois.
2. Relais rejoue **toutes les interventions terminées**, pas seulement celles qui ont été facturées.
3. La comptabilité du Client examine les écarts et décide lesquels sont réels.
4. Le bilan présente séparément les écarts confirmés, les erreurs en faveur du client final, les cas à revoir et les
   signalements à tort.

Sans accord écrit du Client à la fin de l'essai, le contrat s'arrête et rien n'est dû. Le contenu du bilan et le seuil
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
- Aucun gain n'est garanti. L'estimation de 33 à 95 k€ par an pour les deux agences, sans les contrôles
  d'étanchéité, est une hypothèse : 95 k€ en comptant une unité pour chaque pièce dont le bon ne dit pas la quantité, 33 k€
  sans ces pièces. Le scénario prudent donne 16 à 78 k€. Ni l'abonnement ni le temps de contrôle ne sont déduits. Le calcul est
  dans [`db/MESURES.md`](../db/MESURES.md).
- Niveau de service, plafond de responsabilité et assurance : TODO, avec l'avocat.

## 10. Entrée en vigueur
Le contrat prend effet à la signature des deux parties, après accord de Me Dorval si la dépense le requiert.
Droit français.

| Pour le Client | Pour le Prestataire |
|---|---|
| Nom, qualité, date, signature | Nom, qualité, date, signature |
