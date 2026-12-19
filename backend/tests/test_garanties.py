"""Garanties constructeur : cas réels de la base, au jour de l'export."""

import csv
from pathlib import Path

import pytest
from test_api import client  # noqa: F401

from relais.garanties import lire_garanties
from relais.modele import ouvrir

DATA = Path(__file__).parents[2] / "data"
COMPRESSEUR = "INT-IDF-2026-18888"


@pytest.fixture(scope="module")
def garanties():
    conn = ouvrir(str(Path(__file__).parents[2] / "db" / "relais.sqlite"))
    yield lire_garanties(conn)
    conn.close()


def test_compresseur_glaceo_a_reclamer(garanties):
    piece = next(p for p in garanties["pieces"] if p["dossier"] == COMPRESSEUR)
    assert (piece["reference"], piece["prix_achat"], piece["montant"]) == ("COMP-GLA-100", 502.3, 567.3)
    assert (piece["posee_le"], piece["limite"], piece["jours_restants"]) == ("2026-10-08", "2026-12-07", 6)
    assert piece["fin_garantie"] == "2027-09-29"


def test_encore_reclamables(garanties):
    total = garanties["reclamables"]
    assert (total["nombre"], round(total["montant"])) == (18, 4722)
    assert total["nombre"] == len(garanties["pieces"])
    assert total["montant"] == pytest.approx(sum(p["montant"] for p in garanties["pieces"]))


def test_douze_mois(garanties):
    """Une charnière universelle, sans marque, reste dehors : l'analyse du matin la comptait (139 et 99)."""
    annee = garanties["douze_mois"]
    assert (annee["eligibles"], annee["non_reclamees"]) == (138, {"nombre": 98, "montant": 22538.54})


def test_tri_par_urgence_dans_le_delai(garanties):
    jours = [p["jours_restants"] for p in garanties["pieces"]]
    assert jours == sorted(jours)
    assert jours[0] >= 0 and jours[-1] <= garanties["regle"]["delai_jours"]


def test_aucune_demande_deja_deposee(garanties):
    with open(DATA / "stock/garanties_constructeur.csv", encoding="utf-8") as fichier:
        deposees = {(d["intervention_id"], d["ref_piece"]) for d in csv.DictReader(fichier)}
    assert ("INT-IDF-2026-19283", "COMP-INO-100") in deposees
    assert not deposees & {(p["dossier"], p["reference"]) for p in garanties["pieces"]}


def test_consommables_exclus(garanties):
    assert not [p for p in garanties["pieces"] if "-UNI-" in p["reference"]]


def test_piece_du_seul_compte_rendu_a_part(garanties):
    assert [p["dossier"] for p in garanties["a_confirmer"]] == ["LY26-5908"]
    assert "LY26-5908" not in {p["dossier"] for p in garanties["pieces"]}


def test_acceptation_passee(garanties):
    assert garanties["acceptation"] == {"acceptees": 37, "tranchees": 51, "taux": 0.7255, "hors_delai": 11, "en_attente": 22}


def test_regle_lue_dans_le_memo(garanties):
    assert garanties["regle"] == {"delai_jours": 60, "forfait": 65, "source": "documents/garanties_fabricants.md"}


def test_texte_de_la_demande(garanties):
    piece = next(p for p in garanties["pieces"] if p["dossier"] == COMPRESSEUR)
    for attendu in ("Glacéo", "COMP-GLA-100", "08/10/2026", "29/09/2025", "502,30 €", "65,00 €", "567,30 €", "GL25670325"):
        assert attendu in piece["texte"]
    assert piece["client"] not in piece["texte"]
    assert "plaque signalétique" in piece["demarche"]


def test_route(client, garanties):
    reponse = client.get("/api/garanties")
    assert reponse.status_code == 200, reponse.text
    assert reponse.json() == garanties
