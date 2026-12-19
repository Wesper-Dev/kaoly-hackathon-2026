"""Corrections signées : appliquées ici, resservies ailleurs, jamais propagées sans calcul."""

import pytest
from test_api import BON, client, confirmer, ligne_piece  # noqa: F401

from relais import ia, memoire


def corriger(client, bon, ligne, champ, valeur, raison="Accord commercial"):
    corps = {"ligne_id": ligne["id"], "champ": champ, "valeur": valeur, "raison": raison, "auteur": "Comptabilité"}
    return client.post(f"/api/dossiers/{bon}/facture/corriger", json=corps)


def test_marques_connues_de_la_dictee_sont_celles_du_catalogue(client):
    with memoire.lecture() as conn:
        catalogue = {ia.sans_accents(p["marque"]) for p in memoire.lire_catalogue(conn) if p["marque"]}
    assert catalogue == set(ia.MARQUES)


def test_correction_signee_datee_et_appliquee(client):
    facture = confirmer(client)["facture_preparee"]
    piece = ligne_piece(facture)
    reponse = corriger(client, BON, piece, "quantite", 2, "Deux compresseurs posés").json()
    correction, dossier = reponse["correction"], reponse["dossier"]
    assert (correction["auteur"], correction["valeur"], correction["ancienne_valeur"]) == ("Comptabilité", 2, piece["quantite"])
    assert correction["date"]
    corrigee = ligne_piece(dossier["facture_preparee"])
    assert corrigee["quantite"] == 2
    assert corrigee["montant"] == pytest.approx(2 * piece["prix_unitaire"])
    assert dossier["facture_preparee"]["total_ht"] == pytest.approx(facture["total_ht"] + piece["montant"])
    assert "Deux compresseurs posés" in dossier["evenements"][-1]["texte"]


def test_quantite_corrigee_reste_dans_son_dossier(client):
    piece = ligne_piece(confirmer(client)["facture_preparee"])
    correction = corriger(client, BON, piece, "quantite", 2).json()["correction"]
    autres = client.get(f"/api/corrections/{correction['id']}/qui-dautre").json()
    assert (autres["nombre"], autres["dossiers"], autres["euros_en_jeu"]) == (0, [], 0)


def test_prix_corrige_resservi_aux_autres_dossiers(client):
    piece = ligne_piece(confirmer(client)["facture_preparee"])
    correction = corriger(client, BON, piece, "prix_unitaire", 1000).json()["correction"]
    avant = client.get(f"/api/dossiers/{BON}").json()
    autres = client.get(f"/api/corrections/{correction['id']}/qui-dautre").json()
    assert autres["nombre"] == len(autres["dossiers"]) > 0
    assert BON not in [d["id"] for d in autres["dossiers"]]
    assert autres["euros_en_jeu"] == pytest.approx(sum(abs(d["ecart"]) for d in autres["dossiers"]))
    assert client.get(f"/api/dossiers/{BON}").json() == avant
    for autre in autres["dossiers"][:3]:
        facture = client.get(f"/api/dossiers/{autre['id']}/facture").json()
        assert facture["total_ht"] == pytest.approx(autre["total_corrige"])
        assert autre["ecart"] == pytest.approx(autre["total_corrige"] - autre["total_actuel"])
        assert ligne_piece(facture)["prix_unitaire"] == 1000


def test_correction_refusee(client):
    piece = ligne_piece(confirmer(client)["facture_preparee"])
    assert corriger(client, BON, {"id": 999}, "quantite", 2).status_code == 404
    assert corriger(client, BON, piece, "montant", 2).status_code == 422
    assert corriger(client, BON, piece, "quantite", -1).status_code == 422
    assert corriger(client, BON, piece, "prix_unitaire", 100_001).status_code == 422
    assert corriger(client, BON, piece, "quantite", 1001).status_code == 422
    assert corriger(client, BON, piece, "quantite", "Infinity").status_code == 422
    assert corriger(client, BON, piece, "quantite", "deux").status_code == 422
    assert corriger(client, BON, piece, "quantite", 2, raison=" ").status_code == 422
    assert client.get("/api/corrections/999/qui-dautre").status_code == 404
