# Déroulé de la vidéo (moins de 2 minutes)

Un seul dossier, `LY25-0646`, suivi d'un métier à l'autre. Voix en français ; prévoir des sous-titres en anglais.
Les phrases durent environ 90 secondes, mesurées avec une voix de synthèse : il reste une vingtaine de secondes pour les gestes.

## Avant de tourner

- Ouvrir l'application en ligne dans Chrome, en navigation privée. Deux fenêtres : **téléphone** (390 px de large) et **bureau**.
- Accueil, « Remettre la démonstration à zéro ». À refaire avant chaque prise.
- Vérifier que l'IA répond. Si le bandeau « Mode secours, sans IA » s'affiche, ne pas dire « l'IA » : corriger la clé d'abord.
- Autoriser le micro. S'il échoue, taper le texte et dire « il tape ».
- Faire une prise à blanc et chronométrer. Couper les attentes au montage, sans accélérer l'écran.

## Plan par plan

| Temps | Écran | Geste | Phrase dite |
|---|---|---|---|
| 0:00 | Bureau, accueil | Aucun | « Chez Brévane, à Lyon, 1 111 pièces écrites sur un bon n'ont jamais été saisies. Le travail est fait, la trace se perd entre deux métiers. Relais suit le dossier d'un métier à l'autre. » |
| 0:13 | Téléphone, `/t?dossier=LY25-0646`, « Technicien » | Appuyer sur « Parler », dicter | « Un compresseur hermétique remplacé, référence COMP-KAL-100, une heure sur place, ça marche. Le client veut un devis pour changer la vitrine. » |
| 0:25 | Téléphone, « Ce que Relais a compris » | « Comprendre le compte rendu », montrer pièce, durée et devis, puis « Confirmer » | « L'IA a compris la pièce, la durée et la demande de devis. Le technicien relit et confirme. L'IA ne calcule aucun montant. » |
| 0:36 | Bureau, `/d/LY25-0646`, « Comptabilité » | Ouvrir les trois lignes, puis « Révéler la facture d'origine » | « Déplacement : zéro, c'est un retour. Main-d'œuvre : une heure, 86 euros. Compresseur : 1 158 euros 52, au prix du catalogue. Chaque ligne montre sa règle. Total : 1 244 euros 52. À l'époque, la facture était de 86 euros. » |
| 0:57 | Même écran | « Valider la facture » | « La comptabilité valide, et c'est signé. Rien ne part tout seul chez le client. » |
| 1:03 | Même écran, « Service devis » | « Je prends » | « Le service devis clique "Je prends". Le dossier a un responsable, et tout le monde le voit. » |
| 1:10 | Même écran, puis téléphone | « Lien de suivi pour le client », ouvrir l'adresse sur le téléphone | « Le client suit son dossier sur son téléphone, sans compte et sans montant. » |
| 1:17 | Bureau, `/preuve`, avril 2026 | Montrer les deux montants, puis descendre jusqu'aux 518 bons | « Pour vérifier, nous avons recalculé tout avril à Lyon : 518 bons. 54 sont à contrôler. 3 507 euros d'écarts potentiels quand la quantité est écrite, 5 752 quand elle est supposée. Des pistes, pas des pertes prouvées. » |
| 1:36 | Bureau, accueil | Aucun | « Relais coûte 490 euros par mois et par agence. Notre hypothèse pour Brévane : entre 39 000 et 101 000 euros d'écarts par an. C'est une estimation, pas une promesse. Relais : chaque dossier a quelqu'un. » |
| 1:52 | Fin | | |

## D'où vient chaque chiffre

| Chiffre | Source |
|---|---|
| 1 111 pièces écrites et jamais saisies | `db/MESURES.md`, « La base ». Toutes sont à Lyon |
| 518 bons, 54 écarts potentiels, 3 507 € et 5 752 € HT | `db/MESURES.md`, « Le mois de preuve » |
| 39 à 101 k€ par an | `db/MESURES.md`, « Hypothèse annuelle » : 39 268 € et 100 944 € HT, après décote de 30 % |
| 86 €, 1 158,52 €, 1 244,52 € HT | **Pas dans `MESURES.md`** : calculés à l'écran, `GET /api/dossiers/LY25-0646` |
| 490 € HT par mois et par agence | **Pas une mesure** : notre prix, `docs/CONTRAT.md` |

## À ne pas dire

- « Brévane a perdu 1 244 € » : le bon d'origine ne dit pas combien de compresseurs ont été posés. Relais en compte un.
- « Pertes » ou « oublis » pour les montants d'avril : ce sont des écarts potentiels, à contrôler.
- Un pourcentage de justesse de l'IA : nous n'en avons pas mesuré de fiable.
