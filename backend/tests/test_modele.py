"""Base construite et lecture des dossiers."""

import pytest

from relais.connecteurs.rapprochement import Bon, FactureSansReference, rapprocher
from relais.modele import charger_dossier, chercher_dossiers, ouvrir


@pytest.fixture(scope="module")
def conn():
    connexion = ouvrir()
    yield connexion
    connexion.close()


def test_la_base_est_legere(conn):
    chemin = conn.execute("PRAGMA database_list").fetchone()["file"]
    with open(chemin, "rb") as flux:
        assert flux.seek(0, 2) < 25_000_000


def test_aucun_doublon_et_deux_agences(conn):
    total, distincts = conn.execute("SELECT count(*), count(DISTINCT fichier_source || ligne_source) FROM intervention").fetchone()
    assert total == distincts
    assert {ligne[0] for ligne in conn.execute("SELECT DISTINCT agence FROM intervention")} == {"idf", "lyon"}


def test_toutes_les_factures_lyon_sans_reference_sont_rapprochees(conn):
    nombre = conn.execute("SELECT count(*) FROM facture WHERE rapprochement = 'client_date_montant'").fetchone()[0]
    assert nombre == 1721


def test_le_planning_du_1er_au_5_decembre(conn):
    bornes = conn.execute("""SELECT min(i.date_intervention), max(i.date_intervention), count(*)
                             FROM planning p JOIN intervention i ON i.id = p.intervention_id""").fetchone()
    assert tuple(bornes) == ("2026-12-01", "2026-12-05", 190)


def test_dossier_complet(conn):
    dossier = charger_dossier(conn, "LY25-0646")
    assert dossier["agence"] == "lyon" and dossier["etat"] == "facture_a_valider"
    assert dossier["client"]["nom"] == "Grand Hôtel Ambre Nord 3"
    assert dossier["contrat"] is None
    assert dossier["facture_historique"] == {"numero": "LY-F2025-00651", "total_ht": 86.0,
                                             "date": "2025-03-15", "rapprochement": "reference"}
    assert dossier["responsable"]["role"] == "comptabilite"
    assert all(evenement["source"] and evenement["date"] for evenement in dossier["evenements"])
    assert dossier["maj"] == max(evenement["date"] for evenement in dossier["evenements"])


def test_dossier_sous_contrat(conn):
    contrat = charger_dossier(conn, "LY26-1260")["contrat"]
    assert contrat["formule"] == "Essentiel" and contrat["actif"]
    assert contrat["couvre"] == {"deplacement": True, "main_oeuvre": False, "pieces": False, "controle": True}


def test_dossier_planifie_appartient_au_technicien(conn):
    dossier = charger_dossier(conn, "PLAN-2026-0008")
    assert dossier["etat"] == "planifie"
    assert dossier["responsable"]["id"] == "E059"
    assert dossier["planning"]["piece_attendue"] == "COMP-KAL-114"


def test_dossier_inconnu(conn):
    with pytest.raises(LookupError):
        charger_dossier(conn, "LY99-0000")


def test_recherche_sans_accent_ni_casse(conn):
    assert "LY25-0646" in [d["id"] for d in chercher_dossiers(conn, "grand hotel AMBRE nord 3", agence="lyon")]
    assert chercher_dossiers(conn, "ly25-0646")[0]["id"] == "LY25-0646"
    assert chercher_dossiers(conn, "100%") == []


def test_filtres_de_recherche(conn):
    dossiers = chercher_dossiers(conn, agence="lyon", etat="planifie", limite=5)
    assert len(dossiers) == 5
    assert all(d["agence"] == "lyon" and d["etat"] == "planifie" for d in dossiers)


def test_rapprochement_un_pour_un_au_montant_le_plus_proche():
    factures = [FactureSansReference("F1", "C1", "2026-04-20", 155.0),
                FactureSansReference("F2", "C1", "2026-04-20", 198.0)]
    bons = [Bon("B1", "C1", "2026-04-10", (198.0,)), Bon("B2", "C1", "2026-04-01", (155.0,)),
            Bon("B3", "C2", "2026-04-10", (155.0,)), Bon("B4", "C1", "2026-04-25", (155.0,))]
    assert rapprocher(factures, bons) == {"F1": ("B2", 0.0), "F2": ("B1", 0.0)}
