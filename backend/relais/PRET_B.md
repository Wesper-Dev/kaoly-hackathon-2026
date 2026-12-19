# Lot B : API prête (vraies données, vrais calculs)

Lancer depuis la racine de `relais/` : `uv run --project backend uvicorn relais.api:app --port 8765`

**Proxy Vite : viser `http://127.0.0.1:8765`, pas `localhost`.** Sur ce Mac, un autre serveur occupe 8765 en IPv6.

- Les écritures (ticket, valider, prendre) renvoient le dossier complet à jour. `corriger` renvoie `{correction, dossier}`.
- `GET /dossiers` renvoie une liste. `maj` change à chaque écriture : relire `GET /dossiers/{id}` chaque seconde suffit pour le direct.
- En plus du § 6 : `dossier.ticket`, `ticket.mode` (`ia` ou `secours`, à afficher), `facture_preparee.etat/validee_par/validee_le`.
- `contrat`, `facture_historique`, `facture_preparee`, `demande_devis` et `ticket` peuvent être `null`.
- `ticket.pieces[].choix` : au plus 5 références, les plus posées sur ce genre de machine d'abord, quand `reference` vaut `null`. Pour le reste : `GET /api/catalogue?q=`.
- `responsable` : `{id, nom, role}`, jamais modifié par « Je prends ». Le preneur du devis est dans `demande_devis.pris_par` et `pris_le`.
- `GET /a-facturer?agence=` : bons sans facture rattachée encore dans les six semaines, la plus proche échéance d'abord, avec montant calculé, jours restants, responsable et points à confirmer ; totaux `total`, `urgent` (7 jours ou moins), `a_confirmer`. « Aujourd'hui » est la date de l'export.
- `GET /a-facturer/trop-factures?agence=` : factures non réglées, facturées comme hors contrat à un client sous contrat.
- `GET /indicateurs?agence=&periode=` : six indicateurs et leur série sur douze mois. `agence` : `lyon`, `idf` ou vide (les deux) ; `periode` : `annee` (défaut) ou `AAAA-MM` dans les douze derniers mois, sinon 422. Calculés à la construction de la base.
- `GET /preuve/export.csv?agence=&mois=` : tous les bons du mois, un par ligne, en téléchargement (`;`, virgule décimale, lisible par Excel) ; mêmes contrôles que `/preuve` (422).
- `GET /devis/en-attente` : demandes sans preneur, la plus ancienne d'abord : `[{dossier, agence, client: {id, nom, ville}, objet, transmise_le}]`. `POST /devis/prendre` : 409 sans demande ou si un autre l'a prise.
- `ligne.correction` : qui a corrigé, quand, pourquoi, même si la correction vient d'un autre dossier.
- `facture_preparee.a_verifier` : doutes du moteur à afficher, à régler avant de valider.
- `auteur` : salarié en poste (nom exact de l'export RH) ou rôle « Technicien », « Comptabilité », « Service devis », « Service client » ; sinon 422.
- 60 écritures par minute et par adresse (`RELAIS_ECRITURES_PAR_MINUTE`, lue au lancement), dictées comprises ; au-delà, 429. `POST /demo/reset` : 403 si `RELAIS_DEMO` ne vaut pas 1 (0 par défaut), ou si `RELAIS_RESET_JETON` est défini et que l'en-tête `X-Relais-Reset` n'a pas cette valeur.
- Valider ou corriger une facture : 403 hors comptabilité (profil « Comptabilité » ou poste de facturation). Base occupée : 503, réessayer.
- **Suivi client** : `POST /dossiers/{id}/suivi/lien` (sans corps) renvoie `adresse`, à ouvrir telle quelle ; la page lit `GET /api/suivi/{jeton}`. `derniere_etape`, `prochaine_etape`, `machine` et `devis` peuvent être `null`. Jeton faux : 404.
- **Facture structurée** : `GET /dossiers/{id}/facture/export.xml` télécharge un brouillon de facture structurée, non transmis à une plateforme agréée. 409 avant validation.
- **Paiement (mode test)** : `POST /dossiers/{id}/paiement/lien` (sans corps) et `GET /dossiers/{id}/paiement` renvoient `{"etat", "mode": "test", "session_id", "url", "montant_ttc", "paye_le"}`, avec `etat` parmi `aucun`, `en_attente`, `expire`, `paye`. 409 si la facture n'est pas validée ou déjà réglée, 502 si Stripe échoue, 503 sans clé `sk_test_` (réponses ci-dessous : aucune clé sur ce serveur).
- Après paiement, Stripe renvoie le client sur sa page de suivi. Le dossier ne passe à `paye` que lorsqu'un écran appelle `GET /dossiers/{id}/paiement`.
- `GET /sante` : `paiement` vaut `inactif` ou `actif (mode test)` ; `suivi` vaut `secret de démonstration` ou `secret configuré`.
- **Points à confirmer** : `POST /ticket` et `/facture/valider` répondent 409 tant que `ticket.a_confirmer` n'est pas vide ; l'écran renvoie la liste sans les points réglés. Une quantité nulle, négative ou de plus de 1 000 retire la pièce du ticket et devient un point à confirmer.
- **Signature** : `POST /facture/valider` exige `empreinte`, lue dans `facture_preparee.empreinte` ; 409 « La facture a changé, relisez-la » si elle a changé, 422 si elle manque.
- **Portée d'une correction** : `POST /facture/corriger/apercu` (même corps que `corriger`, n'enregistre rien) et `corriger` renvoient `portee` : `{nombre, total_avant, total_apres, ecart, euros_en_jeu}`, autres dossiers à valider seulement.
- **Points à vérifier** : `POST /facture/valider` attend aussi `points_regles`, la liste des `code` de `facture_preparee.a_verifier` que la personne a vérifiés ; 409 s'il en manque un. Ces points sont notés dans l'événement de validation.
- Ticket sur un bon annulé, une visite préventive ou une installation : enregistré, dossier `clos`, motif dans `facture_preparee.motif`. Client absent déjà facturé : correction et validation refusées (409).
- `GET /dossiers/{id}/paiement` : 60 lectures par minute et par adresse (429), état relu chez Stripe toutes les 5 secondes au plus.
- Erreurs : 403, 404, 409, 422, 429, 502 ou 503 avec `{"detail": "texte français"}`. Dates écrites par Relais en ISO avec fuseau (UTC).
- `RELAIS_DB` : copie de travail (par défaut dans le dossier temporaire du système). La base de départ n'est jamais modifiée.
- Réponses ci-dessous obtenues sur le serveur lancé, dans cet ordre, après `POST /demo/reset` ; les plus longues sont coupées.



## GET /api/sante

Réponse 200 :
```json
{
 "etat": "ok",
 "version": "0.1.0",
 "date_base": "2026-12-01",
 "mode_ia": "secours",
 "suivi": "secret de démonstration",
 "paiement": "inactif"
}
```

## GET /api/dossiers?q=ambre&agence=lyon

Réponse 200 :
```json
[
 {
  "id": "PLAN-2026-0177",
  "agence": "lyon",
  "etat": "planifie",
  "type": "depannage",
  "date": "2026-12-05",
  "maj": "2026-12-05",
  "client": {
   "id": "411LY1842",
   "nom": "Le du Port Centre 37",
   "ville": "Caluire-et-Cuire"
  },
  "machine": {
   "id": "EQ-274912",
   "type": "Chambre froide négative",
   "marque": "Kalda",
   "modele": "KAL-CF720",
   "source": "parc/parc_equipements.csv, ligne 24989"
  },
  "prochaine_action": {
   "libelle": "Faire l'intervention et dicter le compte rendu",
   "role": "technicien"
  }
 },
 {
  "id": "PLAN-2026-0031",
  "agence": "lyon",
  "etat": "planifie",
  "type": "revisite",
  "date": "2026-12-04",
  "maj": "2026-12-04",
  "client": {
   "id": "411LY1704",
   "nom": "MAISON MOREL NORD 54",
   "ville": "Lyon 6e"
  },
  "machine": {
   "id": "EQ-272478",
   "type": "Chambre froide positive",
   "marque": "Kalda",
   "modele": "KAL-CF753",
   "source": "parc/parc_equipements.csv, ligne 24641"
  },
  "prochaine_action": {
   "libelle": "Faire l'intervention et dicter le compte rendu",
   "role": "technicien"
  }
 },
 {
  "id": "PLAN-2026-0178",
  "agence": "lyon",
  "etat": "planifie",
  "type": "depannage",
  "date": "2026-12-04",
  "maj": "2026-12-04",
  "client": {
   "id": "411LY0276",
   "nom": "CHEZ RITAL NORD 41",
   "ville": "Lyon 4e"
  },
  "machine": {
   "id": "EQ-246435",
   "type": "Chambre froide positive",
   "marque": "Kalda",
   "modele": "KAL-CF386",
   "source": "parc/parc_equipements.csv, ligne 20921"
  },
  "prochaine_action": {
   "libelle": "Faire l'intervention et dicter le compte rendu",
   "role": "technicien"
  }
 },
 {
  "id": "PLAN-2026-0131",
  "agence": "lyon",
  "etat": "planifie",
  "type": "preventive",
  "date": "2026-12-03",
  "maj": "2026-12-03",
  "client": {
   "id": "411LY0528",
   "nom": "LE ZINC DES SPORTS GARE 88",
   "ville": "Écully"
  },
  "machine": {
   "id": "EQ-251070",
   "type": "Chambre froide positive",
   "marque": "Kalda",
   "modele": "KAL-CF416",
   "source": "parc/parc_equipements.csv, ligne 21583"
  },
  "prochaine_action": {
   "libelle": "Faire l'intervention et dicter le compte rendu",
   "role": "technicien"
  }
 },
 {
  "id": "PLAN-2026-0181",
  "agence": "lyon",
  "etat": "planifie",
  "type": "depannage",
  "date": "2026-12-03",
  "maj": "2026-12-03",
  "client": {
   "id": "411LY2122",
   "nom": "LE LE CELTIC NORD 12",
   "ville": "Lyon 1er"
  },
  "machine": {
   "id": "EQ-294989",
   "type": "Chambre froide positive",
   "marque": "Kalda",
   "modele": "KAL-CF260",
   "source": "parc/parc_equipements.csv, ligne 27857"
  },
  "prochaine_action": {
   "libelle": "Faire l'intervention et dicter le compte rendu",
   "role": "technicien"
  }
 },
 {
  "id": "PLAN-2026-0055",
  "agence": "lyon",
  "etat": "planifie",
  "type": "revisite",
  "date": "2026-12-02",
  "maj": "2026-12-02",
  "client": {
   "id": "411LY0946",
   "nom": "Self Lycée Jean Moulin Sud 12",
   "ville": "Lyon 9e"
  },
  "machine": {
   "id": "EQ-258996",
   "type": "Chambre froide négative",
   "marque": "Polarys",
   "modele": "POL-CF800",
   "source": "parc/parc_equipements.csv, ligne 22715"
  },
  "prochaine_action": {
   "libelle": "Faire l'intervention et dicter le compte rendu",
   "role": "technicien"
  }
 },
 {
  "id": "PLAN-2026-0100",
  "agence": "lyon",
  "etat": "planifie",
  "type": "preventive",
  "date": "2026-12-02",
  "maj": "2026-12-02",
  "client": {
   "id": "411LY1916",
   "nom": "CHEZ MARCEL SUD 47",
   "ville": "Givors"
  },
  "machine": {
   "id": "EQ-276026",
   "type": "Chambre froide positive",
   "marque": "Kalda",
   "modele": "KAL-CF274",
   "source": "parc/parc_equipements.csv, ligne 25148"
  },
  "prochaine_action": {
   "libelle": "Faire l'intervention et dicter le compte rendu",
   "role": "technicien"
  }
 },
 {
  "id": "PLAN-2026-0111",
  "agence": "lyon",
  "etat": "planifie",
  "type": "preventive",
  "date": "2026-12-02",
  "maj": "2026-12-02",
  "client": {
   "id": "411LY1968",
   "nom": "Chez Sauvage Sud 72",
   "ville": "Lyon 6e"
  },
  "machine": {
   "id": "EQ-277216",
   "type": "Chambre froide négative",
   "marque": "Inoxa",
   "modele": "INO-CF870",
   "source": "parc/parc_equipements.csv, ligne 25318"
  },
  "prochaine_action": {
   "libelle": "Faire l'intervention et dicter le compte rendu",
   "role": "technicien"
  }
 },
 {
  "id": "LY26-5484",
  "agence": "lyon",
  "etat": "clos",
  "type": "revisite",
  "date": "2026-11-30",
  "maj": "2026-11-30",
  "client": {
   "id": "411LY0522",
   "nom": "Le des Halles Bis 76",
   "ville": "Vaulx-en-Velin"
  },
  "machine": {
   "id": null,
   "type": "la chambre froide réserve",
   "marque": null,
   "modele": null,
   "source": "interventions/interventions_lyon.csv, ligne 12855"
  },
  "prochaine_action": {
   "libelle": "Aucune : rien à facturer",
   "role": "comptabilite"
  }
 },
 {
  "id": "LY26-5594",
  "agence": "lyon",
  "etat": "facture_a_valider",
  "type": "depannage",
  "date": "2026-11-30",
  "maj": "2026-11-30",
  "client": {
   "id": "411LY0284",
   "nom": "Cuisine centrale Tour Horizon Centre 83",
   "ville": "Lyon 5e"
  },
  "machine": {
   "id": "EQ-246671",
   "type": "Chambre froide positive",
   "marque": "Inoxa",
   "modele": "INO-CF683",
   "source": "parc/parc_equipements.csv, ligne 20955"
  },
  "prochaine_action": {
   "libelle": "Valider la facture",
   "role": "comptabilite"
  }
 },
 {
  "id": "LY26-5640",
  "agence": "lyon",
  "etat": "facture_a_valider",
  "type": "depannage",
  "date": "2026-11-30",
  "maj": "2026-11-30",
  "client": {
   "id": "411LY0942",
   "nom": "Hôtel Le Ambre Nord 59",
   "ville": "Lyon 3e"
  },
  "machine": {
   "id": null,
   "type": "la plonge cuisine",
   "marque": null,
   "modele": null,
   "source": "interventions/interventions_lyon.csv, ligne 12919"
  },
  "prochaine_action": {
   "libelle": "Valider la facture",
   "role": "comptabilite"
  }
 },
 {
  "id": "LY26-5649",
  "agence": "lyon",
  "etat": "facture_a_valider",
  "type": "depannage",
 
... (coupé)
```

## GET /api/dossiers/LY25-0646

Réponse 200 :
```json
{
 "id": "LY25-0646",
 "agence": "lyon",
 "etat": "facture_a_valider",
 "type": "revisite",
 "date": "2025-03-04",
 "maj": "2025-03-18",
 "client": {
  "id": "411LY1880",
  "nom": "Grand Hôtel Ambre Nord 3",
  "ville": "Lyon 1er"
 },
 "machine": {
  "id": null,
  "type": "la vitrine réfrigérée sous-sol",
  "marque": null,
  "modele": null,
  "source": "interventions/interventions_lyon.csv, ligne 1072"
 },
 "prochaine_action": {
  "libelle": "Valider la facture",
  "role": "comptabilite"
 },
 "contrat": null,
 "responsable": {
  "id": "E152",
  "nom": "Maxime Rodriguez",
  "role": "comptabilite"
 },
 "evenements": [
  {
   "type": "demande",
   "date": "2025-02-21",
   "auteur": "Grand Hôtel Ambre Nord 3",
   "texte": "la vitrine pâtisserie est à 12° depuis ce matin !!",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "intervention",
   "date": "2025-03-04",
   "auteur": "Romain Maillard",
   "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "facture",
   "date": "2025-03-15",
   "auteur": null,
   "texte": "Facture LY-F2025-00651 émise",
   "source": "finance/factures_lyon_ebp.csv, ligne 895"
  },
  {
   "type": "saisie",
   "date": "2025-03-18",
   "auteur": null,
   "texte": "Bon papier ressaisi au bureau",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  }
 ],
 "planning": null,
 "facture_historique": {
  "numero": "LY-F2025-00651",
  "total_ht": 86,
  "date": "2025-03-15",
  "rapprochement": "reference"
 },
 "facture_preparee": {
  "total_ht": 1244.52,
  "tva": 248.9,
  "total_ttc": 1493.42,
  "bloquee": false,
  "motif": null,
  "a_verifier": [
   {
    "code": "QUANTITE_SUPPOSEE",
    "texte": "Quantité de pièce non écrite : une seule est comptée."
   }
  ],
  "lignes": [
   {
    "reference": null,
    "libelle": "Déplacement",
    "quantite": 1,
    "prix_unitaire": 0,
    "montant": 0,
    "regle": {
     "code": "DEPLACEMENT_RETOUR",
     "texte": "Le déplacement d'un retour n'est jamais refacturé. Aucun contrat au 04/03/2025.",
     "source": "documents/conditions_contrats_2026.md, « Retours (revisites) »"
    },
    "extrait_dictee": null,
    "id": 1
   },
   {
    "reference": null,
    "libelle": "Main-d'œuvre",
    "quantite": 1,
    "prix_unitaire": 86,
    "montant": 86,
    "regle": {
     "code": "MO_HORS_CONTRAT",
     "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum. Aucun contrat au 04/03/2025.",
     "source": "documents/grille_tarifaire_2026.md, « Main-d'œuvre facturée par demi-heure entamée, une heure minimum » ; documents/grille_tarifaire_2026.md, ligne 8"
    },
    "extrait_dictee": null,
    "id": 2
   },
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "prix_unitaire": 1158.52,
    "montant": 1158.52,
    "regle": {
     "code": "PIECE_CATALOGUE",
     "texte": "Pièce posée, au prix de vente du catalogue. Aucun contrat au 04/03/2025.",
     "source": "documents/grille_tarifaire_2026.md, « Pièces : prix de vente du catalogue » ; stock/catalogue_pieces.csv, ligne 27"
    },
    "extrait_dictee": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
    "id": 3
   }
  ],
  "etat": "a_valider",
  "validee_par": null,
  "validee_le": null
 },
 "demande_devis": null,
 "ticket": null
}
```

## POST /api/dictee

Avec IA : `LLM_PROVIDER=anthropic`, `LLM_MODEL=claude-sonnet-5-5` (modèle conseillé) et `LLM_API_KEY`. Sans ces trois variables : mode secours.

Corps : `{"texte":"J'ai remplacé le compresseur, une heure, ça marche. Le client veut un devis pour une vitrine neuve.","intervention_id":"LY25-0646"}`

Réponse 200 :
```json
{
 "mode": "secours",
 "motif_secours": "Aucune clé d'IA configurée",
 "pieces": [
  {
   "reference": "COMP-KAL-100",
   "libelle": "Compresseur hermétique Kalda 100",
   "quantite": 1,
   "confiance": 1,
   "extrait": "J'ai remplacé le compresseur",
   "choix": []
  }
 ],
 "pieces_a_commander": [],
 "duree_heures": 1,
 "resolu": true,
 "demande_devis": {
  "objet": "Une vitrine neuve"
 },
 "a_confirmer": [
  "Référence COMP-KAL-100 reprise du dossier, non dictée"
 ]
}
```

## GET /api/catalogue?q=compresseur%20kalda

Réponse 200 :
```json
[
 {
  "reference": "COMP-KAL-100",
  "libelle": "Compresseur hermétique Kalda 100"
 },
 {
  "reference": "COMP-KAL-107",
  "libelle": "Compresseur hermétique Kalda 107"
 },
 {
  "reference": "COMP-KAL-114",
  "libelle": "Compresseur hermétique Kalda 114"
 },
 {
  "reference": "COMP-KAL-121",
  "libelle": "Compresseur hermétique Kalda 121"
 },
 {
  "reference": "COMP-KAL-128",
  "libelle": "Compresseur hermétique Kalda 128"
 },
 {
  "reference": "COMP-KAL-135",
  "libelle": "Compresseur hermétique Kalda 135"
 },
 {
  "reference": "COMP-KAL-142",
  "libelle": "Compresseur hermétique Kalda 142"
 },
 {
  "reference": "COMP-KAL-149",
  "libelle": "Compresseur hermétique Kalda 149"
 },
 {
  "reference": "COMP-KAL-156",
  "libelle": "Compresseur hermétique Kalda 156"
 }
]
```

## POST /api/dossiers/LY25-0646/ticket

Corps : `{"ticket":{"mode":"secours","motif_secours":"Aucune clé d'IA configurée","pieces":[{"reference":"COMP-KAL-100","libelle":"Compresseur hermétique Kalda 100","quantite":1,"confiance":1,"extrait":"J'ai remplacé le compresseur","choix":[]}],"pieces_a_commander":[],"duree_heures":1,"resolu":true,"demande_devis":{"objet":"Une vitrine neuve"},"a_confirmer":[]},"auteur":"Romain Maillard"}`

Réponse 200 :
```json
{
 "id": "LY25-0646",
 "agence": "lyon",
 "etat": "facture_a_valider",
 "type": "revisite",
 "date": "2025-03-04",
 "maj": "2026-12-19T12:36:54.564+00:00",
 "client": {
  "id": "411LY1880",
  "nom": "Grand Hôtel Ambre Nord 3",
  "ville": "Lyon 1er"
 },
 "machine": {
  "id": null,
  "type": "la vitrine réfrigérée sous-sol",
  "marque": null,
  "modele": null,
  "source": "interventions/interventions_lyon.csv, ligne 1072"
 },
 "prochaine_action": {
  "libelle": "Valider la facture",
  "role": "comptabilite"
 },
 "contrat": null,
 "responsable": {
  "id": "E152",
  "nom": "Maxime Rodriguez",
  "role": "comptabilite"
 },
 "evenements": [
  {
   "type": "demande",
   "date": "2025-02-21",
   "auteur": "Grand Hôtel Ambre Nord 3",
   "texte": "la vitrine pâtisserie est à 12° depuis ce matin !!",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "intervention",
   "date": "2025-03-04",
   "auteur": "Romain Maillard",
   "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "facture",
   "date": "2025-03-15",
   "auteur": null,
   "texte": "Facture LY-F2025-00651 émise",
   "source": "finance/factures_lyon_ebp.csv, ligne 895"
  },
  {
   "type": "saisie",
   "date": "2025-03-18",
   "auteur": null,
   "texte": "Bon papier ressaisi au bureau",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "compte_rendu",
   "date": "2026-12-19T12:36:54.564+00:00",
   "auteur": "Romain Maillard",
   "texte": "Pièces posées : 1 × COMP-KAL-100. À commander : aucune. Panne résolue.",
   "source": "Relais"
  },
  {
   "type": "devis",
   "date": "2026-12-19T12:36:54.564+00:00",
   "auteur": "Romain Maillard",
   "texte": "Demande transmise au service devis : Une vitrine neuve",
   "source": "Relais"
  }
 ],
 "planning": null,
 "facture_historique": {
  "numero": "LY-F2025-00651",
  "total_ht": 86,
  "date": "2025-03-15",
  "rapprochement": "reference"
 },
 "facture_preparee": {
  "total_ht": 1244.52,
  "tva": 248.9,
  "total_ttc": 1493.42,
  "bloquee": false,
  "motif": null,
  "a_verifier": [],
  "lignes": [
   {
    "reference": null,
    "libelle": "Déplacement",
    "quantite": 1,
    "prix_unitaire": 0,
    "montant": 0,
    "regle": {
     "code": "DEPLACEMENT_RETOUR",
     "texte": "Le déplacement d'un retour n'est jamais refacturé. Aucun contrat au 04/03/2025.",
     "source": "documents/conditions_contrats_2026.md, « Retours (revisites) »"
    },
    "extrait_dictee": null,
    "id": 1
   },
   {
    "reference": null,
    "libelle": "Main-d'œuvre",
    "quantite": 1,
    "prix_unitaire": 86,
    "montant": 86,
    "regle": {
     "code": "MO_HORS_CONTRAT",
     "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum. Aucun contrat au 04/03/2025.",
     "source": "documents/grille_tarifaire_2026.md, « Main-d'œuvre facturée par demi-heure entamée, une heure minimum » ; documents/grille_tarifaire_2026.md, ligne 8"
    },
    "extrait_dictee": null,
    "id": 2
   },
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "prix_unitaire": 1158.52,
    "montant": 1158.52,
    "regle": {
     "code": "PIECE_CATALOGUE",
     "texte": "Pièce posée, au prix de vente du catalogue. Aucun contrat au 04/03/2025.",
     "source": "documents/grille_tarifaire_2026.md, « Pièces : prix de vente du catalogue » ; stock/catalogue_pieces.csv, ligne 27"
    },
    "extrait_dictee": "J'ai remplacé le compresseur",
    "id": 3
   }
  ],
  "etat": "a_valider",
  "validee_par": null,
  "validee_le": null
 },
 "demande_devis": {
  "objet": "Une vitrine neuve",
  "etat": "transmise",
  "transmise_le": "2026-12-19T12:36:54.564+00:00",
  "pris_par": null,
  "pris_le": null
 },
 "ticket": {
  "mode": "secours",
  "motif_secours": "Aucune clé d'IA configurée",
  "pieces": [
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "confiance": 1,
    "extrait": "J'ai remplacé le compresseur",
    "choix": []
   }
  ],
  "pieces_a_commander": [],
  "duree_heures": 1,
  "resolu": true,
  "demande_devis": {
   "objet": "Une vitrine neuve"
  },
  "a_confirmer": [],
  "auteur": "Romain Maillard",
  "date": "2026-12-19T12:36:54.564+00:00"
 }
}
```

## GET /api/dossiers/LY25-0646/facture

Réponse 200 :
```json
{
 "total_ht": 1244.52,
 "tva": 248.9,
 "total_ttc": 1493.42,
 "bloquee": false,
 "motif": null,
 "a_verifier": [],
 "lignes": [
  {
   "reference": null,
   "libelle": "Déplacement",
   "quantite": 1,
   "prix_unitaire": 0,
   "montant": 0,
   "regle": {
    "code": "DEPLACEMENT_RETOUR",
    "texte": "Le déplacement d'un retour n'est jamais refacturé. Aucun contrat au 04/03/2025.",
    "source": "documents/conditions_contrats_2026.md, « Retours (revisites) »"
   },
   "extrait_dictee": null,
   "id": 1
  },
  {
   "reference": null,
   "libelle": "Main-d'œuvre",
   "quantite": 1,
   "prix_unitaire": 86,
   "montant": 86,
   "regle": {
    "code": "MO_HORS_CONTRAT",
    "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum. Aucun contrat au 04/03/2025.",
    "source": "documents/grille_tarifaire_2026.md, « Main-d'œuvre facturée par demi-heure entamée, une heure minimum » ; documents/grille_tarifaire_2026.md, ligne 8"
   },
   "extrait_dictee": null,
   "id": 2
  },
  {
   "reference": "COMP-KAL-100",
   "libelle": "Compresseur hermétique Kalda 100",
   "quantite": 1,
   "prix_unitaire": 1158.52,
   "montant": 1158.52,
   "regle": {
    "code": "PIECE_CATALOGUE",
    "texte": "Pièce posée, au prix de vente du catalogue. Aucun contrat au 04/03/2025.",
    "source": "documents/grille_tarifaire_2026.md, « Pièces : prix de vente du catalogue » ; stock/catalogue_pieces.csv, ligne 27"
   },
   "extrait_dictee": "J'ai remplacé le compresseur",
   "id": 3
  }
 ],
 "etat": "a_valider",
 "validee_par": null,
 "validee_le": null
}
```

## POST /api/dossiers/LY25-0646/facture/corriger

Corps : `{"ligne_id":3,"champ":"quantite","valeur":2,"raison":"Deux compresseurs posés","auteur":"Maxime Rodriguez"}`

Réponse 200 :
```json
{
 "correction": {
  "id": 1,
  "dossier_id": "LY25-0646",
  "client_id": "411LY1880",
  "ligne_id": 3,
  "regle_code": "PIECE_CATALOGUE",
  "regle_source": "documents/grille_tarifaire_2026.md, « Pièces : prix de vente du catalogue » ; stock/catalogue_pieces.csv, ligne 27",
  "libelle": "Compresseur hermétique Kalda 100",
  "champ": "quantite",
  "ancienne_valeur": 1,
  "valeur": 2,
  "raison": "Deux compresseurs posés",
  "auteur": "Maxime Rodriguez",
  "date": "2026-12-19T12:36:54.664+00:00"
 },
 "dossier": {
  "id": "LY25-0646",
  "agence": "lyon",
  "etat": "facture_a_valider",
  "type": "revisite",
  "date": "2025-03-04",
  "maj": "2026-12-19T12:36:54.664+00:00",
  "client": {
   "id": "411LY1880",
   "nom": "Grand Hôtel Ambre Nord 3",
   "ville": "Lyon 1er"
  },
  "machine": {
   "id": null,
   "type": "la vitrine réfrigérée sous-sol",
   "marque": null,
   "modele": null,
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  "prochaine_action": {
   "libelle": "Valider la facture",
   "role": "comptabilite"
  },
  "contrat": null,
  "responsable": {
   "id": "E152",
   "nom": "Maxime Rodriguez",
   "role": "comptabilite"
  },
  "evenements": [
   {
    "type": "demande",
    "date": "2025-02-21",
    "auteur": "Grand Hôtel Ambre Nord 3",
    "texte": "la vitrine pâtisserie est à 12° depuis ce matin !!",
    "source": "interventions/interventions_lyon.csv, ligne 1072"
   },
   {
    "type": "intervention",
    "date": "2025-03-04",
    "auteur": "Romain Maillard",
    "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
    "source": "interventions/interventions_lyon.csv, ligne 1072"
   },
   {
    "type": "facture",
    "date": "2025-03-15",
    "auteur": null,
    "texte": "Facture LY-F2025-00651 émise",
    "source": "finance/factures_lyon_ebp.csv, ligne 895"
   },
   {
    "type": "saisie",
    "date": "2025-03-18",
    "auteur": null,
    "texte": "Bon papier ressaisi au bureau",
    "source": "interventions/interventions_lyon.csv, ligne 1072"
   },
   {
    "type": "compte_rendu",
    "date": "2026-12-19T12:36:54.564+00:00",
    "auteur": "Romain Maillard",
    "texte": "Pièces posées : 1 × COMP-KAL-100. À commander : aucune. Panne résolue.",
    "source": "Relais"
   },
   {
    "type": "devis",
    "date": "2026-12-19T12:36:54.564+00:00",
    "auteur": "Romain Maillard",
    "texte": "Demande transmise au service devis : Une vitrine neuve",
    "source": "Relais"
   },
   {
    "type": "correction",
    "date": "2026-12-19T12:36:54.664+00:00",
    "auteur": "Maxime Rodriguez",
    "texte": "Compresseur hermétique Kalda 100, quantite : 1 → 2. Raison : Deux compresseurs posés",
    "source": "Relais"
   }
  ],
  "planning": null,
  "facture_historique": {
   "numero": "LY-F2025-00651",
   "total_ht": 86,
   "date": "2025-03-15",
   "rapprochement": "reference"
  },
  "facture_preparee": {
   "total_ht": 2403.04,
   "tva": 480.61,
   "total_ttc": 2883.65,
   "bloquee": false,
   "motif": null,
   "a_verifier": [],
   "lignes": [
    {
     "reference": null,
     "libelle": "Déplacement",
     "quantite": 1,
     "prix_unitaire": 0,
     "montant": 0,
     "regle": {
      "code": "DEPLACEMENT_RETOUR",
      "texte": "Le déplacement d'un retour n'est jamais refacturé. Aucun contrat au 04/03/2025.",
      "source": "documents/conditions_contrats_2026.md, « Retours (revisites) »"
     },
     "extrait_dictee": null,
     "id": 1
    },
    {
     "reference": null,
     "libelle": "Main-d'œuvre",
     "quantite": 1,
     "prix_unitaire": 86,
     "montant": 86,
     "regle": {
      "code": "MO_HORS_CONTRAT",
      "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum. Aucun contrat au 04/03/2025.",
      "source": "documents/grille_tarifaire_2026.md, « Main-d'œuvre facturée par demi-heure entamée, une heure minimum » ; documents/grille_tarifaire_2026.md, ligne 8"
     },
     "extrait_dictee": null,
     "id": 2
    },
    {
     "reference": "COMP-KAL-100",
     "libelle": "Compresseur hermétique Kalda 100",
     "quantite": 2,
     "prix_unitaire": 1158.52,
     "montant": 2317.04,
     "regle": {
      "code": "PIECE_CATALOGUE",
      "texte": "Pièce posée, au prix de vente du catalogue. Aucun contrat au 04/03/2025.",
      "source": "documents/grille_tarifaire_2026.md, « Pièces : prix de vente du catalogue » ; stock/catalogue_pieces.csv, ligne 27"
     },
     "extrait_dictee": "J'ai remplacé le compresseur",
     "id": 3,
     "correction": {
      "champ": "quantite",
      "ancienne_valeur": 1,
      "raison": "Deux compresseurs posés",
      "auteur": "Maxime Rodriguez",
      "date": "2026-12-19T12:36:54.664+00:00"
     }
    }
   ],
   "etat": "a_valider",
   "validee_par": null,
   "validee_le": null
  },
  "demande_devis": {
   "objet": "Une vitrine neuve",
   "etat": "transmise",
   "transmise_le": "2026-12-19T12:36:54.564+00:00",
   "pris_par": null,
   "pris_le": null
  },
  "ticket": {
   "mode": "secours",
   "motif_secours": "Aucune clé d'IA configurée",
   "pieces": [
    {
     "reference": "COMP-KAL-100",
     "libelle": "Compresseur hermétique Kalda 100",
     "quantite": 1,
     "confiance": 1,
     "extrait": "J'ai remplacé le compresseur",
     "choix": []
    }
   ],
   "pieces_a_commander": [],
   "duree_heures": 1,
   "resolu": true,
   "demande_devis": {
    "objet": "Une vitrine neuve"
   },
   "a_confirmer": [],
   "auteur": "Romain Maillard",
   "date": "2026-12-19T12:36:54.564+00:00"
  }
 }
}
```

## GET /api/corrections/1/qui-dautre

Réponse 200 :
```json
{
 "correction": {
  "id": 1,
  "dossier_id": "LY25-0646",
  "client_id": "411LY1880",
  "ligne_id": 3,
  "regle_code": "PIECE_CATALOGUE",
  "regle_source": "documents/grille_tarifaire_2026.md, « Pièces : prix de vente du catalogue » ; stock/catalogue_pieces.csv, ligne 27",
  "libelle": "Compresseur hermétique Kalda 100",
  "champ": "quantite",
  "ancienne_valeur": 1,
  "valeur": 2,
  "raison": "Deux compresseurs posés",
  "auteur": "Maxime Rodriguez",
  "date": "2026-12-19T12:36:54.664+00:00"
 },
 "nombre": 0,
 "dossiers": [],
 "euros_en_jeu": 0
}
```

## POST /api/dossiers/LY25-0646/devis/prendre

Corps : `{"auteur":"Loïc Riviere"}`

Réponse 200 :
```json
{
 "id": "LY25-0646",
 "agence": "lyon",
 "etat": "facture_a_valider",
 "type": "revisite",
 "date": "2025-03-04",
 "maj": "2026-12-19T12:36:54.753+00:00",
 "client": {
  "id": "411LY1880",
  "nom": "Grand Hôtel Ambre Nord 3",
  "ville": "Lyon 1er"
 },
 "machine": {
  "id": null,
  "type": "la vitrine réfrigérée sous-sol",
  "marque": null,
  "modele": null,
  "source": "interventions/interventions_lyon.csv, ligne 1072"
 },
 "prochaine_action": {
  "libelle": "Valider la facture",
  "role": "comptabilite"
 },
 "contrat": null,
 "responsable": {
  "id": "E152",
  "nom": "Maxime Rodriguez",
  "role": "comptabilite"
 },
 "evenements": [
  {
   "type": "demande",
   "date": "2025-02-21",
   "auteur": "Grand Hôtel Ambre Nord 3",
   "texte": "la vitrine pâtisserie est à 12° depuis ce matin !!",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "intervention",
   "date": "2025-03-04",
   "auteur": "Romain Maillard",
   "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "facture",
   "date": "2025-03-15",
   "auteur": null,
   "texte": "Facture LY-F2025-00651 émise",
   "source": "finance/factures_lyon_ebp.csv, ligne 895"
  },
  {
   "type": "saisie",
   "date": "2025-03-18",
   "auteur": null,
   "texte": "Bon papier ressaisi au bureau",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "compte_rendu",
   "date": "2026-12-19T12:36:54.564+00:00",
   "auteur": "Romain Maillard",
   "texte": "Pièces posées : 1 × COMP-KAL-100. À commander : aucune. Panne résolue.",
   "source": "Relais"
  },
  {
   "type": "devis",
   "date": "2026-12-19T12:36:54.564+00:00",
   "auteur": "Romain Maillard",
   "texte": "Demande transmise au service devis : Une vitrine neuve",
   "source": "Relais"
  },
  {
   "type": "correction",
   "date": "2026-12-19T12:36:54.664+00:00",
   "auteur": "Maxime Rodriguez",
   "texte": "Compresseur hermétique Kalda 100, quantite : 1 → 2. Raison : Deux compresseurs posés",
   "source": "Relais"
  },
  {
   "type": "prise_en_charge",
   "date": "2026-12-19T12:36:54.753+00:00",
   "auteur": "Loïc Riviere",
   "texte": "Loïc Riviere prend la demande de devis",
   "source": "Relais"
  }
 ],
 "planning": null,
 "facture_historique": {
  "numero": "LY-F2025-00651",
  "total_ht": 86,
  "date": "2025-03-15",
  "rapprochement": "reference"
 },
 "facture_preparee": {
  "total_ht": 2403.04,
  "tva": 480.61,
  "total_ttc": 2883.65,
  "bloquee": false,
  "motif": null,
  "a_verifier": [],
  "lignes": [
   {
    "reference": null,
    "libelle": "Déplacement",
    "quantite": 1,
    "prix_unitaire": 0,
    "montant": 0,
    "regle": {
     "code": "DEPLACEMENT_RETOUR",
     "texte": "Le déplacement d'un retour n'est jamais refacturé. Aucun contrat au 04/03/2025.",
     "source": "documents/conditions_contrats_2026.md, « Retours (revisites) »"
    },
    "extrait_dictee": null,
    "id": 1
   },
   {
    "reference": null,
    "libelle": "Main-d'œuvre",
    "quantite": 1,
    "prix_unitaire": 86,
    "montant": 86,
    "regle": {
     "code": "MO_HORS_CONTRAT",
     "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum. Aucun contrat au 04/03/2025.",
     "source": "documents/grille_tarifaire_2026.md, « Main-d'œuvre facturée par demi-heure entamée, une heure minimum » ; documents/grille_tarifaire_2026.md, ligne 8"
    },
    "extrait_dictee": null,
    "id": 2
   },
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 2,
    "prix_unitaire": 1158.52,
    "montant": 2317.04,
    "regle": {
     "code": "PIECE_CATALOGUE",
     "texte": "Pièce posée, au prix de vente du catalogue. Aucun contrat au 04/03/2025.",
     "source": "documents/grille_tarifaire_2026.md, « Pièces : prix de vente du catalogue » ; stock/catalogue_pieces.csv, ligne 27"
    },
    "extrait_dictee": "J'ai remplacé le compresseur",
    "id": 3,
    "correction": {
     "champ": "quantite",
     "ancienne_valeur": 1,
     "raison": "Deux compresseurs posés",
     "auteur": "Maxime Rodriguez",
     "date": "2026-12-19T12:36:54.664+00:00"
    }
   }
  ],
  "etat": "a_valider",
  "validee_par": null,
  "validee_le": null
 },
 "demande_devis": {
  "objet": "Une vitrine neuve",
  "etat": "prise",
  "transmise_le": "2026-12-19T12:36:54.564+00:00",
  "pris_par": "Loïc Riviere",
  "pris_le": "2026-12-19T12:36:54.753+00:00"
 },
 "ticket": {
  "mode": "secours",
  "motif_secours": "Aucune clé d'IA configurée",
  "pieces": [
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "confiance": 1,
    "extrait": "J'ai remplacé le compresseur",
    "choix": []
   }
  ],
  "pieces_a_commander": [],
  "duree_heures": 1,
  "resolu": true,
  "demande_devis": {
   "objet": "Une vitrine neuve"
  },
  "a_confirmer": [],
  "auteur": "Romain Maillard",
  "date": "2026-12-19T12:36:54.564+00:00"
 }
}
```

## POST /api/dossiers/LY25-0646/facture/valider

Corps : `{"auteur":"Maxime Rodriguez"}`

Réponse 200 :
```json
{
 "id": "LY25-0646",
 "agence": "lyon",
 "etat": "facture_validee",
 "type": "revisite",
 "date": "2025-03-04",
 "maj": "2026-12-19T12:36:54.798+00:00",
 "client": {
  "id": "411LY1880",
  "nom": "Grand Hôtel Ambre Nord 3",
  "ville": "Lyon 1er"
 },
 "machine": {
  "id": null,
  "type": "la vitrine réfrigérée sous-sol",
  "marque": null,
  "modele": null,
  "source": "interventions/interventions_lyon.csv, ligne 1072"
 },
 "prochaine_action": {
  "libelle": "Émettre la facture validée",
  "role": "comptabilite"
 },
 "contrat": null,
 "responsable": {
  "id": "E152",
  "nom": "Maxime Rodriguez",
  "role": "comptabilite"
 },
 "evenements": [
  {
   "type": "demande",
   "date": "2025-02-21",
   "auteur": "Grand Hôtel Ambre Nord 3",
   "texte": "la vitrine pâtisserie est à 12° depuis ce matin !!",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "intervention",
   "date": "2025-03-04",
   "auteur": "Romain Maillard",
   "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "facture",
   "date": "2025-03-15",
   "auteur": null,
   "texte": "Facture LY-F2025-00651 émise",
   "source": "finance/factures_lyon_ebp.csv, ligne 895"
  },
  {
   "type": "saisie",
   "date": "2025-03-18",
   "auteur": null,
   "texte": "Bon papier ressaisi au bureau",
   "source": "interventions/interventions_lyon.csv, ligne 1072"
  },
  {
   "type": "compte_rendu",
   "date": "2026-12-19T12:36:54.564+00:00",
   "auteur": "Romain Maillard",
   "texte": "Pièces posées : 1 × COMP-KAL-100. À commander : aucune. Panne résolue.",
   "source": "Relais"
  },
  {
   "type": "devis",
   "date": "2026-12-19T12:36:54.564+00:00",
   "auteur": "Romain Maillard",
   "texte": "Demande transmise au service devis : Une vitrine neuve",
   "source": "Relais"
  },
  {
   "type": "correction",
   "date": "2026-12-19T12:36:54.664+00:00",
   "auteur": "Maxime Rodriguez",
   "texte": "Compresseur hermétique Kalda 100, quantite : 1 → 2. Raison : Deux compresseurs posés",
   "source": "Relais"
  },
  {
   "type": "prise_en_charge",
   "date": "2026-12-19T12:36:54.753+00:00",
   "auteur": "Loïc Riviere",
   "texte": "Loïc Riviere prend la demande de devis",
   "source": "Relais"
  },
  {
   "type": "validation",
   "date": "2026-12-19T12:36:54.798+00:00",
   "auteur": "Maxime Rodriguez",
   "texte": "Facture validée : 2403.04 € HT",
   "source": "Relais"
  }
 ],
 "planning": null,
 "facture_historique": {
  "numero": "LY-F2025-00651",
  "total_ht": 86,
  "date": "2025-03-15",
  "rapprochement": "reference"
 },
 "facture_preparee": {
  "total_ht": 2403.04,
  "tva": 480.61,
  "total_ttc": 2883.65,
  "bloquee": false,
  "motif": null,
  "a_verifier": [],
  "lignes": [
   {
    "reference": null,
    "libelle": "Déplacement",
    "quantite": 1,
    "prix_unitaire": 0,
    "montant": 0,
    "regle": {
     "code": "DEPLACEMENT_RETOUR",
     "texte": "Le déplacement d'un retour n'est jamais refacturé. Aucun contrat au 04/03/2025.",
     "source": "documents/conditions_contrats_2026.md, « Retours (revisites) »"
    },
    "extrait_dictee": null,
    "id": 1
   },
   {
    "reference": null,
    "libelle": "Main-d'œuvre",
    "quantite": 1,
    "prix_unitaire": 86,
    "montant": 86,
    "regle": {
     "code": "MO_HORS_CONTRAT",
     "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum. Aucun contrat au 04/03/2025.",
     "source": "documents/grille_tarifaire_2026.md, « Main-d'œuvre facturée par demi-heure entamée, une heure minimum » ; documents/grille_tarifaire_2026.md, ligne 8"
    },
    "extrait_dictee": null,
    "id": 2
   },
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 2,
    "prix_unitaire": 1158.52,
    "montant": 2317.04,
    "regle": {
     "code": "PIECE_CATALOGUE",
     "texte": "Pièce posée, au prix de vente du catalogue. Aucun contrat au 04/03/2025.",
     "source": "documents/grille_tarifaire_2026.md, « Pièces : prix de vente du catalogue » ; stock/catalogue_pieces.csv, ligne 27"
    },
    "extrait_dictee": "J'ai remplacé le compresseur",
    "id": 3,
    "correction": {
     "champ": "quantite",
     "ancienne_valeur": 1,
     "raison": "Deux compresseurs posés",
     "auteur": "Maxime Rodriguez",
     "date": "2026-12-19T12:36:54.664+00:00"
    }
   }
  ],
  "etat": "validee",
  "validee_par": "Maxime Rodriguez",
  "validee_le": "2026-12-19T12:36:54.798+00:00"
 },
 "demande_devis": {
  "objet": "Une vitrine neuve",
  "etat": "prise",
  "transmise_le": "2026-12-19T12:36:54.564+00:00",
  "pris_par": "Loïc Riviere",
  "pris_le": "2026-12-19T12:36:54.753+00:00"
 },
 "ticket": {
  "mode": "secours",
  "motif_secours": "Aucune clé d'IA configurée",
  "pieces": [
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "confiance": 1,
    "extrait": "J'ai remplacé le compresseur",
    "choix": []
   }
  ],
  "pieces_a_commander": [],
  "duree_heures": 1,
  "resolu": true,
  "demande_devis": {
   "objet": "Une vitrine neuve"
  },
  "a_confirmer": [],
  "auteur": "Romain Maillard",
  "date": "2026-12-19T12:36:54.564+00:00"
 }
}
```

## GET /api/dossiers/LY25-0646/facture/export.xml

Réponse 200 :
```xml
<?xml version='1.0' encoding='UTF-8'?>
<rsm:CrossIndustryInvoice xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100" xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100" xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100"><rsm:ExchangedDocumentContext><ram:GuidelineSpecifiedDocumentContextParameter><ram:ID>urn:cen.eu:en16931:2017</ram:ID></ram:GuidelineSpecifiedDocumentContextParameter></rsm:ExchangedDocumentContext><rsm:ExchangedDocument><ram:ID>BROUILLON-LY25-0646</ram:ID><ram:TypeCode>380</ram:TypeCode><ram:IssueDateTime><udt:DateTimeString format="102">20261219</udt:DateTimeString></ram:IssueDateTime><ram:IncludedNote><ram:Content>brouillon de facture structurée, non transmis à une plateforme agréée</ram:Content></ram:IncludedNote></rsm:ExchangedDocument><rsm:SupplyChainTradeTransaction><ram:IncludedSupplyChainTradeLineItem><ram:AssociatedDocumentLineDocument><ram:LineID>1</ram:LineID></ram:AssociatedDocumentLineDocument><ram:SpecifiedTradeProduct><ram:Name>Déplacement</ram:Name></ram:SpecifiedTradeProduct><ram:SpecifiedLineTradeAgreement><ram:NetPriceProductTradePrice><ram:ChargeAmount>0.00</ram:ChargeAmount></ram:NetPriceProductTradePrice></ram:SpecifiedLineTradeAgreement><ram:SpecifiedLineTradeDelivery><ram:BilledQuantity unitCode="C62">1</ram:BilledQuantity></ram:SpecifiedLineTradeDelivery><ram:SpecifiedLineTradeSettlement><ram:ApplicableTradeTax><ram:TypeCode>VAT</ram:TypeCode><ram:CategoryCode>S</ram:CategoryCode><ram:RateApplicablePercent>20.00</ram:RateApplicablePercent></ram:ApplicableTradeTax><ram:SpecifiedTradeSettlementLineMonetarySummation><ram:LineTotalAmount>0.00</ram:LineTotalAmount></ram:SpecifiedTradeSettlementLineMonetarySummation></ram:SpecifiedLineTradeSettlement></ram:IncludedSupplyChainTradeLineItem><ram:IncludedSupplyChainTradeLineItem><ram:AssociatedDocumentLineDocument><ram:LineID>2</ram:LineID></ram:AssociatedDocumentLineDocument><ram:SpecifiedTradeProduct><ram:Name>Main-d'œuvre</ram:Name></ram:SpecifiedTradeProduct><ram:SpecifiedLineTradeAgreement><ram:NetPriceProductTradePrice><ram:ChargeAmount>86.00</ram:ChargeAmount></ram:NetPriceProductTradePrice></ram:SpecifiedLineTradeAgreement><ram:SpecifiedLineTradeDelivery><ram:BilledQuantity unitCode="HUR">1</ram:BilledQuantity></ram:SpecifiedLineTradeDelivery><ram:SpecifiedLineTradeSettlement><ram:ApplicableTradeTax><ram:TypeCode>VAT</ram:TypeCode><ram:CategoryCode>S</ram:CategoryCode><ram:RateApplicablePercent>20.00</ram:RateApplicablePercent></ram:ApplicableTradeTax><ram:SpecifiedTradeSettlementLineMonetarySummation><ram:LineTotalAmount>86.00</ram:LineTotalAmount></ram:SpecifiedTradeSettlementLineMonetarySummation></ram:SpecifiedLineTradeSettlement></ram:IncludedSupplyChainTradeLineItem><ram:IncludedSupplyChainTradeLineItem><ram:AssociatedDocumentLineDocument><ram:LineID>3</ram:LineID></ram:AssociatedDocumentLineDocument><ram:SpecifiedTradeProduct><ram:Name>Compresseur hermétique Kalda 100</ram:Name></ram:SpecifiedTradeProduct><ram:SpecifiedLineTradeAgreement><ram:NetPriceProductTradePrice><ram:ChargeAmount>1158.52</ram:ChargeAmount></ram:NetPriceProductTradePrice></ram:SpecifiedLineTradeAgreement><ram:SpecifiedLineTradeDelivery><ram:BilledQuantity unitCode="C62">2</ram:BilledQuantity></ram:SpecifiedLineTradeDelivery><ram:SpecifiedLineTradeSettlement><ram:ApplicableTradeTax><ram:TypeCode>VAT</ram:TypeCode><ram:CategoryCode>S</ram:CategoryCode><ram:RateApplicablePercent>20.00</ram:RateApplicablePercent></ram:ApplicableTradeTax><ram:SpecifiedTradeSettlementLineMonetarySummation><ram:LineTotalAmount>2317.04</ram:LineTotalAmount></ram:SpecifiedTradeSettlementLineMonetarySummation></ram:SpecifiedLineTradeSettlement></ram:IncludedSupplyChainTradeLineItem><ram:ApplicableHeaderTradeAgreement><ram:SellerTradeParty><ram:Name>Brévane Froid &amp; Cuisine</ram:Name><ram:PostalTradeAddress><ram:CityName>Vénissieux</ram:CityName><ram:CountryID>FR</ram:CountryID></ram:PostalTradeAddress></ram:SellerTradeParty><ram:BuyerTradeParty><ram:Name>Grand Hôtel Ambre Nord 3</ram:Name><ram:PostalTradeAddress><ram:PostcodeCode>69001</ram:PostcodeCode><ram:LineOne>26 rue Lecourbe</ram:LineOne><ram:CityName>Lyon 1er</ram:CityName><ram:CountryID>FR</ram:CountryID></ram:PostalTradeAddress></ram:BuyerTradeParty></ram:ApplicableHeaderTradeAgreement><ram:ApplicableHeaderTradeDelivery><ram:ActualDeliverySupplyChainEvent><ram:OccurrenceDateTime><udt:DateTimeString format="102">20250304</udt:DateTimeString></ram:OccurrenceDateTime></ram:ActualDeliverySupplyChainEvent></ram:ApplicableHeaderTradeDelivery><ram:ApplicableHeaderTradeSettlement><ram:InvoiceCurrencyCode>EUR</ram:InvoiceCurrencyCode><ram:ApplicableTradeTax><ram:CalculatedAmount>480.61</ram:CalculatedAmount><ram:TypeCode>VAT</ram:TypeCode><ram:BasisAmount>2403.04</ram:BasisAmount><ram:CategoryCode>S</ram:CategoryCode><ram:RateApplicablePercent>20.00</ram:RateApplicablePercent></ram:ApplicableTradeTax><ram:SpecifiedTradePaymentTerms><ram:Description>Échéance à fixer par la comptabilité</ram:Description></ram:SpecifiedTradePaymentTerms><ram:SpecifiedTradeSettlementHeaderMonetarySummation><ram:LineTotalAmount>2403.04</ram:LineTotalAmount><ram:TaxBasisTotalAmount>2403.04</ram:TaxBasisTotalAmount><ram:TaxTotalAmount currencyID="EUR">480.61</ram:TaxTotalAmount><ram:GrandTotalAmount>2883.65</ram:GrandTotalAmount><ram:DuePayableAmount>2883.65</ram:DuePayableAmount></ram:SpecifiedTradeSettlementHeaderMonetarySummation></ram:ApplicableHeaderTradeSettlement></rsm:SupplyChainTradeTransaction></rsm:CrossIndustryInvoice>
```

## POST /api/dossiers/LY25-0646/suivi/lien

Réponse 200 :
```json
{
 "adresse": "/suivi/LY25-0646-1f9db8ebd4b066a27ddf0b0c7c8c8aa9",
 "secret_de_demonstration": true
}
```

## GET /api/suivi/LY25-0646-1f9db8ebd4b066a27ddf0b0c7c8c8aa9

Réponse 200 :
```json
{
 "dossier": "LY25-0646",
 "client": "Grand Hôtel Ambre Nord 3",
 "machine": "la vitrine réfrigérée sous-sol",
 "etat": "Facture vérifiée",
 "derniere_etape": {
  "libelle": "Facture vérifiée",
  "date": "2026-12-19T12:36:54.798+00:00"
 },
 "prochaine_etape": "Votre facture est vérifiée : la comptabilité doit l'émettre",
 "responsable": "Maxime Rodriguez",
 "devis": "Demande suivie par Loïc Riviere",
 "maj": "2026-12-19T12:36:54.798+00:00"
}
```

## POST /api/dossiers/LY25-0646/paiement/lien

Réponse 503 :
```json
{
 "detail": "Paiement inactif : il faut une clé Stripe de test (sk_test_…), toute autre est refusée"
}
```

## GET /api/dossiers/LY25-0646/paiement

Réponse 503 :
```json
{
 "detail": "Paiement inactif : il faut une clé Stripe de test (sk_test_…), toute autre est refusée"
}
```

## GET /api/preuve?agence=lyon&mois=2026-04

Réponse 200 :
```json
{
 "agence": "lyon",
 "mois": "2026-04",
 "total": 518,
 "exclus": {
  "installation": 10,
  "preventive": 62,
  "rien_a_facturer": 43
 },
 "juste": 260,
 "oublie": 54,
 "a_tort": 16,
 "a_revoir": 73,
 "oublie_quantite_supposee": 35,
 "euros": {
  "juste": 55300.14,
  "oublie": 9258.87,
  "a_tort": 2660.11,
  "a_revoir": 7247.74,
  "oublie_quantite_ecrite": 3507.14,
  "oublie_quantite_supposee": 5751.73,
  "oublie_bons": 5304.86,
  "oublie_pieces": 3954.01
 },
 "couverture": {
  "nombre": 376,
  "sur": 446,
  "taux": 0.843
 },
 "justesse": {
  "ensemble": {
   "nombre": 231,
   "sur": 248,
   "taux": 0.9315
  },
  "hors_contrat": {
   "nombre": 222,
   "sur": 223,
   "taux": 0.9955
  },
  "sous_contrat": {
   "nombre": 9,
   "sur": 25,
   "taux": 0.36
  }
 },
 "justesse_avec_pieces_retrouvees": {
  "ensemble": {
   "nombre": 208,
   "sur": 248,
   "taux": 0.8387
  },
  "hors_contrat": {
   "nombre": 200,
   "sur": 223,
   "taux": 0.8969
  },
  "sous_contrat": {
   "nombre": 8,
   "sur": 25,
   "taux": 0.32
  }
 },
 "faux_positifs_ecartes": {
  "nombre": 52,
  "euros": 11115.25
 },
 "exemples": [
  {
   "id": "LY26-1425",
   "client": "Laboratoire Partage Nord 56",
   "type": "revisite",
   "date": "2026-04-16",
   "classement": "oublie",
   "motif": "écart potentiel : aucune facture retrouvée",
   "ecart": 625.39,
   "montant_du": 625.39,
   "montant_du_saisi": 0,
   "part_supposee": 625.39,
   "piste": {
    "classement": "oublie",
    "motif": "écart potentiel : aucune facture retrouvée",
    "euros": 625.39
   },
   "montant_facture": null,
   "facture": null,
   "rapprochement": null,
   "calculable": true,
   "sous_contrat": true,
   "compte_rendu": "Diag : compresseur hermétique HS. Changé (COMP-INO-100). RAS."
  },
  {
   "id": "LY26-1581",
   "client": "Chez Sauvage Bis 4",
   "type": "revisite",
   "date": "2026-04-28",
   "classement": "oublie",
   "motif": "écart potentiel : pièce écrite sur le bon, absente du total facturé",
   "ecart": 625.39,
   "montant_du": 754.39,
   "montant_du_saisi": 129,
   "part_supposee": 625.39,
   "piste": {
    "classement": "oublie",
    "motif": "écart potentiel : pièce écrite sur le bon, absente du total facturé",
    "euros": 625.39
   },
   "montant_facture": 129,
   "facture": "LY-F2026-01386",
   "rapprochement": "reference",
   "calculable": true,
   "sous_contrat": false,
   "compte_rendu": "Diag : compresseur hermetique HS. Change (COMP-INO-100). RAS."
  },
  {
   "id": "LY26-1574",
   "client": "Boulangerie d'Antan Gare 91",
   "type": "revisite",
   "date": "2026-04-24",
   "classement": "oublie",
   "motif": "écart potentiel : aucune facture retrouvée",
   "ecart": 394.5,
   "montant_du": 394.5,
   "montant_du_saisi": 0,
   "part_supposee": 394.5,
   "piste": {
    "classement": "oublie",
    "motif": "écart potentiel : aucune facture retrouvée",
    "euros": 394.5
   },
   "montant_facture": null,
   "facture": null,
   "rapprochement": null,
   "calculable": true,
   "sous_contrat": true,
   "compte_rendu": "bruit / vibration -> generateur de vapeur / resistance four defectueux. Remplacement GENVA-THE-100. T° ok apres 40 min."
  },
  {
   "id": "LY26-1589",
   "client": "RESTAURANT D'ENTREPRISE PARC TERTIAIRE CENTRE 80",
   "type": "revisite",
   "date": "2026-04-24",
   "classement": "oublie",
   "motif": "écart potentiel : aucune facture retrouvée",
   "ecart": 389.11,
   "montant_du": 389.11,
   "montant_du_saisi": 389.11,
   "part_supposee": 0,
   "piste": {
    "classement": "oublie",
    "motif": "écart potentiel : aucune facture retrouvée",
    "euros": 389.11
   },
   "montant_facture": null,
   "facture": null,
   "rapprochement": null,
   "calculable": true,
   "sous_contrat": true,
   "compte_rendu": "Constat : ne demarre plus. regulateur electronique / carte de commande HS, remplace (REGUL-INO-107). Essais OK."
  },
  {
   "id": "LY26-1423",
   "client": "Le Pain du Quartier Gare 26",
   "type": "revisite",
   "date": "2026-04-16",
   "classement": "oublie",
   "motif": "écart potentiel : aucune facture retrouvée",
   "ecart": 327.08,
   "montant_du": 327.08,
   "montant_du_saisi": 0,
   "part_supposee": 327.08,
   "piste": {
    "classement": "oublie",
    "motif": "écart potentiel : aucune facture retrouvée",
    "euros": 327.08
   },
   "montant_facture": null,
   "facture": null,
   "rapprochement": null,
   "calculable": true,
   "sous_contrat": true,
   "compte_rendu": "Diag : surchauffeur / chaudiere HS. Change (SURCH-THE-114). RAS."
  },
  {
   "id": "LY26-1551",
   "client": "Le Zinc Le Rostand Bis 99",
   "type": "depannage",
   "date": "2026-04-27",
   "classement": "a_tort",
   "motif": "facturé comme hors contrat, client sous contrat",
   "ecart": 284,
   "montant_du": 0,
   "montant_du_saisi": 0,
   "part_supposee": 0,
   "piste": {
    "classement": "a_tort",
    "motif": "facturé comme hors contrat, client sous contrat",
    "euros": 284
   },
   "montant_facture": 284,
   "facture": "LY-F2026-01295",
   "rapprochement": "reference",
   "calculable": true,
   "sous_contrat": true,
   "compte_rendu": "RÉARMEMENT SÉCURITÉ HP, CONDENSEUR ENCRASSÉ NETTOYÉ. OK."
  },
  {
   "id": "LY26-1424",
   "client": "Laboratoire Partage Nord 56",
   "type": "depannage",
   "date": "2026-04-14",
   "classement": "a_tort",
   "motif": "facturé comme hors contrat, client sous contrat",
   "ecart": 241,
   "montant_du": 0,
   "montant_du_saisi": 0,
   "part_supposee": 0,
   "piste": {
    "classement": "a_tort",
    "motif": "facturé comme hors contrat, client sous contrat",
    "euros": 241
   },
   "montant_facture": 241,
   "facture": "LY-F2026-01217",
   "rapprochement": "reference",
   "calculable": true,
   "sous_contrat": true,
   "compte_rendu": "DIAG COMPRESSEUR HERMETIQUE HS (COMP-INO-100). PAS EN STOCK CAMION. CLIENT PREVENU, CDER PIECE."
  },
  {
   "id": "LY26-1533",
   "client": "Grand Hôtel Victoria Bis 30",
   "type": "depannage",
   "date": "2026-04-28",
   "classement": "a_tort",
   "motif": "facturé comm
... (coupé)
```

## POST /api/demo/reset

Réponse 200 :
```json
{
 "etat": "ok"
}
```
