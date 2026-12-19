"""Règles pures : grille tarifaire et conditions de contrat, sans base."""

from dataclasses import replace
from datetime import date

import pytest
from relais.passage import ContratApplicable, Passage, PiecePosee, Tarif
from relais.regles.contrat import est_en_vigueur
from relais.regles.facture import appliquer_corrections, etablir_facture
from relais.regles.registre import REGLES
from relais.regles.tarif import heures_facturees

TARIFS = {
    "deplacement": Tarif(69.0, "grille, ligne 7"),
    "main_oeuvre": Tarif(86.0, "grille, ligne 8"),
    "controle_etancheite": Tarif(135.0, "grille, ligne 9"),
}
PIECE = PiecePosee("VEVAP-FRI-100", "Ventilateur", 1, 299.12, "catalogue, ligne 49")


SOURCE_PIECE = f"{REGLES['PIECE_CATALOGUE'][1]} ; {PIECE.source}"


def contrat(formule, **couvre):
    inclus = {"deplacement": True, "main_oeuvre": False, "pieces": False, "controle": True} | couvre
    return ContratApplicable("CT-1", formule, date(2024, 1, 1), None, "contrats, ligne 2", "machine",
                             inclus, "conditions, ligne 12")


ESSENTIEL = contrat("Essentiel")
CONFORT = contrat("Confort", main_oeuvre=True)
PREMIUM = contrat("Premium", main_oeuvre=True, pieces=True)


def passage(**champs):
    base = Passage("B1", "lyon", "depannage", "terminee", date(2026, 4, 2), 58, None, TARIFS, (PIECE,))
    return replace(base, **champs)


def codes(facture):
    return [ligne["regle"]["code"] for ligne in facture["lignes"]]


@pytest.mark.parametrize("minutes, heures", [(1, 1), (60, 1), (61, 1.5), (90, 1.5), (91, 2), (155, 3)])
def test_demi_heure_entamee_une_heure_minimum(minutes, heures):
    assert heures_facturees(minutes) == heures


@pytest.mark.parametrize("type_, contrat_, total", [
    ("depannage", None, 69 + 86 + 299.12),
    ("depannage", ESSENTIEL, 86 + 299.12),
    ("depannage", CONFORT, 299.12),
    ("depannage", PREMIUM, 0),
    ("revisite", None, 86 + 299.12),
    ("revisite", ESSENTIEL, 299.12),
    ("revisite", PREMIUM, 0),
    ("controle_etancheite", None, 135),
    ("controle_etancheite", ESSENTIEL, 0),
    ("visite_devis", None, 0),
])
def test_montant_selon_type_et_formule(type_, contrat_, total):
    assert etablir_facture(passage(type=type_, contrat=contrat_))["total_ht"] == pytest.approx(total)


def test_client_absent():
    absent = passage(statut="client_absent", pieces=())
    assert etablir_facture(absent)["total_ht"] == 69
    assert etablir_facture(replace(absent, contrat=ESSENTIEL))["total_ht"] == 0


def test_contrat_echu_ne_couvre_plus():
    echu = replace(PREMIUM, fin=date(2026, 4, 1))
    assert est_en_vigueur(echu, date(2026, 4, 1))
    assert not est_en_vigueur(echu, date(2026, 4, 2))
    assert etablir_facture(passage(contrat=echu))["total_ht"] == pytest.approx(454.12)


def test_chaque_ligne_porte_sa_regle_et_sa_source():
    for contrat_ in (None, ESSENTIEL, CONFORT, PREMIUM):
        for ligne in etablir_facture(passage(contrat=contrat_))["lignes"]:
            assert ligne["regle"]["code"] and ligne["regle"]["texte"] and ligne["regle"]["source"]
            assert ligne["montant"] == pytest.approx(ligne["quantite"] * ligne["prix_unitaire"], abs=0.005)


def test_la_ligne_couverte_cite_le_contrat_date():
    ligne = etablir_facture(passage(contrat=ESSENTIEL))["lignes"][0]
    assert ligne["montant"] == 0
    assert "CT-1" in ligne["regle"]["texte"] and "01/01/2024" in ligne["regle"]["texte"]


def test_rien_a_facturer_bloque_la_facture():
    facture = etablir_facture(passage(contrat=PREMIUM))
    assert facture["bloquee"] and "Premium" in facture["motif"]


def test_duree_impossible_bloque_sauf_si_main_oeuvre_incluse():
    assert etablir_facture(passage(duree_min=-78))["bloquee"]
    assert etablir_facture(passage(duree_min=None))["bloquee"]
    assert not etablir_facture(passage(duree_min=-78, contrat=CONFORT))["bloquee"]


def test_intervention_a_venir_sans_facture():
    facture = etablir_facture(passage(statut="planifiee"))
    assert facture["bloquee"] and facture["lignes"] == []


def test_machine_non_identifiee_sous_contrat_est_a_verifier():
    facture = etablir_facture(passage(contrat=replace(ESSENTIEL, via="client")))
    assert [doute["code"] for doute in facture["a_verifier"]] == ["MACHINE_NON_IDENTIFIEE"]


def test_correction_signee_recalcule_les_totaux():
    correction = {"regle_code": "PIECE_CATALOGUE", "regle_source": SOURCE_PIECE, "champ": "quantite",
                  "valeur": 2, "raison": "deux posés", "auteur": "E152", "date": "2026-12-19"}
    facture = appliquer_corrections(etablir_facture(passage()), [correction])
    assert facture["total_ht"] == pytest.approx(69 + 86 + 2 * 299.12)
    assert facture["total_ttc"] == pytest.approx(facture["total_ht"] + facture["tva"])
    assert facture["lignes"][-1]["correction"]["auteur"] == "E152"


def test_correction_de_duree_debloque():
    facture = etablir_facture(passage(duree_min=0))
    correction = {"regle_code": "MO_HORS_CONTRAT", "regle_source": facture["lignes"][1]["regle"]["source"],
                  "champ": "quantite", "valeur": 1.5}
    assert not appliquer_corrections(facture, [correction])["bloquee"]


@pytest.mark.parametrize("champ, valeur", [("montant", 3), ("quantite", -1), ("quantite", "deux")])
def test_correction_invalide_refusee(champ, valeur):
    correction = {"regle_code": "PIECE_CATALOGUE", "regle_source": SOURCE_PIECE, "champ": champ, "valeur": valeur}
    with pytest.raises(ValueError):
        appliquer_corrections(etablir_facture(passage()), [correction])
