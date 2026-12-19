"""Contrat des routes du § 6, sur une copie temporaire de la vraie base de départ."""

import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from relais import api

DEPART = Path(__file__).parents[2] / "db" / "relais.sqlite"
BON = "LY25-0646"
DICTEE = "J'ai remplacé le compresseur COMP-KAL-100, une heure, ça marche. Le client veut un devis pour une vitrine neuve."


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAIS_DB", str(tmp_path / "travail.sqlite"))
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with TestClient(api.app) as client:
        yield client


def dicter(client, texte=DICTEE, bon=BON):
    reponse = client.post("/api/dictee", json={"texte": texte, "intervention_id": bon})
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


def confirmer(client, texte=DICTEE, bon=BON):
    reponse = client.post(f"/api/dossiers/{bon}/ticket", json={"ticket": dicter(client, texte, bon), "auteur": "Rémi"})
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


def ligne_piece(facture):
    return next(ligne for ligne in facture["lignes"] if ligne["regle"]["code"].startswith("PIECE"))


def test_sante(client):
    sante = client.get("/api/sante").json()
    assert sante["etat"] == "ok"
    assert sante["mode_ia"] == "secours"
    assert re.match(r"\d{4}-\d\d-\d\d", sante["date_base"])


def test_recherche(client):
    assert BON in [d["id"] for d in client.get("/api/dossiers", params={"q": BON}).json()]
    assert {d["agence"] for d in client.get("/api/dossiers", params={"agence": "lyon"}).json()} == {"lyon"}
    assert client.get("/api/dossiers", params={"q": "introuvable-zzz"}).json() == []


def test_dossier_complet(client):
    dossier = client.get(f"/api/dossiers/{BON}").json()
    assert {"id", "agence", "etat", "maj", "client", "machine", "contrat", "responsable", "evenements", "prochaine_action",
            "facture_historique", "facture_preparee", "demande_devis", "ticket"} <= dossier.keys()
    assert dossier["id"] == BON
    assert dossier["facture_historique"]["total_ht"] == 86


def test_dossier_inconnu(client):
    for methode, route, corps in [
        ("GET", "", None), ("GET", "/facture", None), ("POST", "/facture/valider", {"auteur": "A"}),
        ("POST", "/devis/prendre", {"auteur": "A"}), ("POST", "/ticket", {"auteur": "A", "ticket": {"mode": "ia"}}),
    ]:
        assert client.request(methode, f"/api/dossiers/INCONNU{route}", json=corps).status_code == 404
    assert client.post("/api/dictee", json={"texte": "rien", "intervention_id": "INCONNU"}).status_code == 404


def test_dictee_non_enregistree(client):
    avant = client.get(f"/api/dossiers/{BON}").json()
    ticket = dicter(client)
    assert (ticket["mode"], ticket["duree_heures"], ticket["resolu"]) == ("secours", 1, True)
    assert [p["reference"] for p in ticket["pieces"]] == ["COMP-KAL-100"]
    assert ticket["demande_devis"] == {"objet": "Une vitrine neuve"}
    assert client.get(f"/api/dossiers/{BON}").json() == avant


def test_dictee_vide_refusee(client):
    assert client.post("/api/dictee", json={"texte": "  ", "intervention_id": BON}).status_code == 422


def test_ticket_enregistre_et_calcule(client):
    avant = client.get(f"/api/dossiers/{BON}").json()
    dossier = confirmer(client)
    assert dossier["maj"] > avant["maj"]
    assert dossier["etat"] == "facture_a_valider"
    assert dossier["prochaine_action"] == {"libelle": "Valider la facture", "role": "comptabilite"}
    assert dossier["demande_devis"]["etat"] == "transmise"
    assert "Rémi" in [e["auteur"] for e in dossier["evenements"]]
    facture = dossier["facture_preparee"]
    assert ligne_piece(facture)["extrait_dictee"]
    assert facture["total_ht"] == pytest.approx(sum(ligne["montant"] for ligne in facture["lignes"]))
    assert all(ligne["regle"].keys() >= {"code", "texte", "source"} for ligne in facture["lignes"])
    assert client.get(f"/api/dossiers/{BON}/facture").json() == facture
    assert client.get(f"/api/dossiers/{BON}").json() == dossier


def test_ticket_refuse_reference_absente_ou_inconnue(client):
    for reference in (None, "COMP-KAL-999"):
        ticket = dicter(client)
        ticket["pieces"][0]["reference"] = reference
        reponse = client.post(f"/api/dossiers/{BON}/ticket", json={"ticket": ticket, "auteur": "Rémi"})
        assert reponse.status_code == 422
        assert "catalogue" in reponse.json()["detail"]


def test_ticket_refuse_un_montant(client):
    ticket = {**dicter(client), "total_ht": 12}
    assert client.post(f"/api/dossiers/{BON}/ticket", json={"ticket": ticket, "auteur": "Rémi"}).status_code == 422


def test_signature_obligatoire(client):
    for route in ("facture/valider", "devis/prendre"):
        assert client.post(f"/api/dossiers/{BON}/{route}", json={"auteur": " "}).status_code == 422


def test_validation_fige_la_facture(client):
    attendue = confirmer(client)["facture_preparee"]
    dossier = client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Claire"}).json()
    facture = dossier["facture_preparee"]
    assert dossier["etat"] == "facture_validee"
    assert (facture["etat"], facture["validee_par"]) == ("validee", "Claire")
    assert facture["validee_le"]
    assert (facture["total_ht"], facture["lignes"]) == (attendue["total_ht"], attendue["lignes"])
    assert client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Paul"}).status_code == 409
    correction = {"ligne_id": facture["lignes"][0]["id"], "champ": "quantite", "valeur": 2, "raison": "x", "auteur": "Paul"}
    assert client.post(f"/api/dossiers/{BON}/facture/corriger", json=correction).status_code == 409
    nouveau = {"ticket": {"mode": "secours"}, "auteur": "Rémi"}
    assert client.post(f"/api/dossiers/{BON}/ticket", json=nouveau).status_code == 409


def test_je_prends(client):
    confirmer(client)
    dossier = client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Lucie"}).json()
    assert (dossier["demande_devis"]["etat"], dossier["demande_devis"]["pris_par"]) == ("prise", "Lucie")
    assert dossier["demande_devis"]["pris_le"]
    assert dossier["responsable"]["nom"] == "Lucie"
    assert dossier["evenements"][-1]["auteur"] == "Lucie"
    deuxieme = client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Marc"})
    assert deuxieme.status_code == 409
    assert "Lucie" in deuxieme.json()["detail"]


def test_un_seul_preneur_quand_deux_cliquent_ensemble(client):
    confirmer(client)
    with ThreadPoolExecutor(8) as ensemble:
        codes = list(ensemble.map(
            lambda n: client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": f"Agent {n}"}).status_code, range(8)))
    assert sorted(codes) == [200] + [409] * 7


def test_prendre_avant_la_dictee(client):
    """Ordre de la démo : le service devis prend le dossier, puis le technicien dicte."""
    pris = client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Lucie"}).json()
    assert (pris["responsable"]["nom"], pris["demande_devis"]) == ("Lucie", None)
    assert pris["responsable"]["depuis"]
    dossier = confirmer(client)
    assert (dossier["responsable"]["nom"], dossier["demande_devis"]["etat"]) == ("Lucie", "transmise")


def test_recherche_suit_l_etat_du_dossier(client):
    confirmer(client)
    client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Claire"})
    assert [d["id"] for d in client.get("/api/dossiers", params={"etat": "facture_validee"}).json()] == [BON]


def test_devis_suit_la_facture_validee(client):
    confirmer(client)
    dossier = client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Claire"}).json()
    assert dossier["prochaine_action"] == {"libelle": "Prendre la demande de devis", "role": "devis"}


def test_facture_bloquee_non_validable(client):
    bon = client.get("/api/dossiers", params={"etat": "planifie"}).json()[0]["id"]
    refus = client.post(f"/api/dossiers/{bon}/facture/valider", json={"auteur": "Claire"})
    assert refus.status_code == 409


def test_recherche_au_catalogue(client):
    trouvees = client.get("/api/catalogue", params={"q": "compresseur kalda"}).json()
    assert "COMP-KAL-100" in [p["reference"] for p in trouvees]
    assert all(p.keys() == {"reference", "libelle"} for p in trouvees)
    assert len(client.get("/api/catalogue").json()) == 20
    assert client.get("/api/catalogue", params={"q": "zzz"}).json() == []


def test_choix_classes_par_poses_passees(client):
    piece = dicter(client, "résistance remplacée")["pieces"][0]
    assert piece["reference"] is None
    assert len(piece["choix"]) == 5


def test_preuve(client):
    preuve = client.get("/api/preuve", params={"agence": "lyon", "mois": "2026-09"})
    assert preuve.status_code == 200
    assert {"total", "exclus", "juste", "oublie", "a_tort", "a_revoir", "euros", "exemples"} <= preuve.json().keys()
    assert "bons" not in preuve.json()
    assert client.get("/api/preuve", params={"agence": "lyon", "mois": "septembre"}).status_code == 422
    assert client.get("/api/preuve", params={"agence": "lille", "mois": "2026-09"}).status_code == 422


def test_reset_restaure_sans_toucher_la_base_de_depart(client):
    empreinte = DEPART.read_bytes()
    avant = client.get(f"/api/dossiers/{BON}").json()
    confirmer(client)
    assert client.post("/api/demo/reset").json()["etat"] == "ok"
    assert client.get(f"/api/dossiers/{BON}").json() == avant
    assert DEPART.read_bytes() == empreinte


def test_travail_conserve_au_redemarrage(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAIS_DB", str(tmp_path / "travail.sqlite"))
    with TestClient(api.app) as client:
        client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Lucie"})
    with TestClient(api.app) as client:
        assert client.get(f"/api/dossiers/{BON}").json()["responsable"]["nom"] == "Lucie"


def test_interface_servie_par_l_api(client, tmp_path, monkeypatch):
    (tmp_path / "dist" / "assets").mkdir(parents=True)
    (tmp_path / "dist" / "index.html").write_text("<!doctype html>accueil")
    (tmp_path / "dist" / "assets" / "a.js").write_text("1")
    monkeypatch.setattr(api, "INTERFACE", tmp_path / "dist")
    assert "accueil" in client.get("/").text
    assert "accueil" in client.get("/d/LY25-0646").text
    assert client.get("/assets/a.js").text == "1"
    assert "accueil" in client.get("/..%2f..%2ftravail.sqlite").text
    inconnue = client.get("/api/inconnue")
    assert (inconnue.status_code, inconnue.headers["content-type"]) == (404, "application/json")
