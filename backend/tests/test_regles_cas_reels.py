"""Cas réels du § 14, relus dans les exports bruts puis recalculés depuis la base."""

import csv
from pathlib import Path

import pytest
from relais.modele import ouvrir
from relais.regles import calculer_facture
from relais.regles.registre import REGLES

DATA = Path(__file__).parents[2] / "data"


@pytest.fixture(scope="module")
def conn():
    connexion = ouvrir()
    yield connexion
    connexion.close()


def emis_dans_l_export(bon):
    idf = bon.startswith("INT-IDF")
    fichier = "factures_idf_sage.csv" if idf else "factures_lyon_ebp.csv"
    cle, montant = ("intervention_id", "montant_ht") if idf else ("Réf. bon", "Total HT")
    with open(DATA / "finance" / fichier, encoding="utf-8-sig", newline="") as flux:
        for ligne in csv.DictReader(flux, delimiter="," if idf else ";"):
            if ligne[cle] == bon:
                return float("".join(ligne[montant].split()).replace(",", "."))
    raise LookupError(bon)


@pytest.mark.parametrize("bon, du, emis", [
    ("INT-IDF-2026-13872", 470.12, 470.12),
    ("LY26-0646", 626.12, 626.12),
    ("LY26-2004", 385.12, 385.12),
    ("LY26-1260", 471.12, 540.12),
    ("LY25-0646", 1244.52, 86.0),
])
def test_montant_du_et_montant_emis(conn, bon, du, emis):
    assert emis_dans_l_export(bon) == pytest.approx(emis, abs=0.005)
    assert calculer_facture(conn, bon)["total_ht"] == pytest.approx(du, abs=0.005)


def test_ly25_0646_ligne_par_ligne(conn):
    lignes = calculer_facture(conn, "LY25-0646")["lignes"]
    assert [(ligne["regle"]["code"], ligne["quantite"], ligne["prix_unitaire"], ligne["montant"]) for ligne in lignes] == [
        ("DEPLACEMENT_RETOUR", 1, 0, 0),
        ("MO_HORS_CONTRAT", 1, 86, 86),
        ("PIECE_CATALOGUE", 1, 1158.52, 1158.52),
    ]


def test_la_piece_oubliee_vient_du_compte_rendu(conn):
    lignes = calculer_facture(conn, "LY25-0646")["lignes"]
    piece = next(ligne for ligne in lignes if ligne["regle"]["code"] == "PIECE_CATALOGUE")
    assert piece["montant"] == 1158.52
    assert "COMP-KAL-100" in piece["extrait_dictee"]


def test_le_ticket_remplace_pieces_et_duree(conn):
    ticket = {"pieces": [{"reference": "VEVAP-FRI-100", "quantite": 2, "extrait": "deux ventilateurs"}],
              "pieces_a_commander": [{"reference": "COMP-KAL-100", "quantite": 1}], "duree_heures": 1.5}
    facture = calculer_facture(conn, "LY25-0646", ticket)
    assert facture["total_ht"] == pytest.approx(1.5 * 86 + 2 * 299.12)
    assert facture["lignes"][-1]["extrait_dictee"] == "deux ventilateurs"


def test_une_reference_inconnue_est_refusee(conn):
    with pytest.raises(ValueError, match="INCONNUE-1"):
        calculer_facture(conn, "LY25-0646", {"pieces": [{"reference": "INCONNUE-1", "quantite": 1}]})


def test_un_dossier_inconnu_est_refuse(conn):
    with pytest.raises(LookupError):
        calculer_facture(conn, "LY99-0000")


def test_les_clauses_citees_existent_dans_les_documents():
    for texte, source in REGLES.values():
        fichier, _, clause = source.partition(", « ")
        assert clause.rstrip(" »") in (DATA / fichier).read_text(encoding="utf-8"), (texte, source)
