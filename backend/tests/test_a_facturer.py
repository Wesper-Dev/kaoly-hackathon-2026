"""File « à facturer avant la limite » : bons sans facture rattachée, encore dans les six semaines."""

import sqlite3
from datetime import date, timedelta

import pytest
from test_api import DEPART, client, confirmer, valider  # noqa: F401

EXPORT = date(2026, 12, 1)
SANS_DOUTE = "LY26-5134"


def lire(client, agence=""):  # noqa: F811
    reponse = client.get("/api/a-facturer", params={"agence": agence})
    assert reponse.status_code == 200
    return reponse.json()


def lire_trop_factures(client, agence=""):  # noqa: F811
    reponse = client.get("/api/a-facturer/trop-factures", params={"agence": agence})
    assert reponse.status_code == 200
    return reponse.json()


def test_la_file_compte_les_bons_sans_facture_encore_dans_le_delai(client):  # noqa: F811
    file = lire(client)
    assert (file["aujourdhui"], file["delai_jours"], file["urgence_jours"]) == ("2026-12-01", 42, 7)
    assert file["total"] == {"nombre": 317, "montant": 71509.2}
    assert file["urgent"] == {"nombre": 10, "montant": 2320.25}
    assert file["total"]["nombre"] == len(file["dossiers"])


def test_chaque_bon_est_termine_sans_facture_et_dans_le_delai(client):  # noqa: F811
    base = sqlite3.connect(DEPART)
    facturees = {numero for numero, in base.execute("SELECT intervention_id FROM facture WHERE intervention_id IS NOT NULL")}
    statuts = dict(base.execute("SELECT id, statut FROM intervention"))
    for bon in lire(client)["dossiers"]:
        limite = date.fromisoformat(bon["date"]) + timedelta(weeks=6)
        assert bon["echeance"] == limite.isoformat()
        assert bon["jours_restants"] == (limite - EXPORT).days >= 0
        assert bon["id"] not in facturees
        assert statuts[bon["id"]] in ("terminee", "client_absent")
        assert bon["montant"] > 0


def test_la_plus_proche_echeance_d_abord(client):  # noqa: F811
    dossiers = lire(client)["dossiers"]
    assert [d["jours_restants"] for d in dossiers] == sorted(d["jours_restants"] for d in dossiers)
    assert (dossiers[0]["id"], dossiers[0]["jours_restants"]) == ("LY26-5055", 1)


def test_montant_et_responsable_sont_ceux_du_dossier(client):  # noqa: F811
    for bon in lire(client)["dossiers"][:15]:
        dossier = client.get(f"/api/dossiers/{bon['id']}").json()
        assert bon["montant"] == dossier["facture_preparee"]["total_ht"]
        assert bon["responsable"] == dossier["responsable"]
        assert bon["client"] == dossier["client"]


def test_les_deux_agences_font_le_total(client):  # noqa: F811
    lyon, idf, ensemble = (lire(client, agence) for agence in ("lyon", "idf", ""))
    assert {d["agence"] for d in lyon["dossiers"]} == {"lyon"}
    for cle in ("total", "urgent", "a_confirmer"):
        assert lyon[cle]["nombre"] + idf[cle]["nombre"] == ensemble[cle]["nombre"]
        assert lyon[cle]["montant"] + idf[cle]["montant"] == pytest.approx(ensemble[cle]["montant"])
    assert client.get("/api/a-facturer", params={"agence": "lille"}).status_code == 422


def test_une_facture_possible_ou_un_montant_douteux_se_verifie(client):  # noqa: F811
    file = lire(client)
    points = {d["id"]: d["points"] for d in file["dossiers"]}
    assert any("facture sans référence" in point for point in points["LY26-5952"])
    assert any("Machine non identifiée" in point for point in points["LY26-5072"])
    assert points[SANS_DOUTE] == []
    assert file["a_confirmer"]["nombre"] == sum(bool(p) for p in points.values())


def test_un_bon_valide_quitte_la_file(client):  # noqa: F811
    avant = lire(client)
    assert valider(client, SANS_DOUTE).status_code == 200
    apres = lire(client)
    assert SANS_DOUTE not in [d["id"] for d in apres["dossiers"]]
    assert apres["urgent"] == {"nombre": 9, "montant": avant["urgent"]["montant"] - 135}


def test_un_compte_rendu_confirme_entre_dans_la_file(client):  # noqa: F811
    confirmer(client, bon="PLAN-2026-0182")
    assert "PLAN-2026-0182" in [d["id"] for d in lire(client)["dossiers"]]


def test_factures_trop_elevees_et_non_reglees(client):  # noqa: F811
    recu = lire_trop_factures(client)
    assert recu["total"] == {"nombre": 36, "montant": 4922.13}
    reglees = {n for n, in sqlite3.connect(DEPART).execute("SELECT numero FROM facture WHERE date_reglement IS NOT NULL")}
    for bon in recu["dossiers"]:
        assert bon["facture"] not in reglees
        assert bon["ecart"] == pytest.approx(bon["montant_facture"] - bon["montant_du"])
    ecarts = [bon["ecart"] for bon in recu["dossiers"]]
    assert ecarts == sorted(ecarts, reverse=True)
    assert lire_trop_factures(client, "idf")["total"] == {"nombre": 0, "montant": 0}


def test_une_facture_corrigee_quitte_la_liste(client):  # noqa: F811
    premier = lire_trop_factures(client)["dossiers"][0]["id"]
    assert valider(client, premier).status_code == 200
    assert premier not in [d["id"] for d in lire_trop_factures(client)["dossiers"]]
