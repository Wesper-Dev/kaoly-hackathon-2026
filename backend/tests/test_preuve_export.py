"""Export comptable : tous les bons du mois, relisibles un par un, et les mêmes totaux que la page de preuve."""

import csv
import io
from codecs import BOM_UTF8
from collections import Counter

import pytest
from relais.export_preuve import exporter_mois, neutraliser
from relais.modele import ouvrir
from relais.preuve import rejouer_mois

MARQUE = BOM_UTF8.decode()


def nombre(texte):
    return float(texte.replace(",", "."))


@pytest.fixture(scope="module")
def conn():
    conn = ouvrir()
    yield conn
    conn.close()


@pytest.fixture(scope="module")
def preuve(conn):
    return rejouer_mois(conn, "lyon", "2026-04")


@pytest.fixture(scope="module")
def lignes(conn):
    contenu = exporter_mois(conn, "lyon", "2026-04")
    assert contenu.startswith(MARQUE)
    return list(csv.DictReader(io.StringIO(contenu.removeprefix(MARQUE), newline=""), delimiter=";"))


def somme_des_ecarts(lignes, verdict):
    return sum(nombre(ligne["Écart HT"]) for ligne in lignes if ligne["Verdict"] == verdict)


def test_tous_les_bons_du_mois_y_sont_une_fois(lignes, preuve):
    assert len(lignes) == len({ligne["Bon"] for ligne in lignes}) == preuve["total"] == 518


def test_les_verdicts_sont_ceux_de_la_page(lignes, preuve):
    assert Counter(ligne["Verdict"] for ligne in lignes) == {
        "juste": preuve["juste"], "écart potentiel": preuve["oublie"], "facturé à tort": preuve["a_tort"],
        "à revoir": preuve["a_revoir"], "hors calcul": sum(preuve["exclus"].values())}


def test_la_somme_des_ecarts_redonne_les_montants_de_la_page(lignes, preuve):
    assert somme_des_ecarts(lignes, "écart potentiel") == pytest.approx(preuve["euros"]["oublie"])
    assert somme_des_ecarts(lignes, "facturé à tort") == pytest.approx(-preuve["euros"]["a_tort"])


def test_un_bon_juste_n_a_pas_d_ecart(lignes):
    assert all(abs(nombre(ligne["Écart HT"])) <= 1 for ligne in lignes if ligne["Verdict"] == "juste")


def test_les_quantites_supposees_sont_signalees(lignes, preuve):
    supposes = [ligne for ligne in lignes
                if ligne["Verdict"] == "écart potentiel" and ligne["Quantité supposée"] == "oui"]
    assert len(supposes) == preuve["oublie_quantite_supposee"]
    assert sum(nombre(ligne["Dont quantité supposée HT"]) for ligne in supposes) == pytest.approx(
        preuve["euros"]["oublie_quantite_supposee"])


def test_les_controles_sont_signales_hors_du_contrat(lignes, preuve):
    hors_contrat = [ligne for ligne in lignes if ligne["Au périmètre du contrat"] == "non"]
    assert {ligne["Type"] for ligne in hors_contrat} == {"controle etancheite"}
    ecarts = [ligne for ligne in hors_contrat if ligne["Verdict"] == "écart potentiel"]
    assert {ligne["Bon"] for ligne in ecarts} == {"LY26-1351", "LY26-1584"}
    assert sum(nombre(ligne["Écart HT"]) for ligne in ecarts) == preuve["hors_contrat"]["montant"]


def test_un_bon_sans_facture_laisse_le_montant_emis_vide(lignes):
    sans_facture = [ligne for ligne in lignes if not ligne["Facture"]]
    assert sans_facture and all(ligne["Montant émis HT"] == "" for ligne in sans_facture)
    assert all(ligne["Écart HT"] == ligne["Montant calculé HT"] for ligne in sans_facture)


def test_chaque_bon_a_un_motif_lisible(lignes):
    assert all(" " in ligne["Motif"] and "_" not in ligne["Motif"] for ligne in lignes)


def test_un_mois_sans_bon_garde_son_entete(conn):
    assert len(exporter_mois(conn, "lyon", "2030-01").splitlines()) == 1


@pytest.mark.parametrize("texte, attendu", [("=1+1", "'=1+1"), ("- RAS", "'- RAS"), ("Pompe changée", "Pompe changée")])
def test_un_texte_n_est_jamais_lu_comme_une_formule(texte, attendu):
    assert neutraliser(texte) == attendu
