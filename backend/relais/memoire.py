"""Ce que les humains ajoutent au dossier : compte rendu, corrections signées, prise en charge, validation.

Tout est écrit dans une copie de travail ; la base de départ n'est jamais modifiée.
"""

import hashlib
import json
import math
import os
import shutil
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path

from relais.modele import BASE_DE_DEPART, charger_dossier, ouvrir, sans_accent
from relais.regles import calculer_facture

ROLES = ("Technicien", "Comptabilité", "Service devis", "Service client")
# Postes de l'export RH qui tiennent la facturation ou en répondent.
POSTES_DE_FACTURATION = ("Assistante facturation", "Comptable", "Comptable (agence Lyon)", "Responsable comptable",
                         "Directeur administratif et financier", "Directeur d'agence Lyon")

TABLES = """
CREATE TABLE IF NOT EXISTS dossier (
  id TEXT PRIMARY KEY REFERENCES intervention(id), maj TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evenement (
  id INTEGER PRIMARY KEY, dossier_id TEXT NOT NULL REFERENCES intervention(id), type TEXT NOT NULL, date TEXT NOT NULL,
  auteur TEXT NOT NULL, texte TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ticket (
  id INTEGER PRIMARY KEY, dossier_id TEXT NOT NULL REFERENCES intervention(id), contenu TEXT NOT NULL,
  auteur TEXT NOT NULL, date TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS evenement_dossier ON evenement(dossier_id, id);
CREATE INDEX IF NOT EXISTS ticket_dossier ON ticket(dossier_id, id);
CREATE TABLE IF NOT EXISTS facture_preparee (
  dossier_id TEXT PRIMARY KEY REFERENCES intervention(id), contenu TEXT NOT NULL, validee_par TEXT NOT NULL,
  validee_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS paiement (
  dossier_id TEXT PRIMARY KEY REFERENCES intervention(id), session_id TEXT NOT NULL UNIQUE, url TEXT NOT NULL,
  montant_ttc REAL NOT NULL, paye_le TEXT
);
CREATE TABLE IF NOT EXISTS demande_devis (
  dossier_id TEXT PRIMARY KEY REFERENCES intervention(id), objet TEXT NOT NULL, transmise_le TEXT NOT NULL,
  pris_par TEXT, pris_le TEXT
);
CREATE TABLE IF NOT EXISTS correction (
  id INTEGER PRIMARY KEY, dossier_id TEXT NOT NULL REFERENCES intervention(id), client_id TEXT NOT NULL,
  ligne_id INTEGER NOT NULL, regle_code TEXT NOT NULL, regle_source TEXT NOT NULL, libelle TEXT NOT NULL,
  champ TEXT NOT NULL, ancienne_valeur REAL NOT NULL, valeur REAL NOT NULL, raison TEXT NOT NULL,
  auteur TEXT NOT NULL, date TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS journal (
  id INTEGER PRIMARY KEY, date TEXT NOT NULL, dossier_id TEXT NOT NULL, mode TEXT NOT NULL, motif_secours TEXT
);
"""


class Introuvable(Exception):
    pass


class Conflit(Exception):
    pass


class Invalide(Exception):
    pass


class Interdit(Exception):
    pass


# --- Copie de travail ---


def chemin_travail() -> Path:
    chemin = Path(os.environ.get("RELAIS_DB") or Path(tempfile.gettempdir()) / "relais-travail.sqlite")
    if chemin.resolve() == BASE_DE_DEPART.resolve():
        raise RuntimeError("RELAIS_DB désigne la base de départ : choisir un autre fichier pour la copie de travail")
    return chemin


def en_demonstration() -> bool:
    return os.environ.get("RELAIS_DEMO") == "1"


def preparer_travail() -> None:
    """Garde la copie de travail ; en démonstration seulement, une base de départ plus récente la remplace."""
    travail = chemin_travail()
    if not travail.exists() or (en_demonstration() and travail.stat().st_mtime < BASE_DE_DEPART.stat().st_mtime):
        restaurer()
        return
    with lecture() as conn:
        conn.executescript(TABLES)


def restaurer() -> None:
    """Recopie la base de départ dans la copie de travail, en une transaction : les lectures en cours finissent d'abord."""
    with tempfile.TemporaryDirectory(prefix="relais-copie-") as dossier:
        chemin = Path(dossier) / "copie.sqlite"
        shutil.copyfile(BASE_DE_DEPART, chemin)
        with closing(ouvrir(str(chemin))) as copie, closing(sqlite3.connect(chemin_travail())) as travail:
            copie.executescript(TABLES)
            copie.backup(travail)


@contextmanager
def lecture():
    conn = ouvrir(str(chemin_travail()))
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def ecriture():
    """Une écriture à la fois : tout est enregistré, ou rien."""
    with lecture() as conn:
        conn.execute("BEGIN IMMEDIATE")
        with conn:
            yield conn


@contextmanager
def ecriture_signee(auteur: str):
    """Sans compte utilisateur, la signature est déclarée : un salarié en poste ou un rôle de démonstration."""
    with ecriture() as conn:
        en_poste = conn.execute("SELECT 1 FROM salarie WHERE nom = ? AND date_sortie IS NULL", (auteur,)).fetchone()
        if auteur not in ROLES and not en_poste:
            raise Invalide(f"Signature inconnue : choisir un salarié en poste ou un rôle ({', '.join(ROLES)})")
        yield conn


@contextmanager
def ecriture_de_facture(auteur: str):
    """Valider ou corriger une facture revient à la comptabilité ; l'identité reste déclarée."""
    with ecriture_signee(auteur) as conn:
        postes = [ligne["poste"] for ligne in conn.execute("SELECT poste FROM salarie WHERE nom = ? AND date_sortie IS NULL", (auteur,))]
        if auteur != "Comptabilité" and not set(postes) & set(POSTES_DE_FACTURATION):
            raise Interdit("Valider ou corriger une facture revient à la comptabilité ou à son responsable : changer de profil")
        yield conn


def maintenant() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


# --- Lecture d'un dossier ---


def lire_dossier(conn, dossier_id: str) -> dict:
    exiger_dossier(conn, dossier_id)
    dossier = charger_dossier(conn, dossier_id)
    ecrit = conn.execute("SELECT * FROM dossier WHERE id = ?", (dossier_id,)).fetchone()
    dossier |= {
        "evenements": dossier["evenements"] + lire_evenements(conn, dossier_id),
        "facture_preparee": lire_facture(conn, dossier_id),
        "demande_devis": lire_devis(conn, dossier_id),
        "ticket": lire_ticket(conn, dossier_id),
    }
    if ecrit:
        dossier["maj"] = ecrit["maj"]
    return dossier


def exiger_dossier(conn, dossier_id: str) -> None:
    if not conn.execute("SELECT 1 FROM intervention WHERE id = ?", (dossier_id,)).fetchone():
        raise Introuvable(f"Dossier inconnu : {dossier_id}")


def lire_evenements(conn, dossier_id: str) -> list[dict]:
    lignes = conn.execute("SELECT type, date, auteur, texte FROM evenement WHERE dossier_id = ? ORDER BY id", (dossier_id,))
    return [{**ligne, "source": "Relais"} for ligne in lignes]


def lire_ticket(conn, dossier_id: str) -> dict | None:
    ligne = conn.execute("SELECT * FROM ticket WHERE dossier_id = ? ORDER BY id DESC LIMIT 1", (dossier_id,)).fetchone()
    return ligne and json.loads(ligne["contenu"]) | {"auteur": ligne["auteur"], "date": ligne["date"]}


def lire_devis(conn, dossier_id: str) -> dict | None:
    ligne = conn.execute("SELECT * FROM demande_devis WHERE dossier_id = ?", (dossier_id,)).fetchone()
    return ligne and {"objet": ligne["objet"], "etat": "prise" if ligne["pris_par"] else "transmise",
                      **{cle: ligne[cle] for cle in ("transmise_le", "pris_par", "pris_le")}}


def lister_devis_en_attente(conn) -> list[dict]:
    """Demandes que personne n'a prises, la plus ancienne d'abord."""
    lignes = conn.execute(
        """SELECT d.dossier_id, i.agence, d.objet, d.transmise_le, c.id, c.nom, c.ville
           FROM demande_devis d JOIN intervention i ON i.id = d.dossier_id JOIN client c ON c.id = i.client_id
           WHERE d.pris_par IS NULL ORDER BY d.transmise_le, d.dossier_id""")
    return [{"dossier": ligne["dossier_id"], "agence": ligne["agence"],
             "client": {cle: ligne[cle] for cle in ("id", "nom", "ville")},
             "objet": ligne["objet"], "transmise_le": ligne["transmise_le"]} for ligne in lignes]


def lire_facture(conn, dossier_id: str) -> dict:
    """La facture validée est figée ; avant cela, elle est recalculée avec les corrections connues."""
    figee = conn.execute("SELECT * FROM facture_preparee WHERE dossier_id = ?", (dossier_id,)).fetchone()
    if figee:
        return json.loads(figee["contenu"]) | {
            "etat": "validee", "validee_par": figee["validee_par"], "validee_le": figee["validee_le"]}
    facture = calculer(conn, dossier_id)
    return facture | {"empreinte": calculer_empreinte(facture), "etat": "a_valider", "validee_par": None, "validee_le": None}


def calculer_empreinte(facture: dict) -> str:
    """Change dès qu'une ligne, un total ou un point à vérifier change : elle dit quelle facture a été lue."""
    return hashlib.sha256(json.dumps(facture, sort_keys=True).encode()).hexdigest()


def calculer(conn, dossier_id: str, sans_correction: int | None = None) -> dict:
    ticket = lire_ticket(conn, dossier_id)
    corrections = [c for c in corrections_applicables(conn, dossier_id, calculer_facture(conn, dossier_id, ticket))
                   if c["id"] != sans_correction]
    return calculer_facture(conn, dossier_id, ticket, corrections)


# --- Écritures ---


def noter(conn, dossier_id: str, type_: str, auteur: str, texte: str) -> str:
    """Ajoute un événement à la ligne de temps et met à jour la date du dossier."""
    date = maintenant()
    conn.execute("INSERT INTO evenement (dossier_id, type, date, auteur, texte) VALUES (?, ?, ?, ?, ?)",
                 (dossier_id, type_, date, auteur, texte))
    conn.execute("INSERT INTO dossier (id, maj) VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET maj = excluded.maj",
                 (dossier_id, date))
    return date


def changer_etat(conn, dossier_id: str, etat: str) -> None:
    conn.execute("UPDATE intervention SET etat = ? WHERE id = ?", (etat, dossier_id))


def exiger_facture_ouverte(conn, dossier_id: str) -> None:
    exiger_dossier(conn, dossier_id)
    validee = conn.execute("SELECT validee_par FROM facture_preparee WHERE dossier_id = ?", (dossier_id,)).fetchone()
    if validee:
        raise Conflit(f"Facture déjà validée par {validee['validee_par']}")


def exiger_facture_validee(conn, dossier_id: str) -> dict:
    exiger_dossier(conn, dossier_id)
    facture = lire_facture(conn, dossier_id)
    if facture["etat"] != "validee":
        raise Conflit("Facture pas encore validée")
    return facture


def enregistrer_ticket(conn, dossier_id: str, ticket: dict, auteur: str) -> None:
    exiger_facture_ouverte(conn, dossier_id)
    exiger_points_regles(ticket)
    exiger_references(conn, ticket["pieces"])
    numero = conn.execute("INSERT INTO ticket (dossier_id, contenu, auteur, date) VALUES (?, ?, ?, ?)",
                          (dossier_id, json.dumps(ticket, ensure_ascii=False), auteur, maintenant())).lastrowid
    facture = calculer(conn, dossier_id)
    exiger_totaux_finis(facture)
    sans_facture = "" if facture["lignes"] else f" {facture['motif']} Aucune facture à préparer."
    date = noter(conn, dossier_id, "compte_rendu", auteur, resumer_ticket(ticket) + sans_facture)
    conn.execute("UPDATE ticket SET date = ? WHERE id = ?", (date, numero))
    avancer_apres_ticket(conn, dossier_id, facture)
    if ticket["demande_devis"]:
        transmettre_devis(conn, dossier_id, ticket["demande_devis"]["objet"], auteur)


def avancer_apres_ticket(conn, dossier_id: str, facture: dict) -> None:
    """Une annulation ou une absence déjà facturée n'ouvre pas de nouvelle facture."""
    if facture["lignes"] and not absence_deja_facturee(conn, dossier_id):
        changer_etat(conn, dossier_id, "facture_a_valider")
    elif not facture["lignes"]:
        conn.execute("UPDATE intervention SET etat = 'clos' WHERE id = ? AND etat <> 'facture'", (dossier_id,))


def absence_deja_facturee(conn, dossier_id: str) -> dict | None:
    statut = conn.execute("SELECT statut FROM intervention WHERE id = ?", (dossier_id,)).fetchone()["statut"]
    return charger_dossier(conn, dossier_id)["facture_historique"] if statut == "client_absent" else None


def refuser_absence_deja_facturee(conn, dossier_id: str) -> None:
    facture = absence_deja_facturee(conn, dossier_id)
    if facture:
        raise Conflit(f"Client absent, passage déjà facturé : {facture['numero']} du {facture['date']}")


def exiger_points_regles(ticket: dict | None) -> None:
    if ticket and ticket["a_confirmer"]:
        raise Conflit(f"Points à régler d'abord : {' ; '.join(ticket['a_confirmer'])}")


def exiger_totaux_finis(facture: dict) -> None:
    if not all(math.isfinite(facture[total]) for total in ("total_ht", "tva", "total_ttc")):
        raise Invalide("Le total calculé n'est pas un nombre valable : vérifier les quantités et les prix")


def exiger_references(conn, pieces: list[dict]) -> None:
    connues = {p["reference"] for p in lire_catalogue(conn)}
    for piece in pieces:
        if piece["reference"] not in connues:
            raise Invalide(f"Choisir une référence du catalogue pour « {piece['libelle']} »")


def resumer_ticket(ticket: dict) -> str:
    def lister(pieces):
        return ", ".join(f"{p['quantite']} × {p['reference'] or p['libelle']}" for p in pieces) or "aucune"

    resultat = {True: "panne résolue", False: "panne non résolue", None: "résultat non précisé"}[ticket["resolu"]]
    return (f"Pièces posées : {lister(ticket['pieces'])}. À commander : {lister(ticket['pieces_a_commander'])}. "
            f"{resultat.capitalize()}.")


def transmettre_devis(conn, dossier_id: str, objet: str, auteur: str) -> None:
    date = noter(conn, dossier_id, "devis", auteur, f"Demande transmise au service devis : {objet}")
    conn.execute(
        """INSERT INTO demande_devis (dossier_id, objet, transmise_le) VALUES (?, ?, ?)
           ON CONFLICT(dossier_id) DO UPDATE SET objet = excluded.objet""", (dossier_id, objet, date))


def valider_facture(conn, dossier_id: str, auteur: str, points_regles: list[str], empreinte: str) -> None:
    """`points_regles` : codes de `a_verifier` déclarés vérifiés. `empreinte` : celle de la facture affichée."""
    exiger_facture_ouverte(conn, dossier_id)
    etat = conn.execute("SELECT etat FROM intervention WHERE id = ?", (dossier_id,)).fetchone()["etat"]
    facture = calculer(conn, dossier_id)
    if empreinte != calculer_empreinte(facture):
        raise Conflit("La facture a changé, relisez-la")
    if etat != "facture_a_valider" or not facture["lignes"]:
        raise Conflit(f"Aucune facture à valider : {facture['motif'] or 'dossier déjà traité'}")
    refuser_absence_deja_facturee(conn, dossier_id)
    exiger_points_regles(lire_ticket(conn, dossier_id))
    rien_a_facturer = facture["total_ht"] == 0
    if facture["bloquee"] and not rien_a_facturer:
        raise Conflit(f"Facture bloquée : {facture['motif']}")
    restants = [doute["texte"] for doute in facture["a_verifier"] if doute["code"] not in points_regles]
    if restants:
        raise Conflit(f"Points à vérifier d'abord : {' ; '.join(restants)}")
    texte = "Rien à facturer, confirmé" if rien_a_facturer else f"Facture validée : {facture['total_ht']:.2f} € HT"
    texte += "".join(f". Vérifié : {doute['texte']}" for doute in facture["a_verifier"])
    date = noter(conn, dossier_id, "validation", auteur, texte)
    conn.execute("INSERT INTO facture_preparee VALUES (?, ?, ?, ?)",
                 (dossier_id, json.dumps(facture | {"empreinte": empreinte}, ensure_ascii=False), auteur, date))
    changer_etat(conn, dossier_id, "facture_validee")


def prendre(conn, dossier_id: str, auteur: str) -> None:
    """Le premier qui clique prend la demande de devis ; le dossier garde son responsable."""
    exiger_dossier(conn, dossier_id)
    devis = lire_devis(conn, dossier_id)
    if devis is None:
        raise Conflit("Aucune demande de devis à prendre sur ce dossier")
    if devis["pris_par"] == auteur:
        return
    if devis["pris_par"]:
        raise Conflit(f"Déjà pris par {devis['pris_par']}")
    date = noter(conn, dossier_id, "prise_en_charge", auteur, f"{auteur} prend la demande de devis")
    conn.execute("UPDATE demande_devis SET pris_par = ?, pris_le = ? WHERE dossier_id = ?", (auteur, date, dossier_id))


def noter_dictee(conn, dossier_id: str, mode: str, motif_secours: str | None) -> None:
    conn.execute("INSERT INTO journal (date, dossier_id, mode, motif_secours) VALUES (?, ?, ?, ?)",
                 (maintenant(), dossier_id, mode, motif_secours))


# --- Corrections ---


def corriger(conn, dossier_id: str, ligne_id: int, champ: str, valeur: float, raison: str, auteur: str) -> dict:
    exiger_facture_ouverte(conn, dossier_id)
    refuser_absence_deja_facturee(conn, dossier_id)
    ligne = next((x for x in calculer(conn, dossier_id)["lignes"] if x["id"] == ligne_id), None)
    if ligne is None:
        raise Introuvable(f"Ligne {ligne_id} absente de la facture")
    date = noter(conn, dossier_id, "correction", auteur,
                 f"{ligne['libelle']}, {champ.replace('_', ' ')} : {ligne[champ]:g} → {valeur:g}. Raison : {raison}")
    curseur = conn.execute(
        """INSERT INTO correction (dossier_id, client_id, ligne_id, regle_code, regle_source, libelle, champ,
                                   ancienne_valeur, valeur, raison, auteur, date)
           SELECT id, client_id, ?, ?, ?, ?, ?, ?, ?, ?, ?, ? FROM intervention WHERE id = ?""",
        (ligne_id, ligne["regle"]["code"], ligne["regle"]["source"], ligne["libelle"], champ, ligne[champ], valeur,
         raison, auteur, date, dossier_id))
    changer_etat(conn, dossier_id, "facture_a_valider")
    exiger_totaux_finis(calculer(conn, dossier_id))
    return lire_correction(conn, curseur.lastrowid)


def previsualiser_correction(conn, dossier_id: str, **champs) -> dict:
    """Portée qu'aurait la correction : elle est appliquée, mesurée, puis annulée."""
    conn.execute("SAVEPOINT apercu")
    try:
        return mesurer_portee(conn, corriger(conn, dossier_id, **champs)["id"])
    finally:
        conn.execute("ROLLBACK TO apercu")


def mesurer_portee(conn, correction_id: int) -> dict:
    """Autres dossiers à valider dont le total change, et ce total avant et après."""
    autres = qui_dautre(conn, correction_id)
    avant, apres = (round(sum(d[total] for d in autres["dossiers"]), 2) for total in ("total_actuel", "total_corrige"))
    return {"nombre": autres["nombre"], "total_avant": avant, "total_apres": apres, "ecart": round(apres - avant, 2),
            "euros_en_jeu": autres["euros_en_jeu"]}


def lire_correction(conn, correction_id: int) -> dict:
    ligne = conn.execute("SELECT * FROM correction WHERE id = ?", (correction_id,)).fetchone()
    if ligne is None:
        raise Introuvable(f"Correction inconnue : {correction_id}")
    return dict(ligne)


def corrections_applicables(conn, dossier_id: str, facture: dict) -> list[dict]:
    """Une quantité ne vaut que dans son dossier ; un prix de pièce vaut partout ; un autre prix, chez le même client."""
    lignes = conn.execute(
        """SELECT * FROM correction
           WHERE dossier_id = :dossier OR (champ = 'prix_unitaire' AND (
             regle_code = 'PIECE_CATALOGUE' OR client_id = (SELECT client_id FROM intervention WHERE id = :dossier)))
           ORDER BY id""", {"dossier": dossier_id})
    presentes = {(x["regle"]["code"], x["regle"]["source"], x["libelle"]) for x in facture["lignes"]}
    return [dict(c) for c in lignes if (c["regle_code"], c["regle_source"], c["libelle"]) in presentes]


def qui_dautre(conn, correction_id: int) -> dict:
    """Autres dossiers encore à valider où la correction change le total. Lecture seule."""
    correction = lire_correction(conn, correction_id)
    dossiers = [ecart for candidat in dossiers_candidats(conn, correction)
                if (ecart := mesurer_ecart(conn, candidat, correction_id))["ecart"]]
    return {"correction": correction, "nombre": len(dossiers), "dossiers": dossiers,
            "euros_en_jeu": round(sum(abs(d["ecart"]) for d in dossiers), 2)}


def dossiers_candidats(conn, correction: dict) -> list:
    if correction["champ"] != "prix_unitaire":
        return []
    if correction["regle_code"] == "PIECE_CATALOGUE":
        filtre = """(i.id IN (SELECT p.intervention_id FROM piece_posee p
                              JOIN catalogue_piece k ON k.reference = p.reference WHERE k.libelle = :libelle)
                     OR i.id IN (SELECT dossier_id FROM ticket))"""
    else:
        filtre = "i.client_id = :client_id"
    return conn.execute(
        f"""SELECT i.id, i.agence, c.nom AS client, i.date_intervention AS date
            FROM intervention i JOIN client c ON c.id = i.client_id
            WHERE i.etat = 'facture_a_valider' AND i.id <> :dossier_id AND {filtre}
            ORDER BY i.date_intervention DESC""", correction).fetchall()


def mesurer_ecart(conn, candidat, correction_id: int) -> dict:
    actuel = calculer(conn, candidat["id"], sans_correction=correction_id)["total_ht"]
    corrige = calculer(conn, candidat["id"])["total_ht"]
    return {**candidat, "total_actuel": actuel, "total_corrige": corrige, "ecart": round(corrige - actuel, 2)}


# --- Catalogue et poses passées, pour aider à reconnaître une pièce ---


def lire_catalogue(conn) -> list[dict]:
    return [dict(p) for p in conn.execute("SELECT reference, libelle, famille, marque FROM catalogue_piece ORDER BY reference")]


def chercher_pieces(conn, q: str, limite: int = 20) -> list[dict]:
    mots = sans_accent(q).split()
    trouvees = [p for p in lire_catalogue(conn)
                if all(mot in sans_accent(f"{p['reference']} {p['libelle']} {p['marque'] or ''}") for mot in mots)]
    return [{"reference": p["reference"], "libelle": p["libelle"]} for p in trouvees[:limite]]


def references_frequentes(conn, machine: dict) -> list[str]:
    """Références déjà posées : d'abord sur ce type et cette marque de machine, puis sur toutes."""
    lignes = conn.execute(
        """SELECT p.reference FROM piece_posee p JOIN intervention i ON i.id = p.intervention_id
           LEFT JOIN machine m ON m.id = i.machine_id
           GROUP BY p.reference
           ORDER BY sum(coalesce(m.type = ? AND m.marque = ?, 0)) DESC, count(*) DESC, p.reference""",
        (machine["type"], machine["marque"]))
    return [ligne["reference"] for ligne in lignes]
