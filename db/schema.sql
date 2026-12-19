-- Relais : tables de lecture, remplies par db/build_db.py à partir des exports de data/.
-- Les tables d'écriture (ticket, facture_preparee, demande_devis, correction, ...) sont créées par l'API.
-- Les identifiants sont ceux des systèmes sources (Sellsy, EBP, Sage, application terrain, bons papier).
-- Chaque ligne garde son agence et son origine : fichier_source et ligne_source.

CREATE TABLE client (
  id TEXT PRIMARY KEY, agence TEXT NOT NULL, nom TEXT NOT NULL, segment TEXT, adresse TEXT, code_postal TEXT,
  ville TEXT, fichier_source TEXT NOT NULL, ligne_source INTEGER NOT NULL
) WITHOUT ROWID;

CREATE TABLE salarie (
  id TEXT PRIMARY KEY, agence TEXT NOT NULL, nom TEXT NOT NULL, initiales TEXT, poste TEXT NOT NULL, service TEXT,
  date_entree TEXT, date_sortie TEXT, fichier_source TEXT NOT NULL,
  ligne_source INTEGER NOT NULL
) WITHOUT ROWID;

CREATE TABLE contrat (
  id TEXT PRIMARY KEY, agence TEXT NOT NULL, client_id TEXT NOT NULL REFERENCES client(id),
  formule TEXT NOT NULL REFERENCES formule_contrat(formule), date_debut TEXT NOT NULL, date_fin TEXT,
  statut TEXT NOT NULL, prix_annuel REAL, fichier_source TEXT NOT NULL,
  ligne_source INTEGER NOT NULL
) WITHOUT ROWID;

CREATE TABLE machine (
  id TEXT PRIMARY KEY, agence TEXT NOT NULL, client_id TEXT NOT NULL REFERENCES client(id), type TEXT, marque TEXT,
  modele TEXT, date_mise_en_service TEXT, localisation TEXT, contrat_id TEXT REFERENCES contrat(id),
  fichier_source TEXT NOT NULL, ligne_source INTEGER NOT NULL
) WITHOUT ROWID;

-- Passages faits et passages planifiés : un dossier Relais par ligne.
CREATE TABLE intervention (
  id TEXT PRIMARY KEY, agence TEXT NOT NULL, client_id TEXT NOT NULL REFERENCES client(id),
  machine_id TEXT REFERENCES machine(id),
  machine_texte TEXT,              -- ce que le bon de Lyon écrit quand la machine n'est pas identifiée
  type TEXT NOT NULL, priorite TEXT, canal TEXT, symptome TEXT,
  technicien_id TEXT REFERENCES salarie(id),
  technicien_source TEXT,          -- matricule ou initiales, tels qu'écrits dans l'export
  date_demande TEXT, date_intervention TEXT NOT NULL, duree_min REAL,
  statut TEXT NOT NULL,            -- terminee, client_absent, annulee, planifiee, en_cours, en_attente_piece
  resultat TEXT, compte_rendu TEXT, date_saisie TEXT, intervention_origine TEXT,
  contrat_id TEXT REFERENCES contrat(id),
  contrat_via TEXT,                -- 'machine' (parc) ou 'client' (machine non identifiée)
  etat TEXT,                       -- état de départ du dossier
  fichier_source TEXT NOT NULL, ligne_source INTEGER NOT NULL
) WITHOUT ROWID;

CREATE TABLE planning (
  intervention_id TEXT PRIMARY KEY REFERENCES intervention(id), agence TEXT NOT NULL, creneau TEXT NOT NULL,
  piece_attendue TEXT, note TEXT, fichier_source TEXT NOT NULL,
  ligne_source INTEGER NOT NULL
) WITHOUT ROWID;

CREATE TABLE catalogue_piece (
  reference TEXT PRIMARY KEY, libelle TEXT NOT NULL, famille TEXT, marque TEXT, prix_achat REAL NOT NULL,
  prix_vente REAL NOT NULL, fichier_source TEXT NOT NULL, ligne_source INTEGER NOT NULL
) WITHOUT ROWID;

CREATE TABLE piece_posee (
  id INTEGER PRIMARY KEY, agence TEXT NOT NULL, intervention_id TEXT NOT NULL REFERENCES intervention(id),
  reference TEXT NOT NULL REFERENCES catalogue_piece(reference), quantite REAL NOT NULL,
  provenance TEXT NOT NULL,        -- 'saisie' (pieces_utilisees.csv) ou 'compte_rendu' (écrite, jamais saisie)
  extrait TEXT, fichier_source TEXT NOT NULL, ligne_source INTEGER NOT NULL
);

CREATE TABLE facture (
  numero TEXT PRIMARY KEY, agence TEXT NOT NULL,
  client_id TEXT,                  -- vide sur certaines factures Sage
  nature TEXT NOT NULL,
  date_facture TEXT NOT NULL, montant_ht REAL NOT NULL, montant_ttc REAL NOT NULL, date_reglement TEXT,
  reference_bon TEXT,              -- référence écrite dans l'export, même si le bon n'y figure pas
  intervention_id TEXT REFERENCES intervention(id),
  rapprochement TEXT,              -- 'reference' ou 'client_date_montant'
  ecart_rapprochement REAL,        -- écart en euros entre la facture et le montant calculé du bon rapproché
  fichier_source TEXT NOT NULL, ligne_source INTEGER NOT NULL
) WITHOUT ROWID;

CREATE TABLE tarif (
  agence TEXT NOT NULL, prestation TEXT NOT NULL, montant REAL NOT NULL, source TEXT NOT NULL,
  PRIMARY KEY (agence, prestation)
) WITHOUT ROWID;

-- Ce que chaque formule inclut (1) ou laisse facturer (0).
CREATE TABLE formule_contrat (
  formule TEXT PRIMARY KEY, deplacement INTEGER NOT NULL, main_oeuvre INTEGER NOT NULL, pieces INTEGER NOT NULL,
  controle INTEGER NOT NULL, source TEXT NOT NULL
) WITHOUT ROWID;

-- Mémo des achats : durée de garantie des pièces et façon de réclamer, par fabricant.
CREATE TABLE garantie_fabricant (
  fabricant TEXT PRIMARY KEY, duree_mois INTEGER NOT NULL, demarche TEXT NOT NULL, source TEXT NOT NULL
) WITHOUT ROWID;

-- Demandes déjà déposées ; certaines visent un bon antérieur à la période chargée, d'où l'absence de clé étrangère.
CREATE TABLE demande_garantie (
  id TEXT PRIMARY KEY, intervention_id TEXT NOT NULL, fabricant TEXT NOT NULL, reference TEXT NOT NULL,
  date_demande TEXT NOT NULL, montant REAL NOT NULL, statut TEXT NOT NULL, fichier_source TEXT NOT NULL,
  ligne_source INTEGER NOT NULL
) WITHOUT ROWID;

-- Numéro de série des machines qui ont reçu une pièce : les fabricants le demandent.
CREATE TABLE plaque_machine (
  machine_id TEXT PRIMARY KEY REFERENCES machine(id), numero_serie TEXT NOT NULL
) WITHOUT ROWID;

CREATE TABLE meta (cle TEXT PRIMARY KEY, valeur TEXT NOT NULL);

-- Résultats en JSON, longs à calculer et qui ne dépendent que de cette base.
CREATE TABLE precalcul (cle TEXT PRIMARY KEY, contenu TEXT NOT NULL);

CREATE INDEX intervention_client ON intervention(client_id);
CREATE INDEX intervention_agence_date ON intervention(agence, date_intervention);
CREATE INDEX piece_posee_intervention ON piece_posee(intervention_id);
CREATE INDEX facture_intervention ON facture(intervention_id);
