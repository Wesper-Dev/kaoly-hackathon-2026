# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Mesure la base et le moteur, puis écrit db/MESURES.md : uv run db/mesurer.py"""

import random
from collections import Counter

from build_db import BASE, montants_possibles
from hypothese_annuelle import MOIS_DE_PREUVE, montant, section_hypothese
from relais.connecteurs.rapprochement import Bon, FactureSansReference, rapprocher
from relais.modele import ouvrir
from relais.preuve import CLASSES, LIBELLES, TOLERANCE_EUROS, rejouer_mois
from relais.regles.tarif import TAUX_TVA
from verifier_indicateurs import section_indicateurs

MOIS_CLOS = ["2025-12"] + [f"2026-{mois:02d}" for mois in range(1, 10)]
TIRAGES = 3


def pourcentage(nombre: int, sur: int) -> str:
    return f"{100 * nombre / sur:.1f} % ({nombre} sur {sur})".replace(".", ",")


def additionner(rejeux: list[dict], *cles: str) -> str:
    nombre, sur = 0, 0
    for mesure in rejeux:
        for cle in cles:
            mesure = mesure[cle]
        nombre, sur = nombre + mesure["nombre"], sur + mesure["sur"]
    return pourcentage(nombre, sur)


def section_base(conn) -> list[str]:
    lignes = ["## La base", "", f"- Taille : {BASE.stat().st_size / 1e6:.1f} Mo.".replace(".", ",", 1)]
    for table in ("client", "machine", "contrat", "intervention", "planning", "piece_posee", "facture"):
        comptes = conn.execute(f"SELECT agence, count(*) FROM {table} GROUP BY agence ORDER BY agence")
        lignes.append(f"- `{table}` : " + ", ".join(f"{nombre} {agence}" for agence, nombre in comptes) + ".")
    ecrites = conn.execute("SELECT count(*) FROM piece_posee WHERE provenance = 'compte_rendu'").fetchone()[0]
    resolus = conn.execute("""SELECT sum(technicien_id IS NOT NULL), count(*) FROM intervention
                              WHERE agence = 'lyon' AND statut != 'planifiee'""").fetchone()
    hors_tva = conn.execute("SELECT count(*) FROM facture WHERE abs(montant_ttc - montant_ht * ?) > 0.02",
                            (1 + TAUX_TVA,)).fetchone()[0]
    return lignes + [
        f"- Pièces écrites sur un bon et jamais saisies : {ecrites}.",
        f"- Initiales de Lyon rattachées à une seule personne : {pourcentage(*resolus)}. Le reste garde ses initiales.",
        f"- Factures dont la TVA n'est pas de {TAUX_TVA:.0%} à 2 centimes près : {hors_tva}.", ""]


def section_agences(conn) -> list[str]:
    lignes = [f"## Couverture et justesse, {MOIS_CLOS[0]} à {MOIS_CLOS[-1]}", "",
              "Couverture : part des bons relevant de la grille calculée sans demander de revue.",
              "Justesse : accord à 1 € près avec la facture émise, sur les seules factures qui citent leur bon. Deux versions :",
              "avec les seules pièces saisies à l'époque, puis avec les pièces retrouvées dans le texte du bon. La seconde est",
              "la facture que Relais prépare ; elle s'écarte de l'émis chaque fois qu'une pièce écrite n'a pas été facturée.", "",
              "| Agence | Couverture | Hors contrat, pièces saisies | Hors contrat, pièces retrouvées "
              "| Sous contrat, pièces saisies | Sous contrat, pièces retrouvées |", "|---|---|---|---|---|---|"]
    rejeux_par_agence = {agence: [rejouer_mois(conn, agence, mois) for mois in MOIS_CLOS] for agence in ("idf", "lyon")}
    for agence, rejeux in rejeux_par_agence.items():
        lignes.append(f"| {agence} | {additionner(rejeux, 'couverture')} "
                      f"| {additionner(rejeux, 'justesse', 'hors_contrat')} "
                      f"| {additionner(rejeux, 'justesse_avec_pieces_retrouvees', 'hors_contrat')} "
                      f"| {additionner(rejeux, 'justesse', 'sous_contrat')} "
                      f"| {additionner(rejeux, 'justesse_avec_pieces_retrouvees', 'sous_contrat')} |")
    return lignes + ["", desaccords_sous_contrat(rejeux_par_agence["lyon"]), ""]


def desaccords_sous_contrat(rejeux: list[dict]) -> str:
    desaccords = [bon for rejeu in rejeux for bon in rejeu["bons"]
                  if bon["calculable"] and bon["sous_contrat"] and bon["rapprochement"] == "reference"
                  and abs(bon["montant_facture"] - bon["montant_du_saisi"]) > TOLERANCE_EUROS]
    a_tort = sum(bon["classement"] == "a_tort" for bon in desaccords)
    return ("À Lyon, sous contrat, part des désaccords classés « facturé à tort », au tarif hors contrat à 1 € près : "
            f"{pourcentage(a_tort, len(desaccords))}.")


def section_mois(conn) -> list[str]:
    preuve = rejouer_mois(conn, "lyon", MOIS_DE_PREUVE)
    delai = conn.execute("""SELECT max(julianday(f.date_facture) - julianday(i.date_intervention))
        FROM facture f JOIN intervention i ON i.id = f.intervention_id
        WHERE f.agence = 'lyon' AND f.rapprochement = 'reference'""").fetchone()[0]
    saisie = conn.execute("""SELECT max(julianday(date_saisie) - julianday(date_intervention)) FROM intervention
        WHERE agence = 'lyon'""").fetchone()[0]
    euros, ecartes = preuve["euros"], preuve["faux_positifs_ecartes"]
    motifs = Counter(bon["motif"] for bon in preuve["bons"] if bon["classement"] == "a_revoir")
    motif_faux_positifs = "que la jointure par référence aurait comptés comme écarts"
    entiers = sum(bon["classement"] == "oublie" and bon["facture"] is None for bon in preuve["bons"])
    return [
        f"## Le mois de preuve : Lyon, {MOIS_DE_PREUVE}", "",
        f"Choix : à Lyon, un bon est saisi au plus {saisie:.0f} jours après le passage et facturé au plus {delai:.0f} jours",
        "après. Au 1er décembre, tout ce qui concerne ce mois est donc arrivé.", "",
        f"{preuve['total']} interventions faites (client absent compris, annulées exclues).", "",
        "| Classement | Bons | Euros HT |", "|---|---:|---:|",
        *[f"| {LIBELLES[classe]} | {preuve[classe]} | {montant(euros[classe])} |" for classe in CLASSES],
        *[f"| exclu : {motif} | {nombre} | |" for motif, nombre in preuve["exclus"].items()], "",
        f"- Au périmètre du contrat : {preuve['au_contrat']['nombre']} écarts, {montant(preuve['au_contrat']['montant'], 2)}. Les "
        f"{preuve['hors_contrat']['nombre']} autres sont des contrôles d'étanchéité, hors contrat "
        f"({montant(preuve['hors_contrat']['montant'])}).",
        f"- Écarts potentiels à quantité écrite ou sans pièce : {montant(euros['oublie_quantite_ecrite'])}.",
        f"- Écarts potentiels à quantité supposée : {montant(euros['oublie_quantite_supposee'])}, "
        f"sur {preuve['oublie_quantite_supposee']} bons, dont {montant(fluide_sans_poids(conn, preuve['bons']))} de fluide "
        "compté 1 kg sans poids écrit.",
        f"- Bons sans facture retrouvée : {entiers} ({montant(euros['oublie_bons'])}).",
        f"- Factures dont le total n'inclut pas la pièce écrite : {preuve['oublie'] - entiers} ({montant(euros['oublie_pieces'])}, à une pièce par bon).",
        f"- Faux positifs écartés : {ecartes['nombre']} bons ({montant(ecartes['euros'])}) {motif_faux_positifs}.",
        "- Euros « facturé à tort » : trop facturé, à rendre. Euros « à revoir » : montants en jeu, pas des pertes.",
        *[f"- À revoir, {nombre} bons : {motif}" for motif, nombre in motifs.most_common()], ""]


def fluide_sans_poids(conn, bons: list[dict]) -> float:
    lignes = conn.execute("""SELECT p.intervention_id, p.quantite * c.prix_vente AS montant FROM piece_posee p
        JOIN catalogue_piece c ON c.reference = p.reference
        WHERE c.famille = 'FLUID' AND p.provenance = 'compte_rendu'""")
    ecarts = {bon["id"] for bon in bons if bon["classement"] == "oublie" and bon["part_supposee"]}
    return sum(ligne["montant"] for ligne in lignes if ligne["intervention_id"] in ecarts)


def bons_de_lyon(conn) -> dict[str, Bon]:
    lignes = conn.execute("""SELECT id, client_id, date_intervention FROM intervention
                             WHERE agence = 'lyon' AND statut IN ('terminee', 'client_absent') ORDER BY id""")
    return {ligne["id"]: Bon(*ligne, montants_possibles(conn, ligne["id"])) for ligne in lignes}


def section_rapprochement(conn) -> list[str]:
    """Masque des références connues, en même nombre que les factures sans référence, et compte les retrouvées."""
    bons = bons_de_lyon(conn)
    factures = conn.execute("""SELECT numero, client_id, date_facture, montant_ht, intervention_id, rapprochement
                               FROM facture WHERE agence = 'lyon' AND intervention_id IS NOT NULL ORDER BY numero""")
    par_origine = {"reference": [], "client_date_montant": []}
    for facture in factures:
        par_origine[facture["rapprochement"]].append(facture)
    connues, sans_reference = par_origine["reference"], par_origine["client_date_montant"]
    taux = [_references_retrouvees(bons, connues, sans_reference, graine) for graine in range(TIRAGES)]
    proches = conn.execute("SELECT count(*) FROM facture WHERE ecart_rapprochement <= ?", (TOLERANCE_EUROS,)).fetchone()[0]
    return [
        "## Factures de Lyon sans référence de bon", "",
        f"- {len(sans_reference)} factures rapprochées par client, date et montant, dont {proches} à 1 € près.",
        f"- Contrôle : on masque {len(sans_reference)} références connues, puis on les cherche de la même façon.",
        "  Bon exact retrouvé : " + " ; ".join(pourcentage(*resultat) for resultat in taux) + ".",
        "- Limite : deux bons du même client au même montant peuvent être confondus. Un bon sans facture qui pourrait",
        "  correspondre à une facture ainsi rapprochée passe « à revoir », jamais en écart potentiel.", ""]


def _references_retrouvees(bons: dict, connues: list, sans_reference: list, graine: int) -> tuple[int, int]:
    masquees = random.Random(graine).sample(connues, len(sans_reference))
    numeros = {facture["numero"] for facture in masquees}
    pris = {facture["intervention_id"] for facture in connues + sans_reference if facture["numero"] not in numeros}
    associations = rapprocher([FactureSansReference(*tuple(facture)[:4]) for facture in masquees],
                              [bon for bon_id, bon in bons.items() if bon_id not in pris])
    retrouvees = sum(associations.get(facture["numero"], (None,))[0] == facture["intervention_id"]
                     for facture in masquees)
    return retrouvees, len(masquees)


def mesurer() -> str:
    conn = ouvrir(str(BASE))
    entete = ["# Mesures du lot A", "", "Fichier écrit par `uv run db/mesurer.py`. Ne pas modifier à la main.",
              "Données 100 % synthétiques. Montants HT.", ""]
    return "\n".join(entete + section_base(conn) + section_agences(conn) + section_mois(conn)
                     + section_rapprochement(conn) + section_indicateurs(conn) + section_hypothese(conn))


if __name__ == "__main__":
    BASE.with_name("MESURES.md").write_text(mesurer(), encoding="utf-8")
