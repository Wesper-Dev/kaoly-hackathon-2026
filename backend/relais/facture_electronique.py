"""Facture validée au format XML Cross Industry Invoice (syntaxe de Factur-X, profil de base EN 16931).

Brouillon de facture structurée, non transmis à une plateforme agréée. Les exports ne donnent ni le SIREN ni le
numéro de TVA de Brévane : des mentions obligatoires manquent, le document n'est donc pas conforme en l'état.
"""

from xml.etree import ElementTree

from fastapi import APIRouter, Response

from relais import memoire
from relais.regles.tarif import TAUX_TVA

MENTION = "brouillon de facture structurée, non transmis à une plateforme agréée"
PROFIL = "urn:cen.eu:en16931:2017"
FACTURE_COMMERCIALE = "380"
ESPACES = {
    "rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100",
    "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
    "udt": "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100",
}
# Source : documents/organigramme.md (aucune table ne décrit Brévane elle-même).
VENDEUR = "Brévane Froid & Cuisine"
VILLE_DU_VENDEUR = {"idf": "Gennevilliers", "lyon": "Vénissieux"}

for prefixe, espace in ESPACES.items():
    ElementTree.register_namespace(prefixe, espace)

routeur = APIRouter(prefix="/api", tags=["facture structurée"])


@routeur.get("/dossiers/{dossier_id}/facture/export.xml")
def exporter(dossier_id: str):
    with memoire.lecture() as conn:
        facture = memoire.exiger_facture_validee(conn, dossier_id)
        passage = conn.execute(
            """SELECT i.id, i.agence, i.date_intervention, c.nom, c.adresse, c.code_postal, c.ville
               FROM intervention i JOIN client c ON c.id = i.client_id WHERE i.id = ?""", (dossier_id,)).fetchone()
    return Response(rediger_xml(facture, passage), media_type="application/xml", headers={
        "content-disposition": f'attachment; filename="brouillon-facture-{dossier_id}.xml"'})


def rediger_xml(facture: dict, passage) -> bytes:
    racine = ElementTree.Element(nom_complet("rsm:CrossIndustryInvoice"))
    ajouter(racine, "rsm:ExchangedDocumentContext/ram:GuidelineSpecifiedDocumentContextParameter/ram:ID", PROFIL)
    rediger_entete(ajouter(racine, "rsm:ExchangedDocument"), facture, passage)
    transaction = ajouter(racine, "rsm:SupplyChainTradeTransaction")
    for ligne in facture["lignes"]:
        rediger_ligne(ajouter(transaction, "ram:IncludedSupplyChainTradeLineItem"), ligne)
    rediger_parties(ajouter(transaction, "ram:ApplicableHeaderTradeAgreement"), passage)
    rediger_date(ajouter(transaction, "ram:ApplicableHeaderTradeDelivery/ram:ActualDeliverySupplyChainEvent/"
                                      "ram:OccurrenceDateTime"), passage["date_intervention"])
    rediger_reglement(ajouter(transaction, "ram:ApplicableHeaderTradeSettlement"), facture)
    return ElementTree.tostring(racine, encoding="UTF-8", xml_declaration=True)


def rediger_entete(document, facture: dict, passage) -> None:
    ajouter(document, "ram:ID", f"BROUILLON-{passage['id']}")
    ajouter(document, "ram:TypeCode", FACTURE_COMMERCIALE)
    rediger_date(ajouter(document, "ram:IssueDateTime"), facture["validee_le"][:10])
    ajouter(document, "ram:IncludedNote/ram:Content", MENTION)


def rediger_ligne(noeud, ligne: dict) -> None:
    ajouter(noeud, "ram:AssociatedDocumentLineDocument/ram:LineID", str(ligne["id"]))
    ajouter(noeud, "ram:SpecifiedTradeProduct/ram:Name", ligne["libelle"].strip())
    ajouter(noeud, "ram:SpecifiedLineTradeAgreement/ram:NetPriceProductTradePrice/ram:ChargeAmount",
            montant(ligne["prix_unitaire"]))
    ajouter(noeud, "ram:SpecifiedLineTradeDelivery/ram:BilledQuantity", f"{ligne['quantite']:g}", unitCode=unite(ligne))
    reglement = ajouter(noeud, "ram:SpecifiedLineTradeSettlement")
    rediger_taux(ajouter(reglement, "ram:ApplicableTradeTax"))
    ajouter(reglement, "ram:SpecifiedTradeSettlementLineMonetarySummation/ram:LineTotalAmount", montant(ligne["montant"]))


def unite(ligne: dict) -> str:
    """Codes UN/ECE : heure, kilogramme ou unité."""
    if ligne["regle"]["code"].startswith("MO_"):
        return "HUR"
    return "KGM" if "(kg)" in ligne["libelle"] else "C62"


def rediger_parties(accord, passage) -> None:
    vendeur = ajouter(accord, "ram:SellerTradeParty")
    ajouter(vendeur, "ram:Name", VENDEUR)
    adresse = ajouter(vendeur, "ram:PostalTradeAddress")
    ajouter(adresse, "ram:CityName", VILLE_DU_VENDEUR[passage["agence"]])
    ajouter(adresse, "ram:CountryID", "FR")
    acheteur = ajouter(accord, "ram:BuyerTradeParty")
    ajouter(acheteur, "ram:Name", passage["nom"])
    adresse = ajouter(acheteur, "ram:PostalTradeAddress")
    ajouter(adresse, "ram:PostcodeCode", passage["code_postal"])
    ajouter(adresse, "ram:LineOne", passage["adresse"])
    ajouter(adresse, "ram:CityName", passage["ville"])
    ajouter(adresse, "ram:CountryID", "FR")


def rediger_reglement(reglement, facture: dict) -> None:
    ajouter(reglement, "ram:InvoiceCurrencyCode", "EUR")
    taxe = ajouter(reglement, "ram:ApplicableTradeTax")
    ajouter(taxe, "ram:CalculatedAmount", montant(facture["tva"]))
    rediger_taux(taxe, base=montant(facture["total_ht"]))
    ajouter(reglement, "ram:SpecifiedTradePaymentTerms/ram:Description", "Échéance à fixer par la comptabilité")
    totaux = ajouter(reglement, "ram:SpecifiedTradeSettlementHeaderMonetarySummation")
    ajouter(totaux, "ram:LineTotalAmount", montant(facture["total_ht"]))
    ajouter(totaux, "ram:TaxBasisTotalAmount", montant(facture["total_ht"]))
    ajouter(totaux, "ram:TaxTotalAmount", montant(facture["tva"]), currencyID="EUR")
    ajouter(totaux, "ram:GrandTotalAmount", montant(facture["total_ttc"]))
    ajouter(totaux, "ram:DuePayableAmount", montant(facture["total_ttc"]))


def rediger_taux(taxe, base: str | None = None) -> None:
    ajouter(taxe, "ram:TypeCode", "VAT")
    if base is not None:
        ajouter(taxe, "ram:BasisAmount", base)
    ajouter(taxe, "ram:CategoryCode", "S")
    ajouter(taxe, "ram:RateApplicablePercent", montant(TAUX_TVA * 100))


def rediger_date(noeud, jour: str) -> None:
    ajouter(noeud, "udt:DateTimeString", jour.replace("-", ""), format="102")


def montant(valeur: float) -> str:
    return f"{valeur:.2f}"


def ajouter(parent, chemin: str, texte: str | None = None, **attributs):
    """Crée chaque balise du chemin sous la précédente et renvoie la dernière."""
    for balise in chemin.split("/"):
        parent = ElementTree.SubElement(parent, nom_complet(balise))
    parent.text = texte
    parent.attrib.update(attributs)
    return parent


def nom_complet(balise: str) -> str:
    prefixe, nom = balise.split(":")
    return f"{{{ESPACES[prefixe]}}}{nom}"
