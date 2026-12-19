"""Compréhension de la dictée : phrases tirées des gabarits réels des exports et dictées orales."""

import json

import httpx
import pytest
from pydantic import ValidationError

from relais import ia

CATALOGUE = [
    {"reference": "COMP-KAL-100", "libelle": "Compresseur hermétique Kalda 100", "famille": "COMP", "marque": "Kalda"},
    {"reference": "COMP-KAL-107", "libelle": "Compresseur hermétique Kalda 107", "famille": "COMP", "marque": "Kalda"},
    {"reference": "COMP-POL-100", "libelle": "Compresseur hermétique Polarys 100", "famille": "COMP", "marque": "Polarys"},
    {"reference": "REGUL-KAL-100", "libelle": "Régulateur électronique / carte de commande Kalda 100", "famille": "REGUL", "marque": "Kalda"},
    {"reference": "JOINT-UNI-100", "libelle": "Joint de porte magnétique", "famille": "JOINT", "marque": None},
    {"reference": "FLUID-UNI-100", "libelle": "Recharge fluide frigorigène (kg)", "famille": "FLUID", "marque": None},
]
KALDA = {"type": "Vitrine réfrigérée", "marque": "Kalda"}


@pytest.fixture(autouse=True)
def sans_cle(monkeypatch):
    for nom in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(nom, raising=False)


def comprendre(texte, machine=KALDA, connues=()):
    return ia.comprendre(texte, machine, CATALOGUE, connues)


def refs(pieces):
    return [p.reference for p in pieces]


@pytest.mark.parametrize("texte", [
    "compresseur hermétique remplacé réf COMP-KAL-100, remise en route, contrôle OK",
    "Diag : compresseur hermetique HS. Change (COMP-KAL-100). RAS.",
    "ne refroidit plus -> compresseur hermétique défectueux. Remplacement COMP-KAL-100. T° ok apres 9 min.",
    "Constat : bruit. compresseur hermétique HS, remplacé (COMP-KAL-100). Essais OK.",
    "J'ai remplacé le compresseur, référence comp kal 100, ça repart.",
    "J'ai changé le compresseur Kalda 100, une heure et demie, tout est OK",
])
def test_piece_posee(texte):
    ticket = comprendre(texte)
    assert refs(ticket.pieces) == ["COMP-KAL-100"]
    assert ticket.pieces_a_commander == []
    assert ticket.pieces[0].extrait in texte
    assert ticket.resolu is True


@pytest.mark.parametrize("texte", [
    "Diag compresseur hermétique HS (COMP-KAL-100). Pas en stock camion. Client prévenu, cder pièce.",
    "compresseur hermétique HS, réf COMP-KAL-100 pas dans le véhicule. Pièce à commander, revisite à planifier.",
    "pas la piece (COMP-KAL-100) dans le kit, a commander. ne refroidit plus",
    "ne démarre plus. Besoin compresseur hermétique COMP-KAL-100, non dispo. Mise en sécurité, revisite.",
    "Le compresseur est mort, il faudra commander le COMP-KAL-100 et repasser",
])
def test_piece_a_commander_jamais_facturee(texte):
    ticket = comprendre(texte)
    assert ticket.pieces == []
    assert refs(ticket.pieces_a_commander) == ["COMP-KAL-100"]
    assert ticket.resolu is False


@pytest.mark.parametrize("texte", [
    "Le compresseur fait du bruit.",
    "Je n'ai pas remplacé le compresseur.",
    "Le compresseur COMP-KAL-100 a peut-être été changé.",
    "J'ai changé le joint JOINT-UNI-100 et le compresseur fait encore du bruit",
])
def test_pose_incertaine_a_confirmer(texte):
    ticket = comprendre(texte)
    assert "COMP-KAL-100" not in refs(ticket.pieces)
    assert any("compresseur" in question.lower() for question in ticket.a_confirmer)


def test_pose_et_commande_dans_la_meme_phrase():
    ticket = comprendre("J'ai remplacé le compresseur COMP-KAL-100, le joint JOINT-UNI-100 est à commander")
    assert refs(ticket.pieces) == ["COMP-KAL-100"]
    assert refs(ticket.pieces_a_commander) == ["JOINT-UNI-100"]


def test_deux_pieces_un_seul_verbe():
    ticket = comprendre("J'ai remplacé le compresseur COMP-KAL-100 et deux joints JOINT-UNI-100")
    assert [(p.reference, p.quantite) for p in ticket.pieces] == [("COMP-KAL-100", 1), ("JOINT-UNI-100", 2)]


def test_carte_de_commande_n_est_pas_une_commande():
    ticket = comprendre("J'ai changé la carte de commande, ça marche")
    assert refs(ticket.pieces) == ["REGUL-KAL-100"]


def test_entretien_sans_piece():
    ticket = comprendre("Dégivrage manuel + réglage régulateur, fonctionne. Surveiller.")
    assert ticket.pieces == ticket.pieces_a_commander == []


def test_reference_ambigue_laissee_au_technicien():
    piece = comprendre("compresseur remplacé, ok").pieces[0]
    assert piece.reference is None
    assert [c.reference for c in piece.choix] == ["COMP-KAL-100", "COMP-KAL-107"]
    assert piece.confiance == 0.5


def test_cinq_choix_au_plus_les_plus_poses_d_abord():
    catalogue = [{"reference": f"JOINT-UNI-{n}", "libelle": "Joint de porte magnétique", "famille": "JOINT", "marque": None}
                 for n in range(100, 111)]
    frequentes = ["JOINT-UNI-107", "JOINT-UNI-103"]
    piece = ia.comprendre("joint remplacé", KALDA, catalogue, frequentes=frequentes).pieces[0]
    assert [c.reference for c in piece.choix] == ["JOINT-UNI-107", "JOINT-UNI-103", "JOINT-UNI-100", "JOINT-UNI-101", "JOINT-UNI-102"]
    assert piece.confiance == 0.09


def test_reference_deja_ecrite_sur_le_bon():
    ticket = comprendre("compresseur remplacé, ok", {"marque": None}, ["COMP-KAL-100"])
    assert ticket.pieces[0].reference == "COMP-KAL-100"
    assert "Référence COMP-KAL-100 reprise du dossier, non dictée" in ticket.a_confirmer


def test_reference_dictee_absente_du_catalogue():
    ticket = comprendre("j'ai remplacé le compresseur COMP-KAL-999")
    assert ticket.pieces[0].reference is None
    assert any("COMP-KAL-999" in question for question in ticket.a_confirmer)


def test_quantite_non_dite():
    ticket = comprendre("compresseur COMP-KAL-100 remplacé")
    assert ticket.pieces[0].quantite == 1
    assert any("uantité" in question for question in ticket.a_confirmer)


@pytest.mark.parametrize("texte", [
    "remplacé 0 COMP-POL-100", "remplacé zéro COMP-POL-100", "posé -3 COMP-POL-100", "posé moins trois COMP-POL-100",
    "remplacé 9999999 COMP-POL-100", "remplacé 9 999 999 COMP-POL-100", "remplacé 1001 COMP-POL-100",
    "remplacé 0 COMP-POL-100 à commander",
])
def test_quantite_invalide_jamais_corrigee_en_silence(texte):
    ticket = comprendre(texte)
    assert ticket.pieces == ticket.pieces_a_commander == []
    assert any("Quantité" in question and "COMP-POL-100" in question for question in ticket.a_confirmer)


@pytest.mark.parametrize("texte", [
    "Au labo du bas, un COMP-POL-100 non posé, à commander demain au dépôt. 1h12 sur place.",
    "Le COMP-POL-100 sera remplacé lundi. À commander ce soir, faut revenir. 1h12.",
    "on posera le COMP-POL-100 demain", "je poserai le COMP-POL-100 la semaine prochaine",
    "COMP-POL-100 à prévoir", "le COMP-POL-100 va être remplacé", "on va remplacer le COMP-POL-100, posé dans le camion",
    "COMP-POL-100 pas encore posé", "je n'ai pas pu remplacer le COMP-POL-100", "COMP-POL-100 jamais posé",
    "aucun COMP-POL-100 posé", "COMP-POL-100 à poser", "reste à monter le COMP-POL-100", "il manque le COMP-POL-100",
    "COMP-POL-100 plus en stock", "COMP-POL-100 en rupture", "COMP-POL-100 doit être changé", "demain on pose le COMP-POL-100",
    "COMP-POL-100 remplacé, non, pas posé", "COMP-POL-100 posé, pièce à commander", "si on change le COMP-POL-100 ça repart",
    "COMP-POL-100 remplacé. En fait le COMP-POL-100 n'a pas été posé.", "impossible de poser le COMP-POL-100",
    "COMP-POL-100 commandé, sera posé mardi", "le COMP-POL-100 devra être remplacé", "COMP-POL-100 non remplacé",
])
def test_negation_futur_ou_commande_jamais_posee(texte):
    ticket = comprendre(texte)
    assert ticket.pieces == []
    assert refs(ticket.pieces_a_commander) == ["COMP-POL-100"] or any("COMP-POL-100" in q for q in ticket.a_confirmer)


@pytest.mark.parametrize("texte, inhabituelle", [
    ("posé 10 JOINT-UNI-100", None), ("posé 11 JOINT-UNI-100", 11), ("posé 1000 JOINT-UNI-100", 1000),
    ("JOINT-UNI-100 HS, commander 12 JOINT-UNI-100", 12),
])
def test_quantite_inhabituelle_acceptee_mais_a_confirmer(texte, inhabituelle):
    ticket = comprendre(texte)
    assert len(ticket.pieces + ticket.pieces_a_commander) == 1
    alertes = [q for q in ticket.a_confirmer if q.startswith("Quantité inhabituelle")]
    assert alertes == ([f"Quantité inhabituelle : {inhabituelle} (Joint de porte magnétique)"] if inhabituelle else [])


def test_quantite_refusee_citee_telle_que_dite():
    assert "Quantité 9999999 impossible" in comprendre("remplacé 9999999 COMP-POL-100").a_confirmer[0]


def test_non_posee_a_commander_est_une_commande():
    assert refs(comprendre("un COMP-POL-100 non posé, à commander demain au dépôt").pieces_a_commander) == ["COMP-POL-100"]


def test_piece_posee_n_herite_pas_de_la_reference_a_commander():
    ticket = comprendre("J'ai changé le joint du haut, il faut commander un JOINT-UNI-100 pour le bas")
    assert refs(ticket.pieces_a_commander) == ["JOINT-UNI-100"]
    assert ticket.pieces[0].extrait == "J'ai changé le joint du haut"
    catalogue = CATALOGUE + [{"reference": "JOINT-UNI-107", "libelle": "Joint", "famille": "JOINT", "marque": None}]
    posee = ia.comprendre("J'ai changé le joint du haut, il faut commander un JOINT-UNI-100 pour le bas", KALDA, catalogue).pieces[0]
    assert posee.reference is None


def test_fluide_au_kilo():
    ticket = comprendre("J'ai changé la sonde, et remis 1,5 kg de fluide")
    assert [(p.reference, p.quantite) for p in ticket.pieces if p.reference] == [("FLUID-UNI-100", 1.5)]


@pytest.mark.parametrize("texte, heures", [
    ("resté 2 heures", 2), ("1h30 sur place", 1.5), ("une heure et demie", 1.5), ("deux heures trente", 2.5),
    ("quarante-cinq minutes", 0.75), ("une demi-heure", 0.5), ("trois quarts d'heure", 0.75), ("1,5 heure", 1.5),
    ("une heure et quart", 1.25), ("deux heures de travail, trente minutes de trajet", 2),
    ("arrivé à 14h30, une heure sur place", 1), ("en panne depuis deux heures", None), ("rien", None),
])
def test_duree(texte, heures):
    ticket = comprendre(texte)
    assert ticket.duree_heures == heures
    assert any("urée" in question for question in ticket.a_confirmer) is (heures is None)


@pytest.mark.parametrize("texte, resolu", [
    ("compresseur changé, tout refonctionne", True), ("joint changé, ça remarche", True), ("remis en route", True),
    ("remise en service", True), ("contrôle OK", True), ("la vitrine fonctionne à nouveau", True), ("panne résolue", True),
    ("ça redémarre", True), ("ne démarrait pas, contacteur changé, tout refonctionne", True),
    ("toujours en panne", False), ("joint changé, ne redémarre pas", False), ("à revoir", False),
    ("contrôle OK mais toujours en panne", False), ("ça remarche pas", False), ("ça ne refonctionne toujours pas", False),
    ("panne non résolue", False), ("la machine n'est pas repartie", False),
    ("ça marche pas", None), ("ne fonctionne plus", None),
])
def test_resultat_de_la_visite(texte, resolu):
    ticket = comprendre(texte)
    assert ticket.resolu is resolu
    assert ("Panne résolue ou non ?" in ticket.a_confirmer) is (resolu is None)


def test_demande_de_devis():
    ticket = comprendre("Compresseur COMP-KAL-100 remplacé. Le client veut un devis pour remplacer la vitrine et son compresseur.")
    assert ticket.demande_devis.objet == "Remplacer la vitrine et son compresseur"
    assert refs(ticket.pieces) == ["COMP-KAL-100"]
    assert comprendre("pas de devis demandé").demande_devis is None


def test_aucun_montant_dans_le_ticket():
    with pytest.raises(ValidationError):
        ia.Ticket.model_validate({"mode": "ia", "total_ht": 120})
    with pytest.raises(ValidationError):
        ia.Piece.model_validate({"libelle": "Joint", "quantite": 1, "confiance": 1, "extrait": "joint", "prix": 3})


def test_sans_cle_le_mode_secours_est_dit():
    ticket = comprendre("joint changé")
    assert ticket.mode == "secours"
    assert "clé" in ticket.motif_secours


# --- fournisseurs : réponses HTTP simulées ---

LECTURE = {
    "pieces": [{"extrait": "compresseur remplacé", "famille": "COMP", "reference_dite": None, "marque_dite": "Kalda 107",
                "quantite": 1, "etat": "posee"}],
    "duree_heures": 2.0, "resolu": True, "devis_objet": None,
}


def reponse(fournisseur, contenu):
    if fournisseur == "anthropic":
        return {"stop_reason": "end_turn", "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": contenu}]}
    return {"choices": [{"message": {"content": contenu}}]}


def brancher(monkeypatch, fournisseur, traiter):
    monkeypatch.setenv("LLM_PROVIDER", fournisseur)
    monkeypatch.setenv("LLM_API_KEY", "cle-de-test")
    monkeypatch.setenv("LLM_MODEL", "modele-de-test")
    vrai_client = httpx.Client
    monkeypatch.setattr(ia.httpx, "Client", lambda **k: vrai_client(transport=httpx.MockTransport(traiter), **k))


@pytest.mark.parametrize("fournisseur, hote", [("anthropic", "api.anthropic.com"), ("openrouter", "openrouter.ai")])
def test_fournisseur(monkeypatch, fournisseur, hote):
    recues = []

    def traiter(requete):
        recues.append(requete)
        return httpx.Response(200, json=reponse(fournisseur, json.dumps(LECTURE)))

    brancher(monkeypatch, fournisseur, traiter)
    ticket = comprendre("compresseur remplacé, deux heures, ça marche")
    assert (ticket.mode, ticket.motif_secours) == ("ia", None)
    assert refs(ticket.pieces) == ["COMP-KAL-107"]
    assert recues[0].url.host == hote
    assert json.loads(recues[0].content)["model"] == "modele-de-test"
    assert "prix" not in recues[0].content.decode().lower()


def test_extrait_invente_jamais_facture(monkeypatch):
    invente = {**LECTURE, "pieces": [{**LECTURE["pieces"][0], "extrait": "joint de porte changé"}]}
    brancher(monkeypatch, "openrouter", lambda r: httpx.Response(200, json=reponse("openrouter", json.dumps(invente))))
    ticket = comprendre("compresseur remplacé")
    assert ticket.pieces == []
    assert ticket.a_confirmer


@pytest.mark.parametrize("texte, piece", [
    ("un COMP-POL-100 non posé, à commander demain", {"extrait": "un COMP-POL-100 non posé", "reference_dite": "COMP-POL-100"}),
    ("un COMP-POL-100 non posé, à commander demain", {"extrait": "COMP-POL-100"}),
    ("le compresseur sera remplacé lundi", {"extrait": "le compresseur"}),
    ("la platine, pas posée, à commander", {"extrait": "la platine", "famille": "REGUL"}),
    ("JOINT-UNI-100 posé, COMP-POL-100 à commander", {"extrait": "COMP-POL-100", "reference_dite": "COMP-POL-100"}),
    ("posé 0 COMP-POL-100", {"extrait": "COMP-POL-100"}),
    ("posé -3 COMP-POL-100", {"extrait": "COMP-POL-100", "quantite": 3}),
    ("compresseur remplacé", {"quantite": 0}),
    ("compresseur remplacé", {"quantite": -3}),
    ("compresseur remplacé", {"quantite": 9999999}),
])
def test_le_texte_prime_sur_le_modele(monkeypatch, texte, piece):
    lecture = {**LECTURE, "pieces": [{**LECTURE["pieces"][0], "marque_dite": None, **piece}]}
    brancher(monkeypatch, "openrouter", lambda r: httpx.Response(200, json=reponse("openrouter", json.dumps(lecture))))
    ticket = comprendre(texte)
    assert ticket.mode == "ia"
    assert ticket.pieces == []
    assert ticket.a_confirmer


def test_tournure_inconnue_des_regles_laissee_au_modele(monkeypatch):
    lecture = {**LECTURE, "pieces": [{**LECTURE["pieces"][0], "extrait": "le compresseur est neuf"}]}
    brancher(monkeypatch, "openrouter", lambda r: httpx.Response(200, json=reponse("openrouter", json.dumps(lecture))))
    assert refs(comprendre("le compresseur est neuf, ça tourne").pieces) == ["COMP-KAL-107"]


def expirer(requete):
    raise httpx.ReadTimeout("trop long", request=requete)


@pytest.mark.parametrize("traiter", [
    lambda r: httpx.Response(200, json=reponse("anthropic", "ceci n'est pas du JSON")),
    lambda r: httpx.Response(200, json=reponse("anthropic", json.dumps({**LECTURE, "total_ht": 99}))),
    lambda r: httpx.Response(200, json={"stop_reason": "refusal", "content": []}),
    lambda r: httpx.Response(401, json={"error": "clé"}),
    lambda r: httpx.Response(200, text="<html>"),
    expirer,
])
def test_echec_du_fournisseur_bascule_en_secours(monkeypatch, traiter):
    brancher(monkeypatch, "anthropic", traiter)
    ticket = comprendre("compresseur remplacé COMP-KAL-100")
    assert ticket.mode == "secours"
    assert ticket.motif_secours
    assert "cle-de-test" not in ticket.motif_secours
    assert refs(ticket.pieces) == ["COMP-KAL-100"]


@pytest.mark.parametrize("traiter, attendu", [
    (lambda r: httpx.Response(402, text="refus pour cle-de-test : digicode 4321"), "HTTP 402, HTTPStatusError"),
    (lambda r: httpx.Response(200, json=reponse("openrouter", '{"pieces": "digicode 4321"}')), "ValidationError"),
])
def test_journal_sans_dictee_ni_reponse_ni_cle(monkeypatch, caplog, traiter, attendu):
    brancher(monkeypatch, "openrouter", traiter)
    comprendre("digicode 4321, joint changé")
    assert "openrouter" in caplog.text and attendu in caplog.text
    assert "4321" not in caplog.text and "cle-de-test" not in caplog.text


def test_fournisseur_inconnu(monkeypatch):
    brancher(monkeypatch, "autre", expirer)
    assert "autre" in comprendre("rien").motif_secours
