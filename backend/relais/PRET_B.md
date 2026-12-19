# Lot B : API prête (vraies données, vrais calculs)

Lancer depuis la racine de `relais/` : `uv run --project backend uvicorn relais.api:app --port 8765`

**Proxy Vite : viser `http://127.0.0.1:8765`, pas `localhost`.** Sur ce Mac, un autre serveur occupe 8765 en IPv6.

- Les écritures (ticket, valider, prendre) renvoient le dossier complet à jour. `corriger` renvoie `{correction, dossier}`.
- `GET /dossiers` renvoie une liste. `maj` change à chaque écriture : relire `GET /dossiers/{id}` chaque seconde suffit pour le direct.
- En plus du § 6 : `dossier.ticket`, `ticket.mode` (`ia` ou `secours`, à afficher), `facture_preparee.etat/validee_par/validee_le`.
- `contrat`, `facture_historique`, `facture_preparee`, `demande_devis` et `ticket` peuvent être `null`.
- `ticket.pieces[].choix` : au plus 5 références, les plus posées sur ce genre de machine d'abord, quand `reference` vaut `null`. Pour le reste : `GET /api/catalogue?q=`.
- `responsable.depuis` : heure du « Je prends ». `ligne.correction` : qui a corrigé, quand, pourquoi, même si la correction vient d'un autre dossier.
- `facture_preparee.a_verifier` : doutes du moteur à afficher, non bloquants.
- `auteur` : salarié en poste (nom exact de l'export RH) ou rôle « Technicien », « Comptabilité », « Service devis », « Service client » ; sinon 422.
- 60 écritures par minute et par adresse, dictées comprises ; au-delà, 429. `POST /demo/reset` : 403 si `RELAIS_DEMO` ne vaut pas 1.
- Erreurs : 403, 404, 409, 422 ou 429 avec `{"detail": "texte français"}`. Dates écrites par Relais en ISO avec fuseau (UTC).
- `RELAIS_DB` : copie de travail (par défaut dans le dossier temporaire du système). La base de départ n'est jamais modifiée.
- Réponses ci-dessous obtenues sur le serveur lancé, dans cet ordre, après `POST /demo/reset` ; les plus longues sont coupées.

## GET /api/sante

Réponse 200 :
```json
{
 "etat": "ok",
 "version": "0.1.0",
 "date_base": "2026-12-01",
 "mode_ia": "secours"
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
 "maj": "2026-12-19T12:12:36.837+00:00",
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
   "date": "2026-12-19T12:12:36.837+00:00",
   "auteur": "Romain Maillard",
   "texte": "Pièces posées : 1 × COMP-KAL-100. À commander : aucune. Panne résolue.",
   "source": "Relais"
  },
  {
   "type": "devis",
   "date": "2026-12-19T12:12:36.837+00:00",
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
  "transmise_le": "2026-12-19T12:12:36.837+00:00",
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
  "date": "2026-12-19T12:12:36.837+00:00"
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
  "date": "2026-12-19T12:12:36.920+00:00"
 },
 "dossier": {
  "id": "LY25-0646",
  "agence": "lyon",
  "etat": "facture_a_valider",
  "type": "revisite",
  "date": "2025-03-04",
  "maj": "2026-12-19T12:12:36.920+00:00",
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
    "date": "2026-12-19T12:12:36.837+00:00",
    "auteur": "Romain Maillard",
    "texte": "Pièces posées : 1 × COMP-KAL-100. À commander : aucune. Panne résolue.",
    "source": "Relais"
   },
   {
    "type": "devis",
    "date": "2026-12-19T12:12:36.837+00:00",
    "auteur": "Romain Maillard",
    "texte": "Demande transmise au service devis : Une vitrine neuve",
    "source": "Relais"
   },
   {
    "type": "correction",
    "date": "2026-12-19T12:12:36.920+00:00",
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
      "date": "2026-12-19T12:12:36.920+00:00"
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
   "transmise_le": "2026-12-19T12:12:36.837+00:00",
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
   "date": "2026-12-19T12:12:36.837+00:00"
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
  "date": "2026-12-19T12:12:36.920+00:00"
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
 "maj": "2026-12-19T12:12:37.005+00:00",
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
  "id": null,
  "nom": "Loïc Riviere",
  "role": "devis",
  "depuis": "2026-12-19T12:12:37.005+00:00"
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
   "date": "2026-12-19T12:12:36.837+00:00",
   "auteur": "Romain Maillard",
   "texte": "Pièces posées : 1 × COMP-KAL-100. À commander : aucune. Panne résolue.",
   "source": "Relais"
  },
  {
   "type": "devis",
   "date": "2026-12-19T12:12:36.837+00:00",
   "auteur": "Romain Maillard",
   "texte": "Demande transmise au service devis : Une vitrine neuve",
   "source": "Relais"
  },
  {
   "type": "correction",
   "date": "2026-12-19T12:12:36.920+00:00",
   "auteur": "Maxime Rodriguez",
   "texte": "Compresseur hermétique Kalda 100, quantite : 1 → 2. Raison : Deux compresseurs posés",
   "source": "Relais"
  },
  {
   "type": "prise_en_charge",
   "date": "2026-12-19T12:12:37.005+00:00",
   "auteur": "Loïc Riviere",
   "texte": "Loïc Riviere prend le dossier",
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
     "date": "2026-12-19T12:12:36.920+00:00"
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
  "transmise_le": "2026-12-19T12:12:36.837+00:00",
  "pris_par": "Loïc Riviere",
  "pris_le": "2026-12-19T12:12:37.005+00:00"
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
  "date": "2026-12-19T12:12:36.837+00:00"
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
 "maj": "2026-12-19T12:12:37.047+00:00",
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
  "libelle": "Rédiger le devis",
  "role": "devis"
 },
 "contrat": null,
 "responsable": {
  "id": null,
  "nom": "Loïc Riviere",
  "role": "devis",
  "depuis": "2026-12-19T12:12:37.005+00:00"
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
   "date": "2026-12-19T12:12:36.837+00:00",
   "auteur": "Romain Maillard",
   "texte": "Pièces posées : 1 × COMP-KAL-100. À commander : aucune. Panne résolue.",
   "source": "Relais"
  },
  {
   "type": "devis",
   "date": "2026-12-19T12:12:36.837+00:00",
   "auteur": "Romain Maillard",
   "texte": "Demande transmise au service devis : Une vitrine neuve",
   "source": "Relais"
  },
  {
   "type": "correction",
   "date": "2026-12-19T12:12:36.920+00:00",
   "auteur": "Maxime Rodriguez",
   "texte": "Compresseur hermétique Kalda 100, quantite : 1 → 2. Raison : Deux compresseurs posés",
   "source": "Relais"
  },
  {
   "type": "prise_en_charge",
   "date": "2026-12-19T12:12:37.005+00:00",
   "auteur": "Loïc Riviere",
   "texte": "Loïc Riviere prend le dossier",
   "source": "Relais"
  },
  {
   "type": "validation",
   "date": "2026-12-19T12:12:37.047+00:00",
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
     "date": "2026-12-19T12:12:36.920+00:00"
    }
   }
  ],
  "etat": "validee",
  "validee_par": "Maxime Rodriguez",
  "validee_le": "2026-12-19T12:12:37.047+00:00"
 },
 "demande_devis": {
  "objet": "Une vitrine neuve",
  "etat": "prise",
  "transmise_le": "2026-12-19T12:12:36.837+00:00",
  "pris_par": "Loïc Riviere",
  "pris_le": "2026-12-19T12:12:37.005+00:00"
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
  "date": "2026-12-19T12:12:36.837+00:00"
 }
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
 "euros": {
  "juste": 55300.14,
  "oublie": 9258.87,
  "a_tort": 2660.11,
  "a_revoir": 7247.74,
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
   "motif": "bon jamais facturé",
   "ecart": 625.39,
   "montant_du": 625.39,
   "montant_du_saisi": 0,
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
   "motif": "pièce écrite sur le bon, absente de la facture",
   "ecart": 625.39,
   "montant_du": 754.39,
   "montant_du_saisi": 129,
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
   "motif": "bon jamais facturé",
   "ecart": 394.5,
   "montant_du": 394.5,
   "montant_du_saisi": 0,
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
   "motif": "bon jamais facturé",
   "ecart": 389.11,
   "montant_du": 389.11,
   "montant_du_saisi": 389.11,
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
   "motif": "bon jamais facturé",
   "ecart": 327.08,
   "montant_du": 327.08,
   "montant_du_saisi": 0,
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
   "motif": "facturé comme hors contrat, client sous contrat",
   "ecart": 241,
   "montant_du": 0,
   "montant_du_saisi": 0,
   "montant_facture": 241,
   "facture": "LY-F2026-01285",
   "rapprochement": "reference",
   "calculable": true,
   "sous_contrat": true,
   "compte_rendu": "NE FAIT PLUS DE GLAÇONS : RESSERRAGE CONNEXIONS, OK."
  },
  {
   "id": "LY26-1738",
   "client": "CUISINE CENTRALE RÉSIDENCE BLEUE SUD 13",
   "type": "depannage",
   "date": "2026-04-30",
   "classement": "a_tort",
   "motif": "facturé comme hors contrat, client sous contrat",
   "ecart": 232.11,
   "montant_du": 0,
   "montant_du_saisi": 0,
   "montant_facture": 232.11,
   "facture": "LY-F2026-01433",
   "rapprochement": "reference",
   "calculable": true,
   "sous_contrat": true,
   "compte_rendu": "NE CHAUFFE PLUS -> CONTACTEUR / RELAIS DEFECTUEUX. REMPLACEMENT CONTA-UNI-100. T° OK APRES 40 MIN."
  },
  {
   "id": "LY26-1358",
   "client": "HÔTEL AMBRE SUD 62",
   "type": "depannage",
   "date": "2026-04-09",
   "classement": "a_tort",
   "motif": "facturé comme hors contrat, client sous contrat",
   "ecart": 198,
   "montant_du": 0,
   "montant_du_saisi": 0,
   "montant_facture": 198,
   "facture": "LY-F2026-01175",
   "rapprochement": "reference",
   "calculable": true,
   "sous_contrat": true,
   "compte_rendu": "DÉGIVRAGE MANUEL + RÉGLAGE"
  },
  {
   "id": "LY26-1119",
   "client": "HÔTEL LE MERCURE-NORD GARE 93",
   "type": "revisite",
   "date": "2026-04-01",
   "classement": "a_revoir",
   "motif": "Machine non identifiée : vérifier qu'elle est rattachée au contrat du client.",
   "ecart"
... (coupé)
```

## POST /api/demo/reset

Réponse 200 :
```json
{
 "etat": "ok"
}
```
