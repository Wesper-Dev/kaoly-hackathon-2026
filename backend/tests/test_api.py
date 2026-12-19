"""Contrat des routes du § 6, sur une copie temporaire de la vraie base de départ."""

import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from relais import a_facturer, api, memoire, preuve
from relais.export_preuve import exporter_mois
from relais.indicateurs import mesurer_historique
from relais.memoire import ROLES
from relais.modele import ouvrir

DEPART = Path(__file__).parents[2] / "db" / "relais.sqlite"
BON = "LY25-0646"
DICTEE = "J'ai remplacé le compresseur COMP-KAL-100, une heure, ça marche. Le client veut un devis pour une vitrine neuve."


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAIS_DB", str(tmp_path / "travail.sqlite"))
    monkeypatch.setenv("RELAIS_DEMO", "1")
    monkeypatch.delenv("RELAIS_RESET_JETON", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with TestClient(api.app) as client:
        yield client


def dicter(client, texte=DICTEE, bon=BON):
    reponse = client.post("/api/dictee", json={"texte": texte, "intervention_id": bon})
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


def confirmer(client, texte=DICTEE, bon=BON):
    """Le technicien a réglé tous les points à confirmer."""
    ticket = dicter(client, texte, bon) | {"a_confirmer": []}
    reponse = client.post(f"/api/dossiers/{bon}/ticket", json={"ticket": ticket, "auteur": "Technicien"})
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


def valider(client, bon=BON, auteur="Comptabilité"):
    """La comptabilité a réglé tous les points à vérifier."""
    points = [doute["code"] for doute in client.get(f"/api/dossiers/{bon}/facture").json()["a_verifier"]]
    return signer(client, bon, auteur=auteur, points_regles=points)


def signer(client, bon=BON, **corps):
    """Signe la facture telle qu'elle vient d'être lue."""
    empreinte = client.get(f"/api/dossiers/{bon}/facture").json()["empreinte"]
    return client.post(f"/api/dossiers/{bon}/facture/valider", json={"auteur": "Comptabilité", "empreinte": empreinte} | corps)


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
        ("GET", "", None), ("GET", "/facture", None), ("POST", "/facture/valider", {"auteur": "Comptabilité", "empreinte": "x"}),
        ("POST", "/devis/prendre", {"auteur": "Technicien"}), ("POST", "/ticket", {"auteur": "Technicien", "ticket": {"mode": "ia"}}),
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
    assert "Technicien" in [e["auteur"] for e in dossier["evenements"]]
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
        reponse = client.post(f"/api/dossiers/{BON}/ticket", json={"ticket": ticket, "auteur": "Technicien"})
        assert reponse.status_code == 422
        assert "catalogue" in reponse.json()["detail"]


def test_ticket_refuse_un_montant(client):
    ticket = {**dicter(client), "total_ht": 12}
    assert client.post(f"/api/dossiers/{BON}/ticket", json={"ticket": ticket, "auteur": "Technicien"}).status_code == 422


def test_signature_obligatoire(client):
    confirmer(client)
    for route in ("facture/valider", "devis/prendre"):
        assert client.post(f"/api/dossiers/{BON}/{route}", json={"auteur": " "}).status_code == 422


def test_signature_connue(client):
    def prendre(auteur):
        return client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": auteur})

    refus = prendre("Un inconnu")
    assert refus.status_code == 422
    assert "salarié" in refus.json()["detail"]
    assert prendre("x" * 81).status_code == 422
    confirmer(client)
    assert prendre("Loïc Riviere").json()["demande_devis"]["pris_par"] == "Loïc Riviere"


@pytest.mark.parametrize("quantite", ["0", "-1", "1001", "NaN", "Infinity", "1e400"])
def test_quantite_hors_bornes_refusee(client, quantite):
    corps = json.dumps({"ticket": dicter(client), "auteur": "Technicien"}).replace('"quantite": 1', f'"quantite": {quantite}')
    reponse = client.post(f"/api/dossiers/{BON}/ticket", content=corps, headers={"content-type": "application/json"})
    assert reponse.status_code == 422
    assert client.get(f"/api/dossiers/{BON}").json()["ticket"] is None


def test_total_non_fini_rien_n_est_enregistre(client, monkeypatch):
    avant = client.get(f"/api/dossiers/{BON}").json()
    ticket, vrai_calcul = dicter(client), memoire.calculer_facture
    with monkeypatch.context() as patch:
        patch.setattr(memoire, "calculer_facture", lambda *a: vrai_calcul(*a) | {"total_ttc": float("inf")})
        reponse = client.post(f"/api/dossiers/{BON}/ticket", json={"ticket": ticket, "auteur": "Technicien"})
    assert reponse.status_code == 422
    assert client.get(f"/api/dossiers/{BON}").json() == avant


def test_limite_d_ecritures_par_adresse(client, monkeypatch):
    monkeypatch.setattr(api, "ECRITURES_PAR_MINUTE", 3)

    def ecrire(adresse):
        return client.post("/api/demo/reset", headers={"x-forwarded-for": adresse}).status_code

    assert [ecrire("1.1.1.1") for _ in range(4)] == [200, 200, 200, 429]
    assert ecrire("2.2.2.2") == 200
    assert client.get("/api/sante", headers={"x-forwarded-for": "1.1.1.1"}).status_code == 200


def test_limite_insensible_a_une_adresse_falsifiee(client, monkeypatch):
    """Le proxy ajoute la vraie adresse à la fin ; tout ce qui précède vient du client."""
    monkeypatch.setattr(api, "ECRITURES_PAR_MINUTE", 2)
    codes = [client.post("/api/demo/reset", headers=[("x-forwarded-for", f"9.9.9.{n}"), ("x-forwarded-for", f"8.8.8.{n}, 1.1.1.1")])
             .status_code for n in range(3)]
    assert codes == [200, 200, 429]


def test_point_a_confirmer_non_regle_bloque_la_confirmation_et_la_validation(client):
    ticket = dicter(client, "COMP-KAL-100 remplacé 0 JOINT-UNI-100")
    assert ticket["a_confirmer"]
    refus = client.post(f"/api/dossiers/{BON}/ticket", json={"ticket": ticket, "auteur": "Technicien"})
    assert refus.status_code == 409
    assert ticket["a_confirmer"][0] in refus.json()["detail"]
    assert client.get(f"/api/dossiers/{BON}").json()["ticket"] is None
    with memoire.ecriture() as conn:
        conn.execute("INSERT INTO ticket (dossier_id, contenu, auteur, date) VALUES (?, ?, 'Technicien', '2026-12-19')",
                     (BON, json.dumps(ticket)))
    assert signer(client).status_code == 409


def test_point_a_verifier_non_regle_bloque_la_validation(client):
    doutes = client.get(f"/api/dossiers/{BON}/facture").json()["a_verifier"]
    assert [d["code"] for d in doutes] == ["QUANTITE_SUPPOSEE"]
    for corps in ({}, {"points_regles": []}, {"points_regles": ["AUTRE"]}):
        refus = signer(client, **corps)
        assert refus.status_code == 409
        assert doutes[0]["texte"] in refus.json()["detail"]
    assert client.get(f"/api/dossiers/{BON}").json()["etat"] == "facture_a_valider"
    dossier = signer(client, points_regles=["QUANTITE_SUPPOSEE"]).json()
    assert dossier["etat"] == "facture_validee"
    assert f"Vérifié : {doutes[0]['texte']}" in dossier["evenements"][-1]["texte"]


def bon_au_statut(condition):
    with memoire.lecture() as conn:
        return conn.execute(f"SELECT i.id FROM intervention i WHERE {condition} ORDER BY i.id LIMIT 1").fetchone()["id"]


def test_ticket_sur_bon_annule_reste_sans_facture(client):
    bon = bon_au_statut("i.statut = 'annulee'")
    dossier = confirmer(client, bon=bon)
    assert dossier["etat"] == "clos"
    assert dossier["facture_preparee"]["total_ht"] == 0
    assert "Intervention annulée. Aucune facture à préparer." in dossier["evenements"][-2]["texte"]
    refus = signer(client, bon)
    assert (refus.status_code, refus.json()["detail"]) == (409, "Aucune facture à valider : Intervention annulée.")


def test_ticket_sur_visite_preventive_planifiee_clot_le_dossier(client):
    bon = bon_au_statut("i.etat = 'planifie' AND i.type = 'preventive'")
    assert confirmer(client, "Visite préventive faite, une heure, RAS", bon)["etat"] == "clos"


def test_client_absent_deja_facture_jamais_refacture(client):
    with memoire.lecture() as conn:
        absents = [x["id"] for x in conn.execute("SELECT id FROM intervention WHERE statut = 'client_absent' ORDER BY id")]
        historiques = {bon: memoire.charger_dossier(conn, bon)["facture_historique"] for bon in absents}
    factures = [bon for bon, facture in historiques.items() if facture]
    bon = factures[0]
    etat = client.get(f"/api/dossiers/{bon}").json()["etat"]
    assert confirmer(client, "Client absent, quinze minutes sur place", bon)["etat"] == etat
    with memoire.ecriture() as conn:
        memoire.changer_etat(conn, bon, "facture_a_valider")
    refus = signer(client, bon)
    assert refus.status_code == 409
    assert historiques[bon]["numero"] in refus.json()["detail"]
    lignes = client.get(f"/api/dossiers/{bon}/facture").json()["lignes"]
    assert client.post(f"/api/dossiers/{bon}/facture/corriger", json={
        "ligne_id": lignes[0]["id"], "champ": "prix_unitaire", "valeur": 1, "raison": "essai", "auteur": "Comptabilité",
    }).status_code == 409


def test_corriger_un_joint_ne_touche_pas_l_autre_joint(client):
    confirmer(client, "Posé un JOINT-UNI-100 et deux JOINT-UNI-107, une heure, ça marche")
    avant = client.get(f"/api/dossiers/{BON}/facture").json()["lignes"]
    premier, second = avant[-2:]
    assert premier["libelle"] == second["libelle"]
    for champ, valeur in (("prix_unitaire", 10), ("quantite", 4)):
        client.post(f"/api/dossiers/{BON}/facture/corriger", json={
            "ligne_id": premier["id"], "champ": champ, "valeur": valeur, "raison": "essai", "auteur": "Comptabilité"})
    apres = client.get(f"/api/dossiers/{BON}/facture").json()["lignes"]
    assert (apres[-2]["montant"], apres[-1]) == (40, second)


@pytest.mark.parametrize("valeur", [None, "", "0", "oui"])
def test_reset_reserve_a_la_demonstration(client, monkeypatch, valeur):
    monkeypatch.delenv("RELAIS_DEMO")
    if valeur is not None:
        monkeypatch.setenv("RELAIS_DEMO", valeur)
    confirmer(client)
    assert client.post("/api/demo/reset").status_code == 403
    assert client.get(f"/api/dossiers/{BON}").json()["ticket"]


def test_remises_a_zero_simultanees(client, tmp_path):
    confirmer(client)
    with ThreadPoolExecutor(8) as ensemble:
        codes = list(ensemble.map(lambda _: client.post("/api/demo/reset").status_code, range(16)))
    assert codes == [200] * 16
    assert client.get(f"/api/dossiers/{BON}").json()["ticket"] is None
    assert [f.name for f in tmp_path.iterdir()] == ["travail.sqlite"]


def test_remise_a_zero_pendant_des_lectures_et_des_ecritures(client):
    """La base n'est pas échangée sous une connexion ouverte : ni erreur, ni base abîmée."""
    def agir(numero):
        if numero % 20 == 0:
            return client.post("/api/demo/reset").status_code
        if numero % 20 == 1:
            with memoire.ecriture() as conn:
                memoire.noter(conn, BON, "correction", "Technicien", "essai")
            return 200
        return client.get(f"/api/dossiers/{BON}").status_code

    with ThreadPoolExecutor(8) as ensemble:
        assert set(ensemble.map(agir, range(160))) == {200}
    with memoire.lecture() as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_remise_a_zero_attend_la_fin_d_une_lecture(client):
    confirmer(client)
    with memoire.lecture() as conn, ThreadPoolExecutor(1) as ensemble:
        lecture = conn.execute("SELECT id FROM intervention")
        lecture.fetchone()
        remise = ensemble.submit(client.post, "/api/demo/reset")
        time.sleep(0.3)
        assert not remise.done()
        lecture.fetchall()
        assert remise.result(timeout=10).status_code == 200
        assert conn.execute("SELECT count(*) FROM ticket").fetchone()[0] == 0


@pytest.mark.parametrize("valeur, limite", [(None, 60), ("600", 600)])
def test_limite_d_ecritures_reglable_au_lancement(valeur, limite):
    reglage = {"RELAIS_ECRITURES_PAR_MINUTE": valeur} if valeur else {}
    environnement = {cle: v for cle, v in os.environ.items() if cle != "RELAIS_ECRITURES_PAR_MINUTE"} | reglage
    lu = subprocess.run([sys.executable, "-c", "from relais import api; print(api.ECRITURES_PAR_MINUTE)"],
                        cwd=Path(api.__file__).parents[1], env=environnement, capture_output=True, text=True, check=True)
    assert int(lu.stdout) == limite


@pytest.mark.parametrize("demo, entetes, code", [
    ("1", {}, 403), ("1", {"X-Relais-Reset": ""}, 403), ("1", {"X-Relais-Reset": "jeton-fau"}, 403), ("1", {"X-Relais-Reset": "é".encode()}, 403),
    ("1", {"X-Relais-Reset": "jeton-secret"}, 200), ("0", {"X-Relais-Reset": "jeton-secret"}, 403),
])
def test_reset_protege_par_un_jeton(client, monkeypatch, demo, entetes, code):
    monkeypatch.setenv("RELAIS_DEMO", demo)
    monkeypatch.setenv("RELAIS_RESET_JETON", "jeton-secret")
    confirmer(client)
    reponse = client.post("/api/demo/reset", headers=entetes)
    assert reponse.status_code == code
    assert "jeton-secret" not in reponse.text
    assert bool(client.get(f"/api/dossiers/{BON}").json()["ticket"]) == (code == 403)


@pytest.mark.parametrize("demo, gardee", [("0", True), ("1", False)])
def test_base_de_depart_plus_recente_n_efface_les_saisies_qu_en_demonstration(client, monkeypatch, tmp_path, demo, gardee):
    confirmer(client)
    monkeypatch.setenv("RELAIS_DEMO", demo)
    os.utime(tmp_path / "travail.sqlite", (0, 0))
    memoire.preparer_travail()
    assert bool(client.get(f"/api/dossiers/{BON}").json()["ticket"]) == gardee


def agir_sur_la_facture(client, auteur):
    ligne = client.get(f"/api/dossiers/{BON}/facture").json()["lignes"][0]
    correction = {"ligne_id": ligne["id"], "champ": "prix_unitaire", "valeur": 12, "raison": "essai", "auteur": auteur}
    return [client.post(f"/api/dossiers/{BON}/facture/corriger", json=correction), valider(client, auteur=auteur)]


@pytest.mark.parametrize("auteur", ["Technicien", "Service devis", "Service client", "Romain Maillard", "Hélène Mercier", "Lucas Vidal"])
def test_facture_fermee_aux_autres_metiers(client, auteur):
    confirmer(client)
    avant = client.get(f"/api/dossiers/{BON}").json()
    for refus in agir_sur_la_facture(client, auteur):
        assert refus.status_code == 403
        assert "comptabilité" in refus.json()["detail"]
    assert client.get(f"/api/dossiers/{BON}").json() == avant


@pytest.mark.parametrize("auteur", ["Comptabilité", "Maxime Rodriguez", "Laura Lefebvre", "Julien Nguyen", "Laurent Olivier"])
def test_facture_ouverte_a_la_comptabilite_et_a_ses_responsables(client, auteur):
    confirmer(client)
    assert [reponse.status_code for reponse in agir_sur_la_facture(client, auteur)] == [200, 200]


def test_signature_inconnue_reste_une_saisie_refusee(client):
    confirmer(client)
    assert valider(client, auteur="Personne Inconnue").status_code == 422


def test_base_occupee_repond_503(client, monkeypatch, tmp_path):
    def ouvrir_presse(chemin):
        conn = ouvrir(chemin)
        conn.execute("PRAGMA busy_timeout = 20")
        return conn

    ticket = dicter(client) | {"a_confirmer": []}
    monkeypatch.setattr(memoire, "ouvrir", ouvrir_presse)
    verrou = sqlite3.connect(tmp_path / "travail.sqlite")
    verrou.execute("BEGIN EXCLUSIVE")
    for reponse in (client.post(f"/api/dossiers/{BON}/ticket", json={"ticket": ticket, "auteur": "Technicien"}),
                    client.get(f"/api/dossiers/{BON}")):
        assert (reponse.status_code, reponse.json()["detail"]) == (503, "Réessayez dans un instant")
    verrou.rollback()
    verrou.close()
    assert client.post(f"/api/dossiers/{BON}/ticket", json={"ticket": ticket, "auteur": "Technicien"}).status_code == 200


def test_autre_erreur_de_base_n_est_pas_un_503(client, monkeypatch):
    def echouer(*_):
        raise sqlite3.OperationalError("no such table")

    monkeypatch.setattr(memoire, "chercher_pieces", echouer)
    with pytest.raises(sqlite3.OperationalError):
        client.get("/api/catalogue")


@pytest.mark.parametrize("table", ["ticket", "evenement"])
def test_lecture_d_un_dossier_par_index(client, table):
    with memoire.lecture() as conn:
        plan = conn.execute(f"EXPLAIN QUERY PLAN SELECT * FROM {table} WHERE dossier_id = ? ORDER BY id DESC", (BON,)).fetchall()
    assert [ligne["detail"] for ligne in plan] == [f"SEARCH {table} USING INDEX {table}_dossier (dossier_id=?)"]


def test_validation_fige_la_facture(client):
    attendue = confirmer(client)["facture_preparee"]
    dossier = signer(client).json()
    facture = dossier["facture_preparee"]
    assert dossier["etat"] == "facture_validee"
    assert (facture["etat"], facture["validee_par"]) == ("validee", "Comptabilité")
    assert facture["validee_le"]
    assert (facture["total_ht"], facture["lignes"]) == (attendue["total_ht"], attendue["lignes"])
    assert signer(client).status_code == 409
    correction = {"ligne_id": facture["lignes"][0]["id"], "champ": "quantite", "valeur": 2, "raison": "x", "auteur": "Comptabilité"}
    assert client.post(f"/api/dossiers/{BON}/facture/corriger", json=correction).status_code == 409
    nouveau = {"ticket": {"mode": "secours"}, "auteur": "Technicien"}
    assert client.post(f"/api/dossiers/{BON}/ticket", json=nouveau).status_code == 409


def test_je_prends(client):
    confirmer(client)
    dossier = client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Service devis"}).json()
    assert (dossier["demande_devis"]["etat"], dossier["demande_devis"]["pris_par"]) == ("prise", "Service devis")
    assert dossier["demande_devis"]["pris_le"]
    assert dossier["evenements"][-1]["auteur"] == "Service devis"
    deuxieme = client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Service client"})
    assert deuxieme.status_code == 409
    assert "Service devis" in deuxieme.json()["detail"]


def test_un_seul_preneur_quand_deux_cliquent_ensemble(client):
    confirmer(client)
    with ThreadPoolExecutor(4) as ensemble:
        codes = list(ensemble.map(
            lambda role: client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": role}).status_code, ROLES))
    assert sorted(codes) == [200, 409, 409, 409]


def test_prendre_le_devis_laisse_le_dossier_a_son_responsable(client):
    avant = confirmer(client)
    assert avant["responsable"]["nom"] == "Maxime Rodriguez"
    pris = client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Loïc Riviere"}).json()
    assert pris["responsable"] == avant["responsable"]
    assert pris["prochaine_action"] == avant["prochaine_action"]
    assert pris["demande_devis"]["pris_par"] == "Loïc Riviere"
    valide = valider(client).json()
    assert (valide["responsable"]["nom"], valide["demande_devis"]["pris_par"]) == ("Maxime Rodriguez", "Loïc Riviere")
    assert valide["prochaine_action"] == {"libelle": "Émettre la facture validée", "role": "comptabilite"}


def test_prendre_sans_demande_de_devis(client):
    avant = client.get(f"/api/dossiers/{BON}").json()
    refus = client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Service devis"})
    assert refus.status_code == 409
    assert "devis" in refus.json()["detail"]
    assert client.get(f"/api/dossiers/{BON}").json() == avant


def test_prendre_deux_fois_soi_meme_ne_change_rien(client):
    confirmer(client)
    premier, second = (client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Service devis"}) for _ in range(2))
    assert second.status_code == 200
    assert second.json() == premier.json()


def devis_en_attente(client):
    reponse = client.get("/api/devis/en-attente")
    assert reponse.status_code == 200, reponse.text
    return reponse.json()


def test_file_des_devis_sans_preneur(client):
    assert devis_en_attente(client) == []
    demande = confirmer(client)["demande_devis"]
    confirmer(client, "Contacteur CONTA-UNI-100 remplacé, ça marche. Le client veut un devis pour un four neuf.", "PLAN-2026-0010")
    premiere, seconde = devis_en_attente(client)
    assert premiere == {"dossier": BON, "agence": "lyon", "client": {"id": "411LY1880", "nom": "Grand Hôtel Ambre Nord 3", "ville": "Lyon 1er"},
                        "objet": "Une vitrine neuve", "transmise_le": demande["transmise_le"]}
    assert (seconde["dossier"], seconde["objet"]) == ("PLAN-2026-0010", "Un four neuf")
    assert premiere["transmise_le"] < seconde["transmise_le"]
    client.post(f"/api/dossiers/{BON}/devis/prendre", json={"auteur": "Service devis"})
    assert [d["dossier"] for d in devis_en_attente(client)] == ["PLAN-2026-0010"]


def test_demande_redite_garde_son_rang_dans_la_file(client):
    transmise_le = confirmer(client)["demande_devis"]["transmise_le"]
    confirmer(client, DICTEE.replace("une vitrine neuve", "deux vitrines neuves"))
    assert [(d["objet"], d["transmise_le"]) for d in devis_en_attente(client)] == [("Deux vitrines neuves", transmise_le)]
    confirmer(client, "J'ai remplacé le compresseur COMP-KAL-100, une heure, ça marche.")
    assert [(d["objet"], d["transmise_le"]) for d in devis_en_attente(client)] == [("Deux vitrines neuves", transmise_le)]


def test_recherche_suit_l_etat_du_dossier(client):
    confirmer(client)
    signer(client)
    assert [d["id"] for d in client.get("/api/dossiers", params={"etat": "facture_validee"}).json()] == [BON]


def test_facture_bloquee_non_validable(client):
    bon = client.get("/api/dossiers", params={"etat": "planifie"}).json()[0]["id"]
    refus = signer(client, bon)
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
    assert client.get("/api/preuve", params={"agence": "lyon", "mois": "2026-09"}).json() == preuve.json()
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
        confirmer(client)
    with TestClient(api.app) as client:
        assert client.get(f"/api/dossiers/{BON}").json()["ticket"]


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


@pytest.mark.parametrize("agence", ["lyon", "idf"])
def test_export_de_la_preuve_en_csv(client, agence):
    choix = {"agence": agence, "mois": "2026-04"}
    reponse = client.get("/api/preuve/export.csv", params=choix)
    assert reponse.status_code == 200
    assert reponse.headers["content-type"] == "text/csv; charset=utf-8"
    assert reponse.headers["content-disposition"] == f'attachment; filename="relais-{agence}-2026-04.csv"'
    assert reponse.content.startswith(b"\xef\xbb\xbf") and not reponse.content.startswith(b"\xef\xbb\xbf" * 2)
    with memoire.lecture() as conn:
        assert reponse.content.decode() == exporter_mois(conn, **choix)


@pytest.mark.parametrize("choix", [{}, {"agence": "lille", "mois": "2026-04"}, {"agence": "lyon", "mois": "2026-13"}])
def test_export_de_la_preuve_controle_sa_demande(client, choix):
    assert client.get("/api/preuve/export.csv", params=choix).status_code == 422


def test_facture_changee_depuis_sa_lecture_non_signee(client):
    lue = confirmer(client)["facture_preparee"]["empreinte"]
    confirmer(client, "J'ai remplacé le compresseur COMP-KAL-107, une heure, ça marche.")
    refus = signer(client, empreinte=lue)
    assert (refus.status_code, refus.json()["detail"]) == (409, "La facture a changé, relisez-la")
    assert signer(client).status_code == 200


def test_empreinte_obligatoire(client):
    confirmer(client)
    assert client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Comptabilité"}).status_code == 422


def test_portee_annoncee_avant_puis_avec_la_correction(client):
    piece = ligne_piece(confirmer(client)["facture_preparee"])
    corps = {"ligne_id": piece["id"], "champ": "prix_unitaire", "valeur": 1000, "raison": "essai", "auteur": "Comptabilité"}
    avant = client.get(f"/api/dossiers/{BON}").json()
    apercu = client.post(f"/api/dossiers/{BON}/facture/corriger/apercu", json=corps)
    assert apercu.status_code == 200
    assert apercu.json().keys() == {"portee"}
    assert apercu.json()["portee"].keys() == {"nombre", "total_avant", "total_apres", "ecart", "euros_en_jeu"}
    assert client.get(f"/api/dossiers/{BON}").json() == avant
    assert client.post(f"/api/dossiers/{BON}/facture/corriger", json=corps).json()["portee"] == apercu.json()["portee"]


def test_apercu_reserve_a_la_comptabilite(client):
    piece = ligne_piece(confirmer(client)["facture_preparee"])
    corps = {"ligne_id": piece["id"], "champ": "prix_unitaire", "valeur": 1000, "raison": "essai", "auteur": "Technicien"}
    assert client.post(f"/api/dossiers/{BON}/facture/corriger/apercu", json=corps).status_code == 403


CLES_INDICATEURS = ["capture", "justesse", "capture_pieces", "delai_facture", "delai_devis", "fuite"]


@pytest.mark.parametrize("choix", [{}, {"agence": ""}, {"agence": "lyon"}, {"agence": "idf", "periode": "2026-04"}])
def test_indicateurs(client, choix):
    reponse = client.get("/api/indicateurs", params=choix)
    assert reponse.status_code == 200
    recu = reponse.json()
    assert {"agence", "periode", "debut", "fin", "indicateurs"} <= recu.keys()
    assert recu["periode"] == choix.get("periode", "annee")
    assert [i["cle"] for i in recu["indicateurs"]] == CLES_INDICATEURS
    for indicateur in recu["indicateurs"]:
        assert indicateur["etat"] in ("mesuré", "non mesurable")
        assert (indicateur["valeur"] is None) == (indicateur["etat"] == "non mesurable")
        assert len(indicateur["serie"]) == 12


@pytest.mark.parametrize("choix", [
    {"agence": "lille"}, {"periode": "avril"}, {"periode": "2026-13"}, {"periode": "2024-01"}, {"periode": "annee2"}])
def test_indicateurs_controle_sa_demande(client, choix):
    assert client.get("/api/indicateurs", params=choix).status_code == 422





@pytest.mark.parametrize("route", ["indicateurs", "a-facturer", "a-facturer/trop-factures"])
def test_l_historique_n_est_jamais_recalcule_en_ligne(monkeypatch, request, route):
    """Sur un petit serveur, le rejeu de l'année dépasse trente secondes : il est fait à la construction de la base."""
    def interdire(*_):
        raise AssertionError("historique recalculé")

    a_facturer.mesurer_trop_factures.cache_clear()
    mesurer_historique.cache_clear()
    monkeypatch.setattr(preuve, "_rejouer_bon", interdire)
    assert request.getfixturevalue("client").get(f"/api/{route}").status_code == 200
