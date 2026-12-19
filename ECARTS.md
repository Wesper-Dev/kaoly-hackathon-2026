# Écarts par rapport à SPEC.md

Une section par lot. Pour chaque écart : ce que dit la spec, ce qui a été fait, pourquoi.

## Lot A — Moteur

- **Lyon sur 24 mois, Paris sur 12** (§ 5 dit 12 pour les deux) : `LY25-0646` date de mars 2025, et les 1 721 factures
  sans référence se rapprochent sur tout l'historique. La base reste sous 25 Mo.
- **Pas de colonne `id_source`** : elle répétait `id`, qui est déjà l'identifiant du système source. `ligne_source` ajoutée.
- **Pas de table `facture_ligne`** : aucun export ne donne le détail des factures émises.
- **Tables d'écriture créées par l'API** (lot B), pas par `build_db.py`. `schema.sql` ne décrit que la lecture : il est
  écrit à la main et exécuté par `build_db.py`, pour n'avoir qu'une définition.
- **Tables `tarif`, `formule_contrat` et `meta` ajoutées** : tarifs et inclusions sont lus dans les documents de
  `data/documents/`, jamais recopiés dans le code.
- **`planning`** contient les passages planifiés. Les présences des techniciens ne sont pas chargées : rien ne les utilise.
- **Fichiers ajoutés** : `backend/relais/passage.py` (données d'un passage et leur lecture, pour garder `regles/` sans accès
  à la base hors du point d'entrée du § 13), `connecteurs/commun.py`, `connecteurs/rapprochement.py`, `db/mesurer.py`,
  `db/hypothese_annuelle.py`, `backend/relais/export_preuve.py` (tous les bons d'un mois en CSV, pour la comptable),
  `backend/relais/indicateurs.py` et `db/verifier_indicateurs.py` (six indicateurs du dirigeant).
- **Facture préparée** : champ `a_verifier` en plus, et lignes à 0 € pour montrer ce que le contrat inclut.
- **Rejeu** : « toutes les interventions terminées » inclut les clients absents, qui peuvent être facturés. Les
  passages annulés sont exclus.
- **Client absent lors d'un retour ou d'un contrôle** : les conditions prévoient le seul déplacement, les factures
  passées comptent davantage. Le moteur suit les conditions et classe ces bons « à revoir ».
- **Majoration de 50 % (samedi, astreinte)** non appliquée : la grille dit qu'elle n'est pas suivie dans les exports.
- **Compte rendu sur un passage annulé ou client absent** : le moteur garde l'état réel (rien, ou le seul déplacement).
  Si l'état saisi est faux, il faut le changer dans le système source ; Relais ne propose pas de réouverture.
- **Une correction se rattache à la source de la ligne**, qui nomme la ligne du catalogue, donc la référence exacte.
  Une même référence dictée deux fois fait une seule ligne.
- **La source d'une pièce incluse au contrat nomme aussi sa ligne du catalogue** : deux pièces incluses se corrigent
  séparément.
- **`charger_dossier` ne calcule plus la facture** (§ 13) : `lire_dossier` la calcule une seule fois, avec le ticket et les
  corrections. L'API renvoie toujours `facture_preparee`.
- **Une facture déjà émise et conforme reste jugée au prix de l'époque** : une correction de prix venue d'un autre dossier
  ne sert qu'aux dossiers encore à valider.
- **« Écart potentiel » à l'écran, `oublie` dans l'API** : la clé du § 13 est gardée pour ne pas casser les écrans.
- **Rapprochement limité à 75 jours** après le passage : 3 factures de Lyon à référence connue, sur 24 mois, sont parties
  plus tard.
- **Index et recherche** : seuls les index utilisés par une requête sont gardés, pour tenir sous 25 Mo. La recherche par
  texte parcourt la base (environ 60 ms mesurées).
- **Python 3.12 ou plus** est nécessaire pour `db/build_db.py` ; `uv run` s'en charge.
- **Contrats** : le registre ne garde que leur état actuel. Une formule changée en cours de route serait invisible.

## Lot B — IA et API

- **`facture_preparee_ligne` n'existe pas** (§ 5) : la facture validée est figée en un seul document JSON dans
  `facture_preparee`. Avant validation, rien n'est stocké : la facture est recalculée à chaque lecture, donc toujours à
  jour des corrections.
- **`intervention.etat` est mis à jour dans la copie de travail** (`facture_a_valider`, puis `facture_validee`) : la
  recherche, le responsable et la prochaine action restent justes sans règle en double.
- **« Je prends » ne change pas le responsable du dossier** : il ne prend que la demande de devis (`demande_devis.pris_par`). Le
  dossier garde son responsable (technicien, puis comptabilité), calculé depuis son état ; `dossier.responsable_id` n'existe
  donc pas. Sans demande de devis, « Je prends » répond 409, contrairement au § 2 qui commence par ce geste.
- **Route ajoutée : `GET /api/devis/en-attente`**, demandes sans preneur, la plus ancienne d'abord. Une demande redite garde sa
  date ; un nouveau compte rendu sans devis ne la retire pas.
- **Portée d'une correction** : une quantité ne vaut que dans son dossier ; un prix de pièce vaut pour la même ligne du
  catalogue, partout ; un autre prix vaut chez le même client. `qui-dautre` ne compte que les dossiers encore à valider.
- **Route ajoutée : `GET /api/catalogue?q=`**, demandée par la session pilote. Le ticket porte aussi `mode`,
  `motif_secours` et `pieces[].choix` (5 références au plus quand la dictée ne tranche pas).
- **`journal` ne garde que le mode de lecture de chaque dictée** (IA ou secours, et pourquoi), sans le texte dicté. Le
  reste est dans `evenement`.
- **`/preuve` renvoie les exemples, pas la liste `bons`** de `rejouer_mois` (jusqu'à 490 Ko).
- **`qui-dautre` soustrait deux totaux dans `memoire.py`** (avec et sans la correction) et additionne les écarts ; les
  totaux eux-mêmes viennent de `regles/`.
- **Aucune authentification, c'est voulu** (règlement : pas de mur de connexion). En contrepartie : `auteur` doit être un
  salarié en poste dans l'export RH ou un des quatre rôles de démonstration ; quantités et prix bornés ; totaux
  vérifiés avant enregistrement ; 60 écritures par minute et par adresse. La signature reste déclarée, pas prouvée.
  L'adresse est le dernier élément de `X-Forwarded-For`, ajouté par le proxy de l'hébergeur.
- **`RELAIS_DEMO`** (0 par défaut) : seule la valeur 1 autorise `POST /api/demo/reset` (sinon 403) et le remplacement de la copie
  de travail quand la base de départ est plus récente. Hors démonstration, les saisies ne sont jamais écrasées au démarrage.
- **`GET /a-facturer`** (absent de la spec) : la limite est la règle de clôture de `conditions_contrats_2026.md`, six semaines après
  l'intervention, dernier jour compris. Lyon a pourtant facturé jusqu'à 85 jours après : un bon hors délai n'est pas affiché, ni
  dit perdu. Un bon au montant douteux reste dans la file, avec son point à confirmer.
- **`RELAIS_RESET_JETON`** : s'il est défini, la remise à zéro exige l'en-tête `X-Relais-Reset` de même valeur, sinon 403. Sans
  cette variable, elle reste ouverte en démonstration, pour les essais locaux.
- **Qui valide ou corrige une facture** : le rôle « Comptabilité » ou un salarié en poste à la facturation, à la comptabilité, à la
  direction financière ou à la direction de l'agence de Lyon ; sinon 403. Le nom reste déclaré, pas prouvé : ce contrôle
  évite une erreur de profil, il n'arrête pas quelqu'un qui se ferait passer pour un autre.
- **Base occupée** : après 5 s d'attente, 503 « Réessayez dans un instant ».
- **Référence non dictée** : si le dossier cite déjà une seule pièce de cette famille, elle est proposée, et
  `a_confirmer` dit qu'elle vient du dossier et non de la dictée (cas de `LY25-0646`).
- **IA mesurée avec une vraie clé** (Anthropic, `claude-haiku-5-5`, 19/12/2026) : dix dictées orales inventées, nombres en
  lettres, 11 références attendues. Premier essai 7 sur 11, aucune fausse ; après correction, 11 sur 11 sur dix dictées
  nouvelles, 2,7 s en moyenne. Mode secours sur ces dernières : 10 sur 11. Petit échantillon, écrit par l'équipe et tapé, sans
  passer par le micro. OpenRouter reste testé avec des réponses HTTP simulées.
- **Vingt autres dictées, écrites par une autre session** (`claude-sonnet-5-5`, modèle conseillé) : 16 bons sur 20 sans écart, aucune
  pièce posée fausse ou manquée ; les quatre autres finissent en question à confirmer. Mode secours : 10 sur 20. Ces phrases
  ont servi à corriger les règles : ce n'est plus une mesure à l'aveugle.
- **Fournisseur injoignable** : trois essais de connexion de 2 s, appel abandonné après 12 s au total, puis mode secours
  (6,0 s mesurées sur une adresse muette). Une requête déjà partie n'est jamais renvoyée.
- **Glossaire du dossier** envoyé au modèle pour rattraper les mots déformés : nom et ville du client, marque et modèle de la
  machine, 40 références compatibles au plus, sans prix ni nom de personne. « Site » est la ville : la base n'a pas d'autre nom
  de site. Un numéro que la dictée ne contient pas est ignoré, même si le modèle le propose. Machine non identifiée
  (5 978 bons lyonnais sur 12 989) : les sept marques et les 40 pièces les plus posées. Essai réel sur treize dictées déformées,
  écrites par l'équipe : 12 sur 13, la dernière en question. Le secours (10 sur 13) ne rapproche que la marque et « cent », pas
  les noms de pièces.
- **Marques reconnues à l'oral** : liste des sept marques dans `ia.py` ; un test échoue si le catalogue en gagne une.
- **Correction rattachée à la référence exacte** : deux joints de même libellé ne se corrigent plus ensemble.
- **Points à confirmer** : ticket et facture refusés (409) tant qu'il en reste dans `a_confirmer`. L'écran retire ceux que
  le technicien coche ; le serveur ne vérifie pas comment ils ont été réglés.
- **`POST /facture/valider` exige `empreinte`** (absent des § 6 et 7) : celle de la facture affichée. Si la facture a changé entre
  la lecture et la signature, 409. `corriger` renvoie aussi `portee`, et `corriger/apercu` la donne sans rien enregistrer.
- **Points à vérifier** : la validation attend les codes réglés (`points_regles`), sinon 409. Le serveur contrôle qu'ils sont
  tous déclarés, pas qu'ils ont vraiment été vérifiés ; ils sont notés dans la ligne de temps.
- **Le texte prime sur l'IA** : négation, exclusion (« pas le compresseur », « sauf la sonde »), travail annulé ou reporté, futur,
  doute, commande ferme ou quantité impossible dits en toutes lettres sortent la pièce de `pieces`, même si le modèle la dit
  posée. Une tournure que les règles ne connaissent pas ne dément pas le modèle.
- **Quantité et durée proposées par le modèle** : une valeur que la dictée ne contient pas n'entre pas dans le ticket. Celle du
  texte la remplace et devient un point à confirmer ; sans durée dans le texte, la durée reste vide. « Toute la matinée » est
  donc à chiffrer à la main. Une addition de plusieurs durées dites est gardée, à confirmer.
- **Devis refusé** : ne crée pas de demande, même si le modèle en propose une.
- **Bon annulé** : un ticket est gardé, mais le dossier reste clos, sans facture. **Client absent déjà facturé** : ni
  correction ni nouvelle validation.
- **Suivi client, facture structurée, paiement** : ajoutés après la spec, à la demande de la session pilote.
- **Suivi** : le lien est signé (HMAC, `RELAIS_SECRET`), avec un secret de démonstration public tant que la variable est
  vide ; `/api/sante` le dit. Le lien n'expire pas. Les autres routes restent publiques : il protège la page du client,
  pas les données.
- **Facture structurée** : brouillon, non transmis à une plateforme agréée. SIREN et numéro de TVA de Brévane absents
  des exports ; son nom et ses villes viennent de `documents/organigramme.md`, recopiés dans le code. La date est celle de
  la validation, le numéro est provisoire.
- **Paiement** : Stripe en mode test seulement, testé avec des réponses HTTP simulées, jamais avec une vraie clé de test.
  Pas de webhook : `GET /paiement` relit Stripe (toutes les 5 secondes au plus par dossier) et peut donc écrire dans le
  dossier. Ces lectures sont limitées à 60 par minute et par adresse. État `paye` ajouté.

## Lot C — Écrans

- **« Je suis »** : la spec demande un nom et interdit les comptes. Quatre personnes fictives de `data/rh/salaries.csv`
  sont proposées, une par métier. Le nom n'est pas modifiable : l'API refuse un auteur absent de l'export RH. Valider et corriger une facture
  sont réservés à la comptabilité ; sans comptes, un bouton change de profil en un clic : c'est un garde-fou, pas une sécurité.
- **Page Dirigeant** : les six tuiles ne suivent pas l'ordre de l'API : les deux qui ont une courbe ferment la marche, pour des rangées pleines.
  Les mois de moins de six semaines sont en pointillé, un mois non mesurable laisse un trou.
- **« Essential » et « Premium »** : ce sont les formules de Relais, sans lien avec les contrats d'entretien `Essentiel`, `Confort` et `Premium` des clients.
- **Mois de `/preuve`** : `2026-04` par défaut, fixé dans `Preuve.tsx` (décision de la session pilote, conseil du lot A).
  Les autres mois clos, calculés depuis `date_base` moins six semaines, restent au choix.
- **Facture d'origine** : son montant est masqué jusqu'au clic, mais la ligne de temps cite déjà son numéro et sa date.
- **Bon de démonstration** : `LY25-0646` est le seul identifiant écrit dans l'interface (deux liens de l'accueil). Aucun montant n'y est écrit.
- **Machine et contrat** : l'API ne donne pas de date par information. L'écran affiche la source et la date de l'export.
- **`127.0.0.1` dans `vite.config.ts` et `playwright.config.ts`** (§ 10, critère 7) : outils de développement seulement. `src/` n'appelle que `/api`.
- **Points à vérifier** : Confirmer et Valider restent désactivés tant qu'un point n'est pas coché. L'écran
  envoie à l'API les codes des points de facture cochés (`points_regles`).
- **Accueil** : la saisie part de `PLAN-2026-0182`, puis du premier dépannage ou retour planifié encore libre ; `LY25-0646` ne sert qu'à montrer un cas réel.
  Deux personnes qui ouvrent le même dossier au même instant peuvent encore le remplir toutes les deux : la dernière dictée l'emporte, et la facture demande une relecture.
- **Remise à zéro** : plus de bouton à l'écran ; la route reste pour les tests.
- **Paiement** : écran testé avec des réponses simulées, jamais avec une vraie clé de test Stripe.
- **Facture structurée** : l'écran ajoute à la mention demandée que le SIREN et le numéro de TVA de Brévane restent à compléter.
- **« Qui d'autre ? »** : la route existe, pas l'écran. Décision prévue à 15h00 (§ 11).
- **Micro** : reconnaissance vocale du navigateur, donc absente de Firefox et soumise à HTTPS. Selon le navigateur, la voix
  peut être traitée par les serveurs de son éditeur. Le champ de texte est toujours là.
  Le témoin de niveau est continu sur Chrome et Edge d'ordinateur. Sur téléphone et dans Safari, ouvrir le micro en même temps peut priver la
  reconnaissance de son : il ne s'ouvre qu'après l'avoir coupée, trois secondes, pour dire ce qui ne marche pas. Testé avec un micro et une reconnaissance simulés.

## Lot D — Mise en ligne

- **Dossier `docker/` ajouté** (§ 4 ne le prévoit pas) : script de démarrage, page d'attente et test de l'image.
- **Page d'attente** si l'API, la base ou les écrans manquent dans l'image. `/api/sante` répond alors
  `"etat": "attente"` et nomme ce qui manque ; les autres routes `/api` répondent 503. Si les trois sont présents
  mais que l'API plante, le conteneur s'arrête : Render garde la version précédente.
- **La copie de travail vit dans `/travail`**, hors du dépôt. Elle repart de zéro à chaque démarrage si `RELAIS_DEMO=1` ;
  sinon elle est gardée, et créée seulement si elle manque.
- **`docs/CONTRAT.md`, `docs/DEPLOIEMENT.md` et `.github/workflows/ci.yml` ajoutés** à la demande de la session pilote.
