# Déroulé de la démonstration

Deux versions : une vidéo de moins de 2 minutes et une finale de 3 minutes. Même idée : un ancien bon montre le problème, puis
un dossier **vierge** montre que rien n'est figé. Voix en français ; sous-titres en anglais pour la vidéo.

## Avant de commencer

- Adresse : <https://box-node-32ded083df3fbd11-8765.on.boat.dev>. Elle ne s'endort pas, mais s'arrête le 20 décembre vers 02 h 56.
- Secours : <https://relais-6uz3.onrender.com>, avec l'IA aussi. L'ouvrir quelques minutes avant : après 15 minutes sans visite, le réveil prend environ
  une minute et efface les saisies. Chaque push sur `main` les efface aussi. Les deux adresses ne partagent pas leurs saisies.
- Application en ligne, dans Chrome, en navigation privée. Deux fenêtres : **téléphone** (390 px de large) et **bureau**.
- Avant chaque prise, remettre la démo à zéro :
  `curl -X POST -H "X-Relais-Reset: $RELAIS_RESET_JETON" https://box-node-32ded083df3fbd11-8765.on.boat.dev/api/demo/reset`. Le jeton se lit dans
  `~/relais.env`, sur la machine Boat ; Render a le sien, onglet **Environment**. Ne pas le montrer à l'écran. **Pas pendant le passage du
  public** : cela efface ses saisies. Si `PLAN-2026-0182` est déjà pris, cliquer « Un autre dépannage » à l'accueil ; les montants
  ci-dessous ne valent alors plus.
- Vérifier que l'IA répond. Si « Mode secours, sans IA » s'affiche, le dire au lieu de parler d'IA.
- La dictée est une **simulation** : dire « simulons ». Si le micro échoue, taper le texte.
- Ne jamais annoncer un montant avant qu'il soit à l'écran. Si le résultat surprend, commenter ce qui s'affiche.

## Les deux issues de `PLAN-2026-0182`

Lave-vaisselle Vulcane sous contrat Confort, dépannage prévu, aucune facture. Montants vérifiés sur l'API le 19/12/2026, en mode
secours ; **à revérifier avec l'IA** avant de tourner.

| Texte | Facture |
|---|---:|
| « Une pompe de vidange Vulcane 107 **remplacée**. Une heure sur place. **Ça marche.** Le client veut un devis pour une machine neuve. » | 126,01 € HT |
| « Une pompe de vidange Vulcane 107 **à commander**. Une heure sur place. **Panne non résolue.** Le client veut un devis pour une machine neuve. » | 0 € |

Tant que la facture n'est pas validée, on peut dicter à nouveau : le second compte rendu remplace le premier.

## Vidéo : moins de 2 minutes

Les phrases durent environ 91 secondes, mesurées avec une voix de synthèse. Couper les attentes au montage.

| Temps | Écran | Geste | Phrase dite |
|---|---|---|---|
| 0:00 | Bureau, `LY25-0646` | Montrer le compte rendu du 4 mars | « Chez Brévane, la présidente dit : "Je suis sûre qu'on facture tout ce qu'on fait." Le 4 mars, à Lyon, le technicien écrit qu'il a remplacé un compresseur. » |
| 0:12 | Même écran | « Révéler la facture d'origine » | « La facture est de 86 euros. Avec un compresseur, Relais propose 1 244 euros 52. Le bon ne dit pas combien : la quantité reste à confirmer. » |
| 0:25 | Même écran | Aucun | « Cette facture est déjà réglée. Voilà pourquoi Relais intervient avant l'envoi. » |
| 0:32 | Téléphone, `/t?dossier=PLAN-2026-0182` | Dicter la variante « à commander » | « Simulons un dépannage, encore sans facture. Une pompe de vidange Vulcane 107 à commander. Une heure sur place. Panne non résolue. Le client veut un devis pour une machine neuve. » |
| 0:45 | Téléphone | Comprendre, relire, « Confirmer » | « Le technicien relit et confirme. La pompe n'est pas posée : rien à facturer. » |
| 0:52 | Téléphone, rouvrir la même adresse | Dicter la variante « remplacée » **en entier**, devis compris, puis « Confirmer » (couper au montage) | « Même dossier, autre issue : la pompe est remplacée, ça marche. » |
| 0:58 | Bureau, `PLAN-2026-0182`, « Comptabilité » | Ouvrir la ligne de la pompe | « 126 euros 01. Le contrat couvre le déplacement et la main-d'œuvre, pas la pièce. L'IA lit le texte, des règles calculent. » |
| 1:09 | Même écran | « Valider la facture » | « Maxime valide. La validation est datée, au nom du profil choisi. » |
| 1:16 | Même écran, « Service devis » | « Je prends » | « Loïc prend le devis, Maxime garde le dossier. Le bureau voit les deux noms. » |
| 1:21 | Bureau, `/preuve`, avril 2026 | Montrer la mention Premium et les écarts | « En formule Premium, Relais relit aussi le passé. En avril, à Lyon : 54 écarts possibles sur 518 bons, et 16 trop-facturations possibles. » |
| 1:33 | Bureau, `/dirigeant` | Parcourir les six indicateurs | « Le dirigeant suit six indicateurs : factures émises, justesse, pièces, délais, devis et écarts signalés. » |
| 1:43 | Bureau, accueil | Aucun | « 30 jours gratuits, sur vos nouveaux dossiers. Ensuite, 299 ou 490 euros par mois et par agence, des prix à tester. » |
| 1:54 | Fin | | |

## Finale : 3 minutes

Préparer les deux fenêtres sur `PLAN-2026-0182`, dossier libre et non validé. C'est le juré qui choisit l'issue.

**Celui qui tape doit aussi écrire l'issue : « Ça marche » si la pompe est remplacée, « Panne non résolue » si elle reste à commander.**
Pompe remplacée sans issue écrite : Relais demande « Panne résolue ou non ? », bloque la confirmation, et 126,01 € ne sort pas. Même
question si le texte dit « à commander » et « Ça marche ». Si elle s'affiche, y répondre à l'écran. Vérifié en mode secours, pas avec l'IA.

| Temps | Écran et geste | Phrase dite |
|---|---|---|
| 0:00 | Bureau, `LY25-0646` | « Chez Brévane, la présidente dit : "Je suis sûre qu'on facture tout ce qu'on fait." » |
| 0:08 | Historique du dossier | « Le 4 mars, à Lyon, le technicien écrit qu'il a remplacé un compresseur. » |
| 0:16 | Révéler la facture d'origine | « La facture de 86 € HT est datée du 15 mars, le bon a été ressaisi le 18. » |
| 0:25 | Quantité à vérifier | « Avec un compresseur, Relais propose 1 244,52 € HT, mais le bon ne précise pas la quantité. » |
| 0:35 | Même écran | « Cette facture est déjà réglée, voilà pourquoi Relais intervient avant l'envoi. » |
| 0:42 | Téléphone et bureau, `PLAN-2026-0182` | « Simulons le dépannage du lave-vaisselle de cet autre hôtel, encore sans facture. » |
| 0:51 | Taper « Une pompe de vidange Vulcane 107 » | « À vous de choisir : la pompe est remplacée, ou reste à commander ? » |
| 1:01 | Ajouter l'état choisi, « Une heure sur place » et **l'issue : « Ça marche » ou « Panne non résolue »**, puis passer le clavier | « Tapez dans vos mots ce que le client demande en devis. » |
| 1:15 | **Vérifier que l'issue est écrite**, puis comprendre, relire | « Relais lit le texte, et Romain confirme la pièce, le temps et votre demande de devis. » |
| 1:25 | Confirmer, ouvrir la règle | « Le calcul suit le contrat Confort, qui couvre le déplacement et la main-d'œuvre. » |
| 1:34 | Selon l'écran | « Pompe posée, le catalogue donne 126,01 € HT. » **ou** « Pompe à commander, rien à facturer aujourd'hui. » |
| 1:43 | « Comptabilité » : valider, ou confirmer zéro | « Maxime valide ici et, si une facture est due, il l'émet lui-même dans EBP. » |
| 1:53 | « Service devis », « Je prends » | « Loïc prend le devis, Maxime garde le dossier, et le bureau voit les deux noms. » |
| 2:02 | `/preuve`, Lyon, avril 2026 | « En Premium, Relais relit un mois passé : sur 518 bons, 54 écarts possibles, et une facture probable retrouvée pour 52 autres. » |
| 2:12 | Les deux montants | « Sur 9 259 € à examiner, 5 752 € dépendent de quantités supposées. » |
| 2:20 | `LY26-1551`, révéler la facture d'origine | « Ici, le client a réglé une facture de 284 € HT pour un dépannage couvert. » |
| 2:28 | `/dirigeant`, les six indicateurs | « Le dirigeant suit six indicateurs, et l'essai gratuit les mesure sur ses nouveaux dossiers. » |
| 2:38 | Même écran | « Face aux 660 000 € de perte prévue, commençons par facturer juste, sans recruter. » |
| 2:48 | Accueil | « 30 jours gratuits, puis 299 ou 490 € HT par mois et par agence, des prix à tester. » |
| 3:00 | Fin | |

## D'où vient chaque chiffre

| Chiffre | Source |
|---|---|
| 518 bons, 54 écarts (9 259 €, dont 5 752 € à quantité supposée), 16, 73 et 52 | `db/MESURES.md`, « Le mois de preuve » |
| 86 € et 1 244,52 € HT ; passage du 4, facture datée du 15, bon saisi le 18 mars 2025 (date d'envoi inconnue) | `GET /api/dossiers/LY25-0646` |
| Facture `LY-F2025-00651` (bon `LY25-0646`) déjà réglée, le 27/03/2025 | `data/finance/factures_lyon_ebp.csv`, ligne 895 |
| 126,01 € et 0 € | `POST /api/dictee`, puis `POST /api/dossiers/PLAN-2026-0182/ticket` |
| 284 € HT, réglés le 10/06/2026, contrat Confort | `GET /api/dossiers/LY26-1551` ; `data/finance/factures_lyon_ebp.csv`, ligne 6476 |
| 660 000 € de perte prévue en 2026 | `data/documents/comptes_simplifies_2024-2026.md` |
| Les six indicateurs | Page `/dirigeant`, `db/MESURES.md`, « Indicateurs du dirigeant » |
| 299 et 490 € HT par mois et par agence, 30 jours gratuits sur les nouveaux dossiers | Notre offre, prix à tester : `docs/CONTRAT.md`, `docs/ESSAI-30-JOURS.md` |

## À ne pas dire

- « L'essai gratuit retrouve vos factures oubliées » : l'essai ne porte que sur les nouveaux dossiers. Relire le passé, c'est Premium.
- « Relais a obtenu ces chiffres » devant la page Dirigeant : elle montre la situation de départ, avant Relais. Les 98 % sont une cible à vérifier.
- « Nos clients paient 299 ou 490 € » : ces prix sont des hypothèses, aucun client ne les a validés.
- « Brévane a perdu 1 244 € » ou « 1 244 € dus » : la quantité n'est pas écrite sur le bon.
- « C'est signé » : le nom est choisi à l'écran. Dire « la validation est datée, au nom du profil choisi ».
- « 3 507 € à quantité écrite » : ce montant inclut des bons sans pièce. Dire « sans quantité supposée ».
- « 1 111 pièces perdues » : ce sont 1 111 mentions de pièces absentes du fichier des pièces, sur deux ans à Lyon. Le nombre
  d'unités est inconnu.
- « Jusqu'au règlement » au présent : Relais s'arrête à la validation de la facture. La suite est une ambition.
- Un pourcentage de justesse de l'IA : nous n'en avons pas de fiable.
