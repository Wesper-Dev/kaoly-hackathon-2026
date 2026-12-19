# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Construit db/relais.sqlite à partir des exports de data/ : uv run db/build_db.py"""

import json
import os
import re
import sqlite3
import sys
from collections import defaultdict
from dataclasses import asdict, replace
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "backend"))

from relais.connecteurs import idf, lyon
from relais.connecteurs.commun import Lot, lire_csv, nombre
from relais.connecteurs.rapprochement import Bon, FactureSansReference, rapprocher
from relais.indicateurs import calculer_historique
from relais.modele import ouvrir
from relais.passage import lire_passage
from relais.preuve import calculer_trop_factures
from relais.regles.facture import STATUTS_A_VENIR, etablir_facture

DATA = RACINE / "data"
BASE = RACINE / "db" / "relais.sqlite"
SCHEMA = RACINE / "db" / "schema.sql"
GRILLE = "documents/grille_tarifaire_2026.md"
CONDITIONS = "documents/conditions_contrats_2026.md"
GARANTIES = "documents/garanties_fabricants.md"
PRESTATIONS_GRILLE = {"Déplacement": "deplacement", "Main-d'œuvre": "main_oeuvre", "Contrôle": "controle_etancheite"}
PRESTATIONS_FORMULE = {"Dépannage : déplacement": "deplacement", "Dépannage : main-d'œuvre": "main_oeuvre",
                       "Dépannage : pièces": "pieces", "Contrôle d'étanchéité": "controle"}
ETATS_A_VENIR = {"planifiee": "planifie", "en_cours": "en_cours", "en_attente_piece": "en_attente_piece"}
TOLERANCE_EUROS = 1


def date_export() -> date:
    schema = json.loads((DATA / "SCHEMA.json").read_text(encoding="utf-8"))
    return date.fromisoformat(schema["_meta"]["export_date"])


def lignes_tableau(chemin: str) -> list[tuple[int, list[str]]]:
    lignes = (DATA / chemin).read_text(encoding="utf-8").splitlines()
    return [(numero, [cellule.strip() for cellule in ligne.strip("|").split("|")])
            for numero, ligne in enumerate(lignes, start=1) if ligne.startswith("|")]


def lire_tarifs() -> list[dict]:
    tarifs = []
    for numero, (libelle, montant_idf, montant_lyon) in lignes_tableau(GRILLE):
        prestation = next((code for debut, code in PRESTATIONS_GRILLE.items() if libelle.startswith(debut)), None)
        if prestation:
            tarifs += [{"agence": agence, "prestation": prestation, "montant": float(re.match(r"\d+", montant)[0]),
                        "source": f"{GRILLE}, ligne {numero}"}
                       for agence, montant in ((idf.AGENCE, montant_idf), (lyon.AGENCE, montant_lyon))]
    return tarifs


def lire_formules() -> list[dict]:
    (_, entete), *lignes = lignes_tableau(CONDITIONS)
    formules = {nom: {"formule": nom} for nom in entete[1:]}
    numeros = []
    for numero, (libelle, *cellules) in lignes:
        prestation = next((code for debut, code in PRESTATIONS_FORMULE.items() if libelle.startswith(debut)), None)
        if prestation:
            numeros.append(numero)
            for nom, cellule in zip(entete[1:], cellules, strict=True):
                formules[nom][prestation] = cellule.startswith("inclus")
    source = f"{CONDITIONS}, lignes {min(numeros)} à {max(numeros)}"
    return [formule | {"source": source} for formule in formules.values()]


def lire_catalogue() -> list[dict]:
    fichier = "stock/catalogue_pieces.csv"
    return [{"reference": ligne["ref"], "libelle": ligne["libelle"], "famille": ligne["famille"],
             "marque": ligne["marque"], "prix_achat": nombre(ligne["prix_achat_ht"]),
             "prix_vente": nombre(ligne["prix_vente_ht"]), "fichier_source": fichier, "ligne_source": numero}
            for numero, ligne in lire_csv(DATA, fichier)]


def lire_garanties_fabricants() -> list[dict]:
    _, _, *lignes = lignes_tableau(GARANTIES)
    return [{"fabricant": fabricant, "duree_mois": int(re.match(r"\d+", duree)[0]), "demarche": demarche,
             "source": f"{GARANTIES}, ligne {numero}"} for numero, (fabricant, duree, demarche) in lignes]


def lire_regle_garantie() -> list[dict]:
    texte = (DATA / GARANTIES).read_text(encoding="utf-8")
    return [{"cle": "garantie_delai_jours", "valeur": re.search(r"dans les (\d+) jours", texte)[1]},
            {"cle": "garantie_forfait", "valeur": re.search(r"forfait main-d'œuvre de (\d+) €", texte)[1]},
            {"cle": "garantie_source", "valeur": GARANTIES}]


def lire_demandes_garantie() -> list[dict]:
    fichier = "stock/garanties_constructeur.csv"
    return [{"id": ligne["demande_id"], "intervention_id": ligne["intervention_id"], "fabricant": ligne["fabricant"],
             "reference": ligne["ref_piece"], "date_demande": ligne["date_demande"],
             "montant": nombre(ligne["montant_reclame_ht"]), "statut": ligne["statut"], "fichier_source": fichier,
             "ligne_source": numero} for numero, ligne in lire_csv(DATA, fichier)]


def lire_plaques(conn: sqlite3.Connection) -> list[dict]:
    machines = {ligne["machine_id"] for ligne in conn.execute(
        "SELECT machine_id FROM intervention WHERE id IN (SELECT intervention_id FROM piece_posee)")}
    return [{"machine_id": ligne["equipement_id"], "numero_serie": ligne["numero_serie"]}
            for _, ligne in lire_csv(DATA, "parc/parc_equipements.csv")
            if ligne["equipement_id"] in machines and ligne["numero_serie"]]


def inserer(conn: sqlite3.Connection, table: str, lignes: list[dict]) -> None:
    if lignes:
        colonnes = list(lignes[0])
        conn.executemany(f"INSERT INTO {table} ({', '.join(colonnes)}) VALUES ({', '.join('?' * len(colonnes))})",
                         [tuple(ligne[colonne] for colonne in colonnes) for ligne in lignes])


def contrat_du_passage(passage, contrats_machine: dict, contrats_client: dict) -> tuple[str | None, str | None]:
    """Contrat de la machine ; à défaut de machine identifiée, celui du client en vigueur, sinon le dernier."""
    if passage.machine_id:
        contrat_id = contrats_machine.get(passage.machine_id)
        return contrat_id, "machine" if contrat_id else None
    contrats = contrats_client.get(passage.client_id)
    if not contrats:
        return None, None
    jour = passage.date_intervention
    en_vigueur = [c for c in contrats if c.date_debut <= jour <= (c.date_fin or jour)]
    return max(en_vigueur or contrats, key=lambda contrat: contrat.date_debut).id, "client"


def lignes_intervention(lot: Lot) -> list[dict]:
    contrats_client = defaultdict(list)
    for contrat in lot.contrats:
        contrats_client[contrat.client_id].append(contrat)
    contrats_machine = {machine.id: machine.contrat_id for machine in lot.machines}
    lignes = []
    for passage in lot.interventions:
        contrat_id, via = contrat_du_passage(passage, contrats_machine, contrats_client)
        lignes.append(asdict(passage) | {"contrat_id": contrat_id, "contrat_via": via})
    return lignes


def lignes_facture(lot: Lot) -> list[dict]:
    passages = {passage.id for passage in lot.interventions}
    return [asdict(facture) | {
        "intervention_id": facture.reference_bon if facture.reference_bon in passages else None,
        "rapprochement": "reference" if facture.reference_bon in passages else None} for facture in lot.factures]


def inserer_lot(conn: sqlite3.Connection, lot: Lot) -> None:
    for table, elements in (("client", lot.clients), ("salarie", lot.salaries), ("contrat", lot.contrats),
                            ("machine", lot.machines)):
        inserer(conn, table, [asdict(element) for element in elements])
    inserer(conn, "intervention", lignes_intervention(lot))
    inserer(conn, "planning", [asdict(creneau) for creneau in lot.planning])
    inserer(conn, "piece_posee", [asdict(piece) for piece in lot.pieces])
    inserer(conn, "facture", lignes_facture(lot))


def montants_possibles(conn: sqlite3.Connection, intervention_id: str) -> tuple[float, ...]:
    """Ce que le bureau a pu facturer : les pièces saisies seulement, avec le contrat ou en l'oubliant."""
    passage = lire_passage(conn, intervention_id)
    saisi = replace(passage, pieces=tuple(piece for piece in passage.pieces if not piece.quantite_supposee))
    return tuple({etablir_facture(saisi)["total_ht"], etablir_facture(replace(saisi, contrat=None))["total_ht"]})


def rapprocher_factures_lyon(conn: sqlite3.Connection) -> None:
    factures = [FactureSansReference(*ligne) for ligne in conn.execute(
        """SELECT numero, client_id, date_facture, montant_ht FROM facture
           WHERE agence = 'lyon' AND nature = 'intervention' AND reference_bon IS NULL ORDER BY numero""")]
    bons = [Bon(*ligne, montants_possibles(conn, ligne["id"])) for ligne in conn.execute(
        """SELECT i.id, i.client_id, i.date_intervention FROM intervention i
           WHERE i.agence = 'lyon' AND i.statut IN ('terminee', 'client_absent')
             AND NOT EXISTS (SELECT 1 FROM facture f WHERE f.intervention_id = i.id) ORDER BY i.id""")]
    conn.executemany(
        """UPDATE facture SET intervention_id = ?, rapprochement = 'client_date_montant', ecart_rapprochement = ?
           WHERE numero = ?""",
        [(bon, ecart, numero) for numero, (bon, ecart) in rapprocher(factures, bons).items()])


def etat_de_depart(conn: sqlite3.Connection, intervention_id: str, emis: float | None) -> str:
    passage = lire_passage(conn, intervention_id)
    if passage.statut in STATUTS_A_VENIR:
        return ETATS_A_VENIR[passage.statut]
    du = etablir_facture(passage)["total_ht"]
    if emis is None:
        return "facture_a_valider" if du else "clos"
    return "facture" if abs(emis - du) <= TOLERANCE_EUROS else "facture_a_valider"


def fixer_etats(conn: sqlite3.Connection) -> None:
    passages = conn.execute("""SELECT i.id, f.montant_ht FROM intervention i
                               LEFT JOIN facture f ON f.intervention_id = i.id ORDER BY i.id""").fetchall()
    conn.executemany("UPDATE intervention SET etat = ? WHERE id = ?",
                     [(etat_de_depart(conn, ligne["id"], ligne["montant_ht"]), ligne["id"]) for ligne in passages])


def construire() -> None:
    export = date_export()
    historique = export.replace(year=export.year - 2).isoformat()
    douze_mois = export.replace(year=export.year - 1).isoformat()
    chantier = BASE.with_name(f"{BASE.name}.{os.getpid()}")
    sqlite3.connect(chantier).close()
    conn = ouvrir(str(chantier))
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    catalogue = lire_catalogue()
    references = {piece["reference"] for piece in catalogue}
    inserer(conn, "meta", [{"cle": "date_export", "valeur": export.isoformat()}])
    inserer(conn, "tarif", lire_tarifs())
    inserer(conn, "formule_contrat", lire_formules())
    inserer(conn, "catalogue_piece", catalogue)
    inserer(conn, "meta", lire_regle_garantie())
    inserer(conn, "garantie_fabricant", lire_garanties_fabricants())
    inserer(conn, "demande_garantie", lire_demandes_garantie())
    inserer_lot(conn, idf.lire(DATA, douze_mois, references))
    inserer_lot(conn, lyon.lire(DATA, historique, references))
    inserer(conn, "plaque_machine", lire_plaques(conn))
    rapprocher_factures_lyon(conn)
    fixer_etats(conn)
    inserer(conn, "precalcul", [
        {"cle": cle, "contenu": json.dumps(calculer(conn), ensure_ascii=False)}
        for cle, calculer in (("indicateurs", calculer_historique), ("trop_factures", calculer_trop_factures))])
    conn.commit()
    conn.execute("VACUUM")
    conn.close()
    chantier.replace(BASE)  # D'un seul coup : un serveur en marche ne lit jamais une base à moitié écrite.


if __name__ == "__main__":
    construire()
    print(f"{BASE} : {BASE.stat().st_size / 1e6:.1f} Mo")
