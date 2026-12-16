from app.services import classifier, clauses, matching, risk, verification


def test_classifier():
    assert classifier.classify("LEASE DEED between the Lessor and the Lessee, lease term 30 years, lease rent per annum")["type"] == "lease_agreement"
    assert classifier.classify("ENCUMBRANCE CERTIFICATE issued by Sub-Registrar, nil encumbrance")["type"] == "encumbrance_certificate"


def test_clause_entities():
    e = clauses.extract_entities("between Ramesh Patil (the Landlord) and Anil Verma (the Tenant). Rent Rs. 25,000/- Survey No. 45/2 area 1,200 sq. ft")
    assert {p["role"] for p in e["parties"]} == {"Landlord", "Tenant"}
    assert e["amounts"][0]["value"] == 25000 and e["survey_numbers"] == ["45/2"]


def test_risk_rules():
    cl = clauses.analyse_clauses("1. The deposit is non-refundable and forfeited on early exit.\n\n2. The Landlord may terminate at any time without notice.")
    r = risk.analyse_risks("rental_agreement", cl, {})
    titles = {f["title"] for f in r["flagged_clauses"]}
    assert "One-sided termination right" in titles and r["overall"] == "high"


def test_name_matching():
    assert matching.name_match("Ramesh R. Patil", "RAMESH PATIL")["level"] == "match"
    assert matching.name_match("Ramesh Patil", "Sunita Joshi")["level"] == "mismatch"


def test_qr():
    assert verification.classify_qr("https://bit.ly/abc")["status"] == "suspicious"
    assert verification.classify_qr("https://igrmaharashtra.gov.in/x")["status"] == "official_domain"
    assert verification.classify_qr("https://evil.example.com")["status"] == "unrecognised_domain"


def test_poa_negation():
    g, b = verification._powers("The Agent shall not sell or mortgage the property. The Agent may collect rent.")
    assert "sell" in b and "sell" not in g
