"""Mesure de l'analyseur de secours sur 50 bons réels de Lyon étiquetés (tests/donnees/bons_lyon_50.jsonl)."""

import json
from pathlib import Path

import pytest

from relais import ia

BONS = [json.loads(ligne) for ligne in (Path(__file__).parent / "donnees" / "bons_lyon_50.jsonl").read_text("utf-8").splitlines()]
ATTENDUES = [p for bon in BONS for p in bon["attendu"]["pieces_posees"] + bon["attendu"]["pieces_a_commander"]]
CATALOGUE = [{"reference": r, "libelle": lib, "famille": r.split("-")[0], "marque": None}
             for r, lib in {(p["reference"], p["libelle"]) for p in ATTENDUES}]


def lire(texte):
    return ia.comprendre(texte, {}, CATALOGUE)


def familles(pieces):
    return sorted((p["reference"] if isinstance(p, dict) else p.reference or p.choix[0].reference).split("-")[0] for p in pieces)


@pytest.fixture(autouse=True)
def sans_cle(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)


@pytest.mark.parametrize("bon", BONS, ids=lambda bon: bon["id"])
def test_references_lues(bon):
    ticket = lire(bon["texte"])
    assert [p.reference for p in ticket.pieces] == [p["reference"] for p in bon["attendu"]["pieces_posees"]]
    assert [p.reference for p in ticket.pieces_a_commander] == [p["reference"] for p in bon["attendu"]["pieces_a_commander"]]


@pytest.mark.parametrize("bon", [b for b in BONS if b["texte_sans_reference"]], ids=lambda bon: bon["id"])
def test_piece_reconnue_sans_sa_reference(bon):
    ticket = lire(bon["texte_sans_reference"])
    assert familles(ticket.pieces) == familles(bon["attendu"]["pieces_posees"])
    assert familles(ticket.pieces_a_commander) == familles(bon["attendu"]["pieces_a_commander"])


@pytest.mark.parametrize("bon", BONS, ids=lambda bon: bon["id"])
def test_resultat_jamais_invente(bon):
    ticket = lire(bon["texte"])
    assert ticket.resolu in (bon["attendu"]["resolu"], None)
    assert (ticket.resolu is None) is ("Panne résolue ou non ?" in ticket.a_confirmer)


def test_resultat_lu_quand_il_est_dit():
    muets = [b["id"] for b in BONS if b["attendu"]["resolu"] is not None and lire(b["texte"]).resolu is None]
    assert muets == []


@pytest.mark.parametrize("bon", BONS, ids=lambda bon: bon["id"])
def test_devis_ferme_seulement_s_il_est_demande(bon):
    assert bool(lire(bon["texte"]).demande_devis) is (bon["attendu"]["demande_devis"] == "oui")


def test_devis_evoque_a_confirmer():
    ticket = lire("VP faite, RAS sauf armoire ancienne, prévoir remplacement (devis ?)")
    assert ticket.demande_devis is None
    assert any("evis" in question for question in ticket.a_confirmer)
