"""Photo d'un bon papier : fournisseur simulé, textes réels de la base."""

import base64
import json
import logging

import httpx
import pytest
from fastapi.testclient import TestClient

from relais import api, ia, photo

BON = "LY25-0646"
JPEG = photo.DEBUT_JPEG + b"image de test"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("RELAIS_DB", str(tmp_path / "travail.sqlite"))
    monkeypatch.setenv("RELAIS_DEMO", "1")
    for variable in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(variable, raising=False)
    with TestClient(api.app) as client:
        yield client


def brancher(monkeypatch, traiter, fournisseur="anthropic"):
    monkeypatch.setenv("LLM_PROVIDER", fournisseur)
    monkeypatch.setenv("LLM_API_KEY", "cle-de-test")
    monkeypatch.setenv("LLM_MODEL", "modele-de-test")
    vrai_client = httpx.Client
    monkeypatch.setattr(ia.httpx, "Client", lambda **k: vrai_client(transport=httpx.MockTransport(traiter), **k))


def repondre(texte):
    return lambda _: httpx.Response(200, json={"content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": texte}]})


def photographier(client, contenu=JPEG):
    return client.post("/api/photo", json={"image": base64.b64encode(contenu).decode()})


def lire_bon(client):
    dossier = client.get(f"/api/dossiers/{BON}").json()
    return dossier, next(e["texte"] for e in dossier["evenements"] if e["type"] == "intervention")


def test_texte_lu_puis_parcours_habituel(client, monkeypatch):
    avant, texte = lire_bon(client)
    brancher(monkeypatch, repondre(texte))
    reponse = photographier(client)
    assert (reponse.status_code, reponse.json()) == (200, {"texte": texte.strip()})
    assert client.get(f"/api/dossiers/{BON}").json() == avant
    monkeypatch.delenv("LLM_API_KEY")
    ticket = client.post("/api/dictee", json={"texte": reponse.json()["texte"], "intervention_id": BON})
    assert ticket.status_code == 200
    assert ticket.json()["pieces"]


def test_demande_envoyee_au_modele(client, monkeypatch):
    recues = []

    def traiter(requete):
        recues.append(requete)
        return repondre("sonde changée")(requete)

    brancher(monkeypatch, traiter)
    assert photographier(client).status_code == 200
    corps = json.loads(recues[0].content)
    image = corps["messages"][0]["content"][0]
    assert recues[0].url.host == "api.anthropic.com"
    assert corps["model"] == "modele-de-test"
    assert "[illisible]" in corps["system"]
    assert image["source"]["media_type"] == "image/jpeg"
    assert base64.b64decode(image["source"]["data"]) == JPEG


def test_sans_cle_503_clair(client):
    reponse = photographier(client)
    assert reponse.status_code == 503
    assert "non configurée" in reponse.json()["detail"]


def test_autre_fournisseur_503(client, monkeypatch):
    brancher(monkeypatch, repondre("jamais appelé"), "openrouter")
    assert photographier(client).status_code == 503


def en_panne(_):
    raise httpx.ReadTimeout("trop long")


@pytest.mark.parametrize("traiter", [lambda _: httpx.Response(500, text="panne"), lambda _: httpx.Response(200, json={}), en_panne])
def test_panne_du_fournisseur_503_sans_la_cle(client, monkeypatch, traiter):
    brancher(monkeypatch, traiter)
    reponse = photographier(client)
    assert reponse.status_code == 503
    assert "cle-de-test" not in reponse.text


@pytest.mark.parametrize("lu", ["", "[illisible]", "[illisible]\n[illisible]"])
def test_rien_de_lisible_est_dit(client, monkeypatch, lu):
    brancher(monkeypatch, repondre(lu))
    reponse = photographier(client)
    assert reponse.status_code == 422
    assert "Aucun texte lisible" in reponse.json()["detail"]


@pytest.mark.parametrize("corps, code", [
    ({"image": "pas du base64 !"}, 422),
    ({"image": base64.b64encode(b"\x89PNG").decode()}, 422),
    ({"image": base64.b64encode(photo.DEBUT_JPEG + bytes(photo.IMAGE_MAX_OCTETS)).decode()}, 413),
    ({}, 422),
])
def test_image_refusee_avant_tout_appel(client, monkeypatch, corps, code):
    brancher(monkeypatch, lambda _: pytest.fail("le modèle ne doit pas être appelé"))
    assert client.post("/api/photo", json=corps).status_code == code


def test_texte_borne_pour_la_dictee(client, monkeypatch):
    brancher(monkeypatch, repondre("a" * (ia.TEXTE_MAX + 1)))
    assert len(photographier(client).json()["texte"]) == ia.TEXTE_MAX


def test_meme_limite_de_debit_que_les_ecritures(client, monkeypatch):
    monkeypatch.setattr(api, "ECRITURES_PAR_MINUTE", 2)
    brancher(monkeypatch, repondre("sonde changée"))
    assert [photographier(client).status_code for _ in range(3)] == [200, 200, 429]


@pytest.mark.parametrize("code", [200, 500])
def test_ni_image_ni_texte_dans_le_journal(client, monkeypatch, caplog, code):
    caplog.set_level(logging.DEBUG)
    brancher(monkeypatch, lambda _: httpx.Response(code, json={"content": [{"type": "text", "text": "secret du bon"}]}))
    photographier(client)
    assert "secret du bon" not in caplog.text
    assert base64.b64encode(JPEG).decode() not in caplog.text
