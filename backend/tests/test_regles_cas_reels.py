"""Cas réels du § 14, relus dans les exports bruts puis recalculés depuis la base."""

import csv
from pathlib import Path

import pytest
from relais.modele import charger_dossier, ouvrir
from relais.regles import calculer_facture
from relais.regles.registre import REGLES

DATA = Path(__file__).parents[2] / "data"


@pytest.fixture(scope="module")
def conn():
    connexion = ouvrir()
    yield connexion
    connexion.close()


def emis_dans_l_export(bon):
    idf = bon.startswith("INT-IDF")
    fichier = "factures_idf_sage.csv" if idf else "factures_lyon_ebp.csv"
    cle, montant = ("intervention_id", "montant_ht") if idf else ("Réf. bon", "Total HT")
    with open(DATA / "finance" / fichier, encoding="utf-8-sig", newline="") as flux:
        for ligne in csv.DictReader(flux, delimiter="," if idf else ";"):
            if ligne[cle] == bon:
                return float("".join(ligne[montant].split()).replace(",", "."))
    raise LookupError(bon)


@pytest.mark.parametrize("bon, du, emis", [
    ("INT-IDF-2026-13872", 470.12, 470.12),
    ("LY26-0646", 626.12, 626.12),
    ("LY26-2004", 385.12, 385.12),
    ("LY26-1260", 471.12, 540.12),
    ("LY25-0646", 1244.52, 86.0),
])
def test_montant_du_et_montant_emis(conn, bon, du, emis):
    assert emis_dans_l_export(bon) == pytest.approx(emis, abs=0.005)
    assert calculer_facture(conn, bon)["total_ht"] == pytest.approx(du, abs=0.005)


def test_ly25_0646_ligne_par_ligne(conn):
    lignes = calculer_facture(conn, "LY25-0646")["lignes"]
    assert [(ligne["regle"]["code"], ligne["quantite"], ligne["prix_unitaire"], ligne["montant"]) for ligne in lignes] == [
        ("DEPLACEMENT_RETOUR", 1, 0, 0),
        ("MO_HORS_CONTRAT", 1, 86, 86),
        ("PIECE_CATALOGUE", 1, 1158.52, 1158.52),
    ]


def test_la_piece_oubliee_vient_du_compte_rendu(conn):
    lignes = calculer_facture(conn, "LY25-0646")["lignes"]
    piece = next(ligne for ligne in lignes if ligne["regle"]["code"] == "PIECE_CATALOGUE")
    assert piece["montant"] == 1158.52
    assert "COMP-KAL-100" in piece["extrait_dictee"]


def test_le_ticket_remplace_pieces_et_duree(conn):
    ticket = {"pieces": [{"reference": "VEVAP-FRI-100", "quantite": 2, "extrait": "deux ventilateurs"}],
              "pieces_a_commander": [{"reference": "COMP-KAL-100", "quantite": 1}], "duree_heures": 1.5}
    facture = calculer_facture(conn, "LY25-0646", ticket)
    assert facture["total_ht"] == pytest.approx(1.5 * 86 + 2 * 299.12)
    assert facture["lignes"][-1]["extrait_dictee"] == "deux ventilateurs"


TICKET_D_UN_PASSAGE_FAIT = {"pieces": [{"reference": "VEVAP-FRI-100", "quantite": 1}], "duree_heures": 1}


def test_un_ticket_ne_rouvre_pas_une_intervention_annulee(conn):
    facture = calculer_facture(conn, "LY24-0036", TICKET_D_UN_PASSAGE_FAIT)
    assert (facture["total_ht"], facture["lignes"], facture["bloquee"]) == (0, [], True)
    assert "annulée" in facture["motif"]


def test_un_ticket_sur_client_absent_ne_facture_que_le_deplacement(conn):
    facture = calculer_facture(conn, "LY24-0020", TICKET_D_UN_PASSAGE_FAIT)
    assert [ligne["regle"]["code"] for ligne in facture["lignes"]] == ["DEPLACEMENT_CLIENT_ABSENT"]
    assert facture["total_ht"] == 69
    assert "PIECE_SUR_ABSENCE" in [doute["code"] for doute in facture["a_verifier"]]


def test_un_ticket_termine_une_intervention_planifiee(conn):
    assert calculer_facture(conn, "PLAN-2026-0008")["lignes"] == []
    assert calculer_facture(conn, "PLAN-2026-0008", TICKET_D_UN_PASSAGE_FAIT)["lignes"]


DEUX_JOINTS = {"pieces": [{"reference": "JOINT-UNI-100", "quantite": 1}, {"reference": "JOINT-UNI-107", "quantite": 2}],
               "duree_heures": 1}


@pytest.mark.parametrize("champ, valeur", [("quantite", 4), ("prix_unitaire", 10)])
def test_une_correction_de_piece_incluse_ne_touche_que_sa_reference(conn, champ, valeur):
    avant = calculer_facture(conn, "INT-IDF-2025-18197", DEUX_JOINTS)
    joint, voisin = (ligne for ligne in avant["lignes"] if ligne["reference"])
    assert joint["regle"]["code"] == voisin["regle"]["code"] == "PIECE_INCLUSE"
    correction = {"regle_code": "PIECE_INCLUSE", "regle_source": joint["regle"]["source"], "champ": champ, "valeur": valeur}
    apres = calculer_facture(conn, "INT-IDF-2025-18197", DEUX_JOINTS, [correction])
    assert (apres["lignes"][-2][champ], apres["lignes"][-1]) == (valeur, voisin)


@pytest.mark.parametrize("champ, valeur, ecart", [("prix_unitaire", 10, 10 - 33.42), ("quantite", 4, 3 * 33.42)])
def test_une_correction_ne_touche_que_sa_reference(conn, champ, valeur, ecart):
    avant = calculer_facture(conn, "LY25-0646", DEUX_JOINTS)
    joint, voisin = avant["lignes"][-2:]
    assert joint["libelle"] == voisin["libelle"] and joint["reference"] != voisin["reference"]
    correction = {"regle_code": joint["regle"]["code"], "regle_source": joint["regle"]["source"],
                  "champ": champ, "valeur": valeur}
    apres = calculer_facture(conn, "LY25-0646", DEUX_JOINTS, [correction])
    assert apres["lignes"][-1] == voisin
    assert apres["total_ht"] == pytest.approx(avant["total_ht"] + ecart)


def prix_corrige_sur(facture, dossier_id, prix):
    piece = next(ligne for ligne in facture["lignes"] if ligne["reference"])
    return {"dossier_id": dossier_id, "regle_code": piece["regle"]["code"], "regle_source": piece["regle"]["source"],
            "champ": "prix_unitaire", "valeur": prix}


def test_une_correction_venue_d_ailleurs_ne_rejuge_pas_une_facture_conforme(conn):
    dossier = charger_dossier(conn, "LY26-3635")
    assert dossier["etat"] == "facture" and "conforme" in dossier["prochaine_action"]["libelle"]
    d_origine = calculer_facture(conn, "LY26-3635")
    correction = prix_corrige_sur(d_origine, "LY26-1346", 12)
    facture = calculer_facture(conn, "LY26-3635", corrections=[correction])
    assert facture == d_origine
    assert facture["total_ht"] == pytest.approx(dossier["facture_historique"]["total_ht"], abs=1)


def test_une_correction_venue_d_ailleurs_sert_aux_dossiers_a_valider(conn):
    avant = calculer_facture(conn, "LY25-0646")
    correction = prix_corrige_sur(avant, "LY26-5932", 1000)
    assert calculer_facture(conn, "LY25-0646", corrections=[correction])["total_ht"] == pytest.approx(1086)


def test_la_source_d_une_piece_designe_une_seule_reference(conn):
    total, sources = conn.execute("SELECT count(*), count(DISTINCT fichier_source || ligne_source) FROM catalogue_piece").fetchone()
    assert total == sources


def test_une_reference_dictee_deux_fois_fait_une_seule_ligne(conn):
    ticket = {"pieces": [{"reference": "JOINT-UNI-100", "quantite": 1, "extrait": "un joint"},
                         {"reference": "JOINT-UNI-100", "quantite": 2, "extrait": "deux autres joints"}]}
    pieces = [ligne for ligne in calculer_facture(conn, "LY25-0646", ticket)["lignes"] if ligne["reference"]]
    assert [(ligne["quantite"], ligne["extrait_dictee"]) for ligne in pieces] == [(3, "un joint ; deux autres joints")]


def test_une_reference_inconnue_est_refusee(conn):
    with pytest.raises(ValueError, match="INCONNUE-1"):
        calculer_facture(conn, "LY25-0646", {"pieces": [{"reference": "INCONNUE-1", "quantite": 1}]})


def test_un_dossier_inconnu_est_refuse(conn):
    with pytest.raises(LookupError):
        calculer_facture(conn, "LY99-0000")


def test_les_clauses_citees_existent_dans_les_documents():
    for texte, source in REGLES.values():
        fichier, _, clause = source.partition(", « ")
        assert clause.rstrip(" »") in (DATA / fichier).read_text(encoding="utf-8"), (texte, source)
