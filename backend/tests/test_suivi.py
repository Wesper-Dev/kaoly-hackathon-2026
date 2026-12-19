"""Page de suivi : ce qu'un client voit de son dossier, et surtout ce qu'il ne voit pas."""

import json

import pytest
from test_api import BON, client, confirmer  # noqa: F401

from relais import memoire

CHAMPS_VISIBLES = {"dossier", "client", "machine", "etat", "derniere_etape", "prochaine_etape", "responsable", "devis", "maj"}


def lien(client, bon=BON):
    reponse = client.post(f"/api/dossiers/{bon}/suivi/lien")
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


def suivre(client, bon=BON):
    reponse = client.get("/api" + lien(client, bon)["adresse"])
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


def premier(client, etat):
    return client.get("/api/dossiers", params={"etat": etat}).json()[0]["id"]


def test_suivi_d_un_dossier(client):
    suivi = suivre(client)
    assert suivi.keys() == CHAMPS_VISIBLES
    assert suivi["client"] == "Grand Hôtel Ambre Nord 3"
    assert suivi["derniere_etape"] == {"libelle": "Facture émise", "date": "2025-03-15"}
    assert suivi["responsable"] == "Maxime Rodriguez"


def test_ni_montant_ni_note_interne(client):
    ligne = client.get(f"/api/dossiers/{BON}/facture").json()["lignes"][-1]
    client.post(f"/api/dossiers/{BON}/facture/corriger", json={
        "ligne_id": ligne["id"], "champ": "prix_unitaire", "valeur": 777, "raison": "geste pour client pénible",
        "auteur": "Comptabilité"})
    confirmer(client)
    client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Comptabilité"})
    visible = json.dumps(suivre(client), ensure_ascii=False)
    for interne in ("777", "863", "1035", "86", "€", "pénible", "COMP-KAL-100", "PIECE_CATALOGUE", "vitrine neuve"):
        assert interne not in visible


def test_chaque_etat_a_ses_mots(client):
    planifie = suivre(client, premier(client, "planifie"))
    assert planifie["etat"] == "Passage planifié"
    assert "entre" in planifie["prochaine_etape"]
    assert planifie["derniere_etape"] is None
    for etat in ("en_cours", "en_attente_piece", "facture", "clos"):
        assert suivre(client, premier(client, etat))["etat"]


@pytest.mark.parametrize("statut, libelle", [
    ("annulee", "Passage annulé"), ("client_absent", "Passage du technicien, sans rencontre sur place")])
def test_passage_sans_intervention_dit_tel_quel(client, statut, libelle):
    with memoire.lecture() as conn:
        bon = conn.execute("SELECT id FROM intervention WHERE statut = ? AND etat = 'clos' LIMIT 1", (statut,)).fetchone()["id"]
    assert suivre(client, bon)["derniere_etape"]["libelle"] == libelle


def test_suivi_avance_avec_le_dossier(client):
    confirmer(client)
    avant = suivre(client)
    assert avant["derniere_etape"]["libelle"] == "Demande de devis transmise"
    assert avant["devis"] == "Demande transmise au service devis"
    client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Loïc Riviere"})
    apres = suivre(client)
    assert (apres["responsable"], apres["devis"]) == ("Loïc Riviere", "Demande suivie par Loïc Riviere")
    assert apres["maj"] > avant["maj"]


def test_ni_facture_ni_envoi_promis_quand_rien_n_est_a_regler(client):
    ligne = {"auteur": "Comptabilité", "champ": "prix_unitaire", "valeur": 0, "raison": "geste commercial"}
    for numero in [x["id"] for x in client.get(f"/api/dossiers/{BON}/facture").json()["lignes"]]:
        client.post(f"/api/dossiers/{BON}/facture/corriger", json=ligne | {"ligne_id": numero})
    assert "facture" not in suivre(client)["prochaine_etape"].lower()
    client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Comptabilité"})
    suivi = suivre(client)
    assert (suivi["etat"], suivi["prochaine_etape"]) == ("Intervention vérifiée, rien à régler", None)
    assert suivi["derniere_etape"]["libelle"] == "Intervention vérifiée"


def test_aucun_envoi_promis(client):
    confirmer(client)
    client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Comptabilité"})
    assert "envoy" not in suivre(client)["prochaine_etape"]


def test_piece_a_commander_annoncee(client):
    confirmer(client, "Compresseur COMP-KAL-100 HS, pas en stock, à commander. Une heure sur place.")
    assert "pièce" in suivre(client)["prochaine_etape"]


@pytest.mark.parametrize("jeton", ["LY25-0646", "LY25-0646-", "LY25-0646-" + "0" * 32, "é-" + "0" * 32, "x"])
def test_jeton_faux(client, jeton):
    reponse = client.get(f"/api/suivi/{jeton}")
    assert (reponse.status_code, reponse.json()["detail"]) == (404, "Lien de suivi inconnu")


def test_jeton_d_un_autre_dossier_refuse(client):
    jeton = lien(client)["adresse"].removeprefix("/suivi/")
    assert client.get("/api/suivi/" + jeton.replace("LY25-0646", "LY26-0646")).status_code == 404


def test_secret_change_les_liens_et_la_valeur_de_demonstration_est_signalee(client, monkeypatch):
    monkeypatch.delenv("RELAIS_SECRET", raising=False)
    demonstration = lien(client)
    assert demonstration["secret_de_demonstration"] is True
    assert client.get("/api/sante").json()["suivi"] == "secret de démonstration"
    monkeypatch.setenv("RELAIS_SECRET", "autre secret")
    assert lien(client)["adresse"] != demonstration["adresse"]
    assert lien(client)["secret_de_demonstration"] is False
    assert client.get("/api" + demonstration["adresse"]).status_code == 404
    assert client.get("/api/sante").json()["suivi"] == "secret configuré"


def test_dossier_inconnu(client):
    assert client.post("/api/dossiers/INCONNU/suivi/lien").status_code == 404


def test_lecture_seule(client):
    avant = client.get(f"/api/dossiers/{BON}").json()
    suivre(client)
    assert client.get(f"/api/dossiers/{BON}").json() == avant
