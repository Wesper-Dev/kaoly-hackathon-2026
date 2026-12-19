# Lot B : API prête (exemples figés, formes définitives)

Lancer depuis la racine de `relais/` : `uv run --project backend uvicorn relais.api:app --port 8765`

**Proxy Vite : viser `http://127.0.0.1:8765`, pas `localhost`.** Sur ce Mac, un autre serveur occupe 8765 en IPv6.

- Les écritures (ticket, valider, prendre) renvoient le dossier complet à jour. `corriger` renvoie `{correction, dossier}`.
- `GET /dossiers` renvoie une liste. `maj` change à chaque écriture : relire `GET /dossiers/{id}` chaque seconde suffit pour le direct.
- En plus du § 6 : `dossier.ticket`, `ticket.mode` (`ia` ou `secours`, à afficher), `facture_preparee.etat/validee_par/validee_le`.
- `contrat`, `facture_historique`, `facture_preparee`, `demande_devis` et `ticket` peuvent être `null`.
- Les montants ci-dessous illustrent la forme : ne rien recopier dans l'interface.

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
  "id": "LY25-0646",
  "agence": "lyon",
  "etat": "facture_a_valider",
  "maj": "2026-12-19T12:30:00",
  "client": {
   "id": "411LY1880",
   "nom": "Grand Hôtel Ambre Nord 3",
   "ville": "Lyon"
  },
  "machine": {
   "id": null,
   "type": "la vitrine réfrigérée sous-sol",
   "marque": null,
   "source": "interventions/interventions_lyon.csv"
  },
  "prochaine_action": {
   "libelle": "Valider la facture",
   "role": "comptabilite"
  }
 }
]
```

## GET /api/dossiers/LY25-0646

Réponse 200 :
```json
{
 "id": "LY25-0646",
 "agence": "lyon",
 "etat": "facture_a_valider",
 "maj": "2026-12-19T12:30:00",
 "client": {
  "id": "411LY1880",
  "nom": "Grand Hôtel Ambre Nord 3",
  "ville": "Lyon"
 },
 "machine": {
  "id": null,
  "type": "la vitrine réfrigérée sous-sol",
  "marque": null,
  "source": "interventions/interventions_lyon.csv"
 },
 "contrat": null,
 "responsable": {
  "id": "E152",
  "nom": "Comptable (agence Lyon)",
  "role": "comptabilite"
 },
 "evenements": [
  {
   "type": "intervention",
   "date": "2025-03-04T00:00:00",
   "auteur": "RMA",
   "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
   "source": "interventions/interventions_lyon.csv"
  }
 ],
 "prochaine_action": {
  "libelle": "Valider la facture",
  "role": "comptabilite"
 },
 "facture_historique": {
  "numero": "LY-F2025-00651",
  "total_ht": 86
 },
 "facture_preparee": {
  "total_ht": 1244.52,
  "tva": 248.9,
  "total_ttc": 1493.42,
  "bloquee": false,
  "motif": null,
  "etat": "a_valider",
  "validee_par": null,
  "validee_le": null,
  "lignes": [
   {
    "id": 1,
    "libelle": "Main-d'œuvre",
    "quantite": 1,
    "prix_unitaire": 86,
    "montant": 86,
    "regle": {
     "code": "MO_HORS_CONTRAT",
     "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum.",
     "source": "documents/grille_tarifaire_2026.md"
    },
    "extrait_dictee": null
   },
   {
    "id": 2,
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "prix_unitaire": 1158.52,
    "montant": 1158.52,
    "regle": {
     "code": "PIECE_CATALOGUE",
     "texte": "Pièce au prix de vente du catalogue.",
     "source": "stock/catalogue_pieces.csv"
    },
    "extrait_dictee": "compresseur hermétique remplacé réf COMP-KAL-100"
   }
  ]
 },
 "demande_devis": {
  "objet": "Remplacement de la vitrine réfrigérée",
  "etat": "transmise",
  "pris_par": null,
  "pris_le": null
 },
 "ticket": {
  "mode": "secours",
  "pieces": [
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "confiance": 0.9,
    "extrait": "compresseur hermétique remplacé réf COMP-KAL-100"
   }
  ],
  "pieces_a_commander": [
   {
    "reference": "JOINT-UNI-100",
    "libelle": "Joint de porte magnétique",
    "quantite": 1,
    "confiance": 0.5,
    "extrait": "joint de porte à commander"
   }
  ],
  "duree_heures": 1,
  "resolu": true,
  "demande_devis": {
   "objet": "Remplacement de la vitrine réfrigérée"
  },
  "a_confirmer": [
   "quantité non dite pour Compresseur hermétique Kalda 100"
  ]
 }
}
```

## POST /api/dictee

Corps : `{"texte":"compresseur remplacé, une heure","intervention_id":"LY25-0646"}`

Réponse 200 :
```json
{
 "mode": "secours",
 "pieces": [
  {
   "reference": "COMP-KAL-100",
   "libelle": "Compresseur hermétique Kalda 100",
   "quantite": 1,
   "confiance": 0.9,
   "extrait": "compresseur hermétique remplacé réf COMP-KAL-100"
  }
 ],
 "pieces_a_commander": [
  {
   "reference": "JOINT-UNI-100",
   "libelle": "Joint de porte magnétique",
   "quantite": 1,
   "confiance": 0.5,
   "extrait": "joint de porte à commander"
  }
 ],
 "duree_heures": 1,
 "resolu": true,
 "demande_devis": {
  "objet": "Remplacement de la vitrine réfrigérée"
 },
 "a_confirmer": [
  "quantité non dite pour Compresseur hermétique Kalda 100"
 ]
}
```

## POST /api/dossiers/LY25-0646/ticket

Corps : `{"ticket":{"pieces":[{"reference":"COMP-KAL-100","libelle":"Compresseur hermétique Kalda 100","quantite":1,"confiance":0.9,"extrait":"compresseur remplacé"}],"duree_heures":1,"resolu":true,"demande_devis":{"objet":"Remplacer la vitrine"},"a_confirmer":[]},"auteur":"Technicien RMA"}`

Réponse 200 :
```json
{
 "id": "LY25-0646",
 "agence": "lyon",
 "etat": "facture_a_valider",
 "maj": "2026-12-19T12:30:00",
 "client": {
  "id": "411LY1880",
  "nom": "Grand Hôtel Ambre Nord 3",
  "ville": "Lyon"
 },
 "machine": {
  "id": null,
  "type": "la vitrine réfrigérée sous-sol",
  "marque": null,
  "source": "interventions/interventions_lyon.csv"
 },
 "contrat": null,
 "responsable": {
  "id": "E152",
  "nom": "Comptable (agence Lyon)",
  "role": "comptabilite"
 },
 "evenements": [
  {
   "type": "intervention",
   "date": "2025-03-04T00:00:00",
   "auteur": "RMA",
   "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
   "source": "interventions/interventions_lyon.csv"
  }
 ],
 "prochaine_action": {
  "libelle": "Valider la facture",
  "role": "comptabilite"
 },
 "facture_historique": {
  "numero": "LY-F2025-00651",
  "total_ht": 86
 },
 "facture_preparee": {
  "total_ht": 1244.52,
  "tva": 248.9,
  "total_ttc": 1493.42,
  "bloquee": false,
  "motif": null,
  "etat": "a_valider",
  "validee_par": null,
  "validee_le": null,
  "lignes": [
   {
    "id": 1,
    "libelle": "Main-d'œuvre",
    "quantite": 1,
    "prix_unitaire": 86,
    "montant": 86,
    "regle": {
     "code": "MO_HORS_CONTRAT",
     "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum.",
     "source": "documents/grille_tarifaire_2026.md"
    },
    "extrait_dictee": null
   },
   {
    "id": 2,
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "prix_unitaire": 1158.52,
    "montant": 1158.52,
    "regle": {
     "code": "PIECE_CATALOGUE",
     "texte": "Pièce au prix de vente du catalogue.",
     "source": "stock/catalogue_pieces.csv"
    },
    "extrait_dictee": "compresseur hermétique remplacé réf COMP-KAL-100"
   }
  ]
 },
 "demande_devis": {
  "objet": "Remplacement de la vitrine réfrigérée",
  "etat": "transmise",
  "pris_par": null,
  "pris_le": null
 },
 "ticket": {
  "mode": "secours",
  "pieces": [
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "confiance": 0.9,
    "extrait": "compresseur hermétique remplacé réf COMP-KAL-100"
   }
  ],
  "pieces_a_commander": [
   {
    "reference": "JOINT-UNI-100",
    "libelle": "Joint de porte magnétique",
    "quantite": 1,
    "confiance": 0.5,
    "extrait": "joint de porte à commander"
   }
  ],
  "duree_heures": 1,
  "resolu": true,
  "demande_devis": {
   "objet": "Remplacement de la vitrine réfrigérée"
  },
  "a_confirmer": [
   "quantité non dite pour Compresseur hermétique Kalda 100"
  ]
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
 "etat": "a_valider",
 "validee_par": null,
 "validee_le": null,
 "lignes": [
  {
   "id": 1,
   "libelle": "Main-d'œuvre",
   "quantite": 1,
   "prix_unitaire": 86,
   "montant": 86,
   "regle": {
    "code": "MO_HORS_CONTRAT",
    "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum.",
    "source": "documents/grille_tarifaire_2026.md"
   },
   "extrait_dictee": null
  },
  {
   "id": 2,
   "libelle": "Compresseur hermétique Kalda 100",
   "quantite": 1,
   "prix_unitaire": 1158.52,
   "montant": 1158.52,
   "regle": {
    "code": "PIECE_CATALOGUE",
    "texte": "Pièce au prix de vente du catalogue.",
    "source": "stock/catalogue_pieces.csv"
   },
   "extrait_dictee": "compresseur hermétique remplacé réf COMP-KAL-100"
  }
 ]
}
```

## POST /api/dossiers/LY25-0646/facture/corriger

Corps : `{"ligne_id":2,"champ":"quantite","valeur":2,"raison":"Deux compresseurs posés","auteur":"Comptable Lyon"}`

Réponse 200 :
```json
{
 "correction": {
  "id": 1,
  "dossier_id": "LY25-0646",
  "ligne_id": 2,
  "regle_code": "PIECE_CATALOGUE",
  "champ": "quantite",
  "valeur": 2,
  "ancienne_valeur": 1,
  "raison": "Deux compresseurs posés",
  "auteur": "Comptable Lyon",
  "date": "2026-12-19T12:31:00"
 },
 "dossier": {
  "id": "LY25-0646",
  "agence": "lyon",
  "etat": "facture_a_valider",
  "maj": "2026-12-19T12:30:00",
  "client": {
   "id": "411LY1880",
   "nom": "Grand Hôtel Ambre Nord 3",
   "ville": "Lyon"
  },
  "machine": {
   "id": null,
   "type": "la vitrine réfrigérée sous-sol",
   "marque": null,
   "source": "interventions/interventions_lyon.csv"
  },
  "contrat": null,
  "responsable": {
   "id": "E152",
   "nom": "Comptable (agence Lyon)",
   "role": "comptabilite"
  },
  "evenements": [
   {
    "type": "intervention",
    "date": "2025-03-04T00:00:00",
    "auteur": "RMA",
    "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
    "source": "interventions/interventions_lyon.csv"
   }
  ],
  "prochaine_action": {
   "libelle": "Valider la facture",
   "role": "comptabilite"
  },
  "facture_historique": {
   "numero": "LY-F2025-00651",
   "total_ht": 86
  },
  "facture_preparee": {
   "total_ht": 1244.52,
   "tva": 248.9,
   "total_ttc": 1493.42,
   "bloquee": false,
   "motif": null,
   "etat": "a_valider",
   "validee_par": null,
   "validee_le": null,
   "lignes": [
    {
     "id": 1,
     "libelle": "Main-d'œuvre",
     "quantite": 1,
     "prix_unitaire": 86,
     "montant": 86,
     "regle": {
      "code": "MO_HORS_CONTRAT",
      "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum.",
      "source": "documents/grille_tarifaire_2026.md"
     },
     "extrait_dictee": null
    },
    {
     "id": 2,
     "libelle": "Compresseur hermétique Kalda 100",
     "quantite": 1,
     "prix_unitaire": 1158.52,
     "montant": 1158.52,
     "regle": {
      "code": "PIECE_CATALOGUE",
      "texte": "Pièce au prix de vente du catalogue.",
      "source": "stock/catalogue_pieces.csv"
     },
     "extrait_dictee": "compresseur hermétique remplacé réf COMP-KAL-100"
    }
   ]
  },
  "demande_devis": {
   "objet": "Remplacement de la vitrine réfrigérée",
   "etat": "transmise",
   "pris_par": null,
   "pris_le": null
  },
  "ticket": {
   "mode": "secours",
   "pieces": [
    {
     "reference": "COMP-KAL-100",
     "libelle": "Compresseur hermétique Kalda 100",
     "quantite": 1,
     "confiance": 0.9,
     "extrait": "compresseur hermétique remplacé réf COMP-KAL-100"
    }
   ],
   "pieces_a_commander": [
    {
     "reference": "JOINT-UNI-100",
     "libelle": "Joint de porte magnétique",
     "quantite": 1,
     "confiance": 0.5,
     "extrait": "joint de porte à commander"
    }
   ],
   "duree_heures": 1,
   "resolu": true,
   "demande_devis": {
    "objet": "Remplacement de la vitrine réfrigérée"
   },
   "a_confirmer": [
    "quantité non dite pour Compresseur hermétique Kalda 100"
   ]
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
  "ligne_id": 2,
  "regle_code": "PIECE_CATALOGUE",
  "champ": "quantite",
  "valeur": 2,
  "ancienne_valeur": 1,
  "raison": "Deux compresseurs posés",
  "auteur": "Comptable Lyon",
  "date": "2026-12-19T12:31:00"
 },
 "nombre": 1,
 "euros_en_jeu": 1158.52,
 "dossiers": [
  {
   "id": "LY25-0646",
   "client": "Grand Hôtel Ambre Nord 3",
   "agence": "lyon",
   "total_actuel": 1244.52,
   "total_corrige": 2403.04,
   "ecart": 1158.52
  }
 ]
}
```

## POST /api/dossiers/LY25-0646/devis/prendre

Corps : `{"auteur":"Service devis"}`

Réponse 200 :
```json
{
 "id": "LY25-0646",
 "agence": "lyon",
 "etat": "facture_a_valider",
 "maj": "2026-12-19T12:30:00",
 "client": {
  "id": "411LY1880",
  "nom": "Grand Hôtel Ambre Nord 3",
  "ville": "Lyon"
 },
 "machine": {
  "id": null,
  "type": "la vitrine réfrigérée sous-sol",
  "marque": null,
  "source": "interventions/interventions_lyon.csv"
 },
 "contrat": null,
 "responsable": {
  "id": "E152",
  "nom": "Comptable (agence Lyon)",
  "role": "comptabilite"
 },
 "evenements": [
  {
   "type": "intervention",
   "date": "2025-03-04T00:00:00",
   "auteur": "RMA",
   "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
   "source": "interventions/interventions_lyon.csv"
  }
 ],
 "prochaine_action": {
  "libelle": "Valider la facture",
  "role": "comptabilite"
 },
 "facture_historique": {
  "numero": "LY-F2025-00651",
  "total_ht": 86
 },
 "facture_preparee": {
  "total_ht": 1244.52,
  "tva": 248.9,
  "total_ttc": 1493.42,
  "bloquee": false,
  "motif": null,
  "etat": "a_valider",
  "validee_par": null,
  "validee_le": null,
  "lignes": [
   {
    "id": 1,
    "libelle": "Main-d'œuvre",
    "quantite": 1,
    "prix_unitaire": 86,
    "montant": 86,
    "regle": {
     "code": "MO_HORS_CONTRAT",
     "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum.",
     "source": "documents/grille_tarifaire_2026.md"
    },
    "extrait_dictee": null
   },
   {
    "id": 2,
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "prix_unitaire": 1158.52,
    "montant": 1158.52,
    "regle": {
     "code": "PIECE_CATALOGUE",
     "texte": "Pièce au prix de vente du catalogue.",
     "source": "stock/catalogue_pieces.csv"
    },
    "extrait_dictee": "compresseur hermétique remplacé réf COMP-KAL-100"
   }
  ]
 },
 "demande_devis": {
  "objet": "Remplacement de la vitrine réfrigérée",
  "etat": "prise",
  "pris_par": "Service devis",
  "pris_le": "2026-12-19T12:30:00"
 },
 "ticket": {
  "mode": "secours",
  "pieces": [
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "confiance": 0.9,
    "extrait": "compresseur hermétique remplacé réf COMP-KAL-100"
   }
  ],
  "pieces_a_commander": [
   {
    "reference": "JOINT-UNI-100",
    "libelle": "Joint de porte magnétique",
    "quantite": 1,
    "confiance": 0.5,
    "extrait": "joint de porte à commander"
   }
  ],
  "duree_heures": 1,
  "resolu": true,
  "demande_devis": {
   "objet": "Remplacement de la vitrine réfrigérée"
  },
  "a_confirmer": [
   "quantité non dite pour Compresseur hermétique Kalda 100"
  ]
 }
}
```

## POST /api/dossiers/LY25-0646/facture/valider

Corps : `{"auteur":"Comptable Lyon"}`

Réponse 200 :
```json
{
 "id": "LY25-0646",
 "agence": "lyon",
 "etat": "facture_validee",
 "maj": "2026-12-19T12:30:00",
 "client": {
  "id": "411LY1880",
  "nom": "Grand Hôtel Ambre Nord 3",
  "ville": "Lyon"
 },
 "machine": {
  "id": null,
  "type": "la vitrine réfrigérée sous-sol",
  "marque": null,
  "source": "interventions/interventions_lyon.csv"
 },
 "contrat": null,
 "responsable": {
  "id": "E152",
  "nom": "Comptable (agence Lyon)",
  "role": "comptabilite"
 },
 "evenements": [
  {
   "type": "intervention",
   "date": "2025-03-04T00:00:00",
   "auteur": "RMA",
   "texte": "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
   "source": "interventions/interventions_lyon.csv"
  }
 ],
 "prochaine_action": {
  "libelle": "Valider la facture",
  "role": "comptabilite"
 },
 "facture_historique": {
  "numero": "LY-F2025-00651",
  "total_ht": 86
 },
 "facture_preparee": {
  "total_ht": 1244.52,
  "tva": 248.9,
  "total_ttc": 1493.42,
  "bloquee": false,
  "motif": null,
  "etat": "validee",
  "validee_par": "Comptable Lyon",
  "validee_le": "2026-12-19T12:30:00",
  "lignes": [
   {
    "id": 1,
    "libelle": "Main-d'œuvre",
    "quantite": 1,
    "prix_unitaire": 86,
    "montant": 86,
    "regle": {
     "code": "MO_HORS_CONTRAT",
     "texte": "Main-d'œuvre par demi-heure entamée, une heure minimum.",
     "source": "documents/grille_tarifaire_2026.md"
    },
    "extrait_dictee": null
   },
   {
    "id": 2,
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "prix_unitaire": 1158.52,
    "montant": 1158.52,
    "regle": {
     "code": "PIECE_CATALOGUE",
     "texte": "Pièce au prix de vente du catalogue.",
     "source": "stock/catalogue_pieces.csv"
    },
    "extrait_dictee": "compresseur hermétique remplacé réf COMP-KAL-100"
   }
  ]
 },
 "demande_devis": {
  "objet": "Remplacement de la vitrine réfrigérée",
  "etat": "transmise",
  "pris_par": null,
  "pris_le": null
 },
 "ticket": {
  "mode": "secours",
  "pieces": [
   {
    "reference": "COMP-KAL-100",
    "libelle": "Compresseur hermétique Kalda 100",
    "quantite": 1,
    "confiance": 0.9,
    "extrait": "compresseur hermétique remplacé réf COMP-KAL-100"
   }
  ],
  "pieces_a_commander": [
   {
    "reference": "JOINT-UNI-100",
    "libelle": "Joint de porte magnétique",
    "quantite": 1,
    "confiance": 0.5,
    "extrait": "joint de porte à commander"
   }
  ],
  "duree_heures": 1,
  "resolu": true,
  "demande_devis": {
   "objet": "Remplacement de la vitrine réfrigérée"
  },
  "a_confirmer": [
   "quantité non dite pour Compresseur hermétique Kalda 100"
  ]
 }
}
```

## GET /api/preuve?agence=lyon&mois=2026-09

Réponse 200 :
```json
{
 "total": 3,
 "exclus": {
  "preventive": 1
 },
 "juste": 1,
 "oublie": 1,
 "a_tort": 0,
 "a_revoir": 0,
 "euros": {
  "oublie": 1158.52
 },
 "exemples": [
  {
   "id": "LY25-0646",
   "classement": "oublie",
   "ecart": 1158.52
  }
 ]
}
```

## POST /api/demo/reset

Réponse 200 :
```json
{
 "etat": "ok"
}
```
