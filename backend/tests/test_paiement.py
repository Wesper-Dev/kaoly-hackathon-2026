"""Paiement en mode test : Stripe simulé en HTTP, jamais de clé réelle acceptée."""

from urllib.parse import parse_qs

import httpx
import pytest
from test_api import BON, client, confirmer  # noqa: F401

from relais import api, paiement

LIEN = f"/api/dossiers/{BON}/paiement/lien"
ETAT = f"/api/dossiers/{BON}/paiement"


class StripeSimule:
    def __init__(self):
        self.creations, self.lectures, self.sessions = [], 0, {}

    def __call__(self, requete):
        assert requete.url.host == "api.stripe.com"
        assert requete.headers["authorization"] == "Bearer sk_test_simulee"
        if requete.method == "GET":
            self.lectures += 1
            return httpx.Response(200, json=self.sessions[requete.url.path.rsplit("/", 1)[-1]])
        self.creations.append((requete.headers["idempotency-key"], parse_qs(requete.content.decode())))
        numero = f"cs_test_{len(self.creations)}"
        self.sessions[numero] = {"id": numero, "url": f"https://checkout.stripe.com/{numero}", "status": "open",
                                 "payment_status": "unpaid", "livemode": False}
        return httpx.Response(200, json=self.sessions[numero])


def brancher(monkeypatch, traiter):
    vrai_client = httpx.Client
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_simulee")
    monkeypatch.setattr(paiement.httpx, "Client", lambda **k: vrai_client(transport=httpx.MockTransport(traiter), **k))


@pytest.fixture
def horloge(monkeypatch):
    instant = [1000.0]
    monkeypatch.setattr(paiement, "horloge", lambda: instant[0])
    return instant


@pytest.fixture
def stripe(client, monkeypatch, horloge):
    paiement.etats_relus.clear()
    simule = StripeSimule()
    brancher(monkeypatch, simule)
    return simule


def valider(client):
    confirmer(client)
    reponse = client.post(f"/api/dossiers/{BON}/facture/valider", json={"auteur": "Comptabilité"})
    return reponse.json()["facture_preparee"]


def payer(stripe, session="cs_test_1"):
    stripe.sessions[session] |= {"status": "complete", "payment_status": "paid"}


@pytest.mark.parametrize("cle", [None, "", "sk_live_interdite", "rk_test_restreinte", "pk_test_publique"])
def test_inactif_sans_cle_de_test(client, monkeypatch, cle):
    monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)
    if cle is not None:
        monkeypatch.setenv("STRIPE_SECRET_KEY", cle)
    for reponse in (client.post(LIEN), client.get(ETAT)):
        assert reponse.status_code == 503
        assert "sk_test_" in reponse.json()["detail"]
        assert not cle or cle not in reponse.text
    assert client.get("/api/sante").json()["paiement"] == "inactif"


def test_session_pour_le_total_ttc(client, stripe):
    facture = valider(client)
    reponse = client.post(LIEN)
    assert reponse.status_code == 200, reponse.text
    assert reponse.json() == {"etat": "en_attente", "mode": "test", "session_id": "cs_test_1",
                              "url": "https://checkout.stripe.com/cs_test_1", "montant_ttc": facture["total_ttc"], "paye_le": None}
    _, envoye = stripe.creations[0]
    assert envoye["line_items[0][price_data][unit_amount]"] == [str(round(facture["total_ttc"] * 100))]
    assert envoye["line_items[0][price_data][currency]"] == ["eur"]
    assert envoye["mode"] == ["payment"]
    assert "/suivi/" in envoye["success_url"][0]
    assert "Grand Hôtel" not in str(envoye)
    assert client.get("/api/sante").json()["paiement"] == "actif (mode test)"


def test_refus_si_non_validee(client, stripe):
    confirmer(client)
    assert client.post(LIEN).status_code == 409
    assert client.post("/api/dossiers/INCONNU/paiement/lien").status_code == 404
    assert client.get("/api/dossiers/INCONNU/paiement").status_code == 404
    assert stripe.creations == []


def test_lien_encore_ouvert_reutilise(client, stripe):
    valider(client)
    assert client.post(LIEN).json() == client.post(LIEN).json()
    assert len(stripe.creations) == 1


def test_lien_expire_remplace(client, stripe):
    valider(client)
    client.post(LIEN)
    stripe.sessions["cs_test_1"]["status"] = "expired"
    assert client.get(ETAT).json()["etat"] == "expire"
    assert client.post(LIEN).json()["session_id"] == "cs_test_2"
    assert stripe.creations[0][0] != stripe.creations[1][0]


def test_etat_avant_tout_lien(client, stripe):
    assert client.get(ETAT).json()["etat"] == "aucun"


def test_lecture_repetee_sans_rappeler_stripe(client, stripe, horloge):
    valider(client)
    client.post(LIEN)
    for _ in range(4):
        assert client.get(ETAT).json()["etat"] == "en_attente"
        horloge[0] += 1
    assert stripe.lectures == 1
    horloge[0] += 5
    client.get(ETAT)
    assert stripe.lectures == 2


def test_lectures_du_paiement_limitees_sans_bloquer_les_ecritures(client, stripe, monkeypatch):
    monkeypatch.setattr(api, "ECRITURES_PAR_MINUTE", 3)
    entetes = {"x-forwarded-for": "1.1.1.1"}
    assert [client.get(ETAT, headers=entetes).status_code for _ in range(4)] == [200, 200, 200, 429]
    assert client.post("/api/demo/reset", headers=entetes).status_code == 200
    assert client.get(f"/api/dossiers/{BON}", headers=entetes).status_code == 200


def test_paiement_recu_une_seule_fois(client, stripe, horloge):
    valider(client)
    client.post(LIEN)
    assert client.get(ETAT).json()["etat"] == "en_attente"
    horloge[0] += 6
    assert client.get(f"/api/dossiers/{BON}").json()["etat"] == "facture_validee"
    payer(stripe)
    recu = client.get(ETAT).json()
    assert recu["etat"] == "paye" and recu["paye_le"]
    lectures = stripe.lectures
    assert client.get(ETAT).json() == recu
    assert stripe.lectures == lectures
    dossier = client.get(f"/api/dossiers/{BON}").json()
    assert dossier["etat"] == "paye"
    assert [e["texte"] for e in dossier["evenements"] if e["type"] == "paiement"] == ["Paiement reçu (mode test)"]
    assert dossier["prochaine_action"]["libelle"] == "Prendre la demande de devis"
    assert client.post(LIEN).status_code == 409


def test_lien_redemande_apres_paiement(client, stripe):
    valider(client)
    client.post(LIEN)
    payer(stripe)
    assert client.post(LIEN).status_code == 409
    assert client.get(f"/api/dossiers/{BON}").json()["etat"] == "paye"


def test_session_reelle_refusee(client, stripe):
    valider(client)
    client.post(LIEN)
    payer(stripe)
    stripe.sessions["cs_test_1"]["livemode"] = True
    assert client.get(ETAT).status_code == 502
    assert client.get(f"/api/dossiers/{BON}").json()["etat"] == "facture_validee"


def en_panne(requete):
    raise httpx.ConnectError("panne", request=requete)


@pytest.mark.parametrize("traiter", [en_panne, lambda r: httpx.Response(401, text="secret sk_test_simulee"),
                                     lambda r: httpx.Response(200, text="pas du JSON")])
def test_stripe_en_panne(client, monkeypatch, caplog, traiter):
    valider(client)
    brancher(monkeypatch, traiter)
    reponse = client.post(LIEN)
    assert reponse.status_code == 502
    assert "sk_test_simulee" not in reponse.text + caplog.text
    assert client.get(ETAT).json()["etat"] == "aucun"
