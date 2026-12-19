"""Brouillon structuré : mêmes montants que la facture validée, XML bien formé, aucune prétention de conformité."""

from decimal import Decimal
from xml.etree import ElementTree

import pytest
from test_api import BON, client, confirmer  # noqa: F401

from relais.facture_electronique import ESPACES, MENTION


def exporter(client, bon=BON):
    return client.get(f"/api/dossiers/{bon}/facture/export.xml")


def valider(client):
    return client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Comptabilité"}).json()["facture_preparee"]


@pytest.fixture
def facture_et_xml(client):
    confirmer(client, "Compresseur COMP-KAL-100 remplacé et deux joints JOINT-UNI-100, une heure et demie, ça marche")
    facture = valider(client)
    reponse = exporter(client)
    assert reponse.status_code == 200, reponse.text
    return facture, reponse, ElementTree.fromstring(reponse.content)


def texte(racine, balise):
    return racine.find(f".//ram:{balise}", ESPACES).text


def test_totaux_egaux_a_ceux_de_la_facture(facture_et_xml):
    facture, _, racine = facture_et_xml
    totaux = racine.find(".//ram:SpecifiedTradeSettlementHeaderMonetarySummation", ESPACES)
    for balise, champ in [("LineTotalAmount", "total_ht"), ("TaxBasisTotalAmount", "total_ht"), ("TaxTotalAmount", "tva"),
                          ("GrandTotalAmount", "total_ttc"), ("DuePayableAmount", "total_ttc")]:
        assert Decimal(texte(totaux, balise)) == Decimal(str(facture[champ]))
    montants = [Decimal(m.text) for m in racine.findall(
        ".//ram:SpecifiedTradeSettlementLineMonetarySummation/ram:LineTotalAmount", ESPACES)]
    assert sum(montants) == Decimal(texte(totaux, "TaxBasisTotalAmount"))
    assert Decimal(texte(totaux, "TaxBasisTotalAmount")) + Decimal(texte(totaux, "TaxTotalAmount")) == Decimal(
        texte(totaux, "GrandTotalAmount"))


def test_lignes_de_la_facture(facture_et_xml):
    facture, _, racine = facture_et_xml
    lignes = racine.findall(".//ram:IncludedSupplyChainTradeLineItem", ESPACES)
    assert [texte(x, "Name") for x in lignes] == [x["libelle"].strip() for x in facture["lignes"]]
    assert [Decimal(texte(x, "BilledQuantity")) for x in lignes] == [Decimal(str(x["quantite"])) for x in facture["lignes"]]
    unites = {texte(x, "Name"): x.find(".//ram:BilledQuantity", ESPACES).get("unitCode") for x in lignes}
    assert (unites["Main-d'œuvre"], unites["Compresseur hermétique Kalda 100"]) == ("HUR", "C62")


def test_vendeur_acheteur_et_mention(facture_et_xml):
    _, reponse, racine = facture_et_xml
    assert texte(racine.find(".//ram:SellerTradeParty", ESPACES), "Name") == "Brévane Froid & Cuisine"
    acheteur = racine.find(".//ram:BuyerTradeParty", ESPACES)
    assert [texte(acheteur, b) for b in ("Name", "PostcodeCode", "LineOne", "CityName")] == [
        "Grand Hôtel Ambre Nord 3", "69001", "26 rue Lecourbe", "Lyon 1er"]
    assert MENTION == "brouillon de facture structurée, non transmis à une plateforme agréée"
    assert racine.find(".//ram:IncludedNote/ram:Content", ESPACES).text == MENTION
    assert reponse.headers["content-type"] == "application/xml"
    assert "brouillon" in reponse.headers["content-disposition"]


def test_refus_si_non_validee(client):
    confirmer(client)
    assert exporter(client).status_code == 409
    assert exporter(client, "INCONNU").status_code == 404
