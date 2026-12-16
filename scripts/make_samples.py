"""Generate demo documents (TXT + PDF, plus one scanned PNG) into ./samples.
All names/numbers are fictitious."""
import textwrap
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "samples"
OUT.mkdir(exist_ok=True)

DOCS = {
"01_sale_deed": """DEED OF SALE
THIS DEED OF SALE is made at Pune on this 12th day of March 2025 between Ramesh Patil (hereinafter called the Vendor) and Sunita Deshmukh (hereinafter called the Purchaser).

1. The Vendor is the absolute owner of the flat admeasuring 1,200 sq. ft. built-up area situated on land bearing Survey No. 45/2, Village Hadapsar, Pune, Property ID PMC-45-2-1182.
2. The Vendor hereby sells, conveys and transfers the said property to the Purchaser for a total sale consideration of Rs. 85,00,000/- (Rupees Eighty Five Lakh only), the receipt of which the Vendor hereby acknowledges.
3. The property is sold as is where is basis and the Purchaser shall satisfy himself as to the title of the Vendor.
4. Vacant and peaceful possession of the property is handed over to the Purchaser on the date of this deed.
5. The Purchaser shall bear the stamp duty and registration charges. Stamp duty paid through e-stamp.
6. The Vendor shall indemnify the Purchaser against claims arising from defects in title, but only up to Rs. 10,000/-.
7. The Purchaser waives all rights to raise any claim against the Vendor after registration.
IN WITNESS WHEREOF the parties have signed this deed in the presence of the witnesses below.
Registered before the Sub-Registrar, Haveli No. 4, Pune.""",
"02_ownership_7_12_extract": """7/12 EXTRACT (SATBARA UTARA) - RECORD OF RIGHTS
Village: Hadapsar, Taluka Haveli, District Pune
Survey No. 45/2
Holder (occupant): Ramesh Patil
Total area: 111.5 sq. m
Mutation entry (Ferfar) No. 8841 recorded on 04-02-2019.
Other rights / encumbrances column: Nil.""",
"03_rental_agreement_risky": """RENTAL AGREEMENT
This Rental Agreement is made at Pune on 01-04-2025 between Ramesh Patil (the Landlord) and Anil Verma (the Tenant) for the flat at Survey No. 45/2, Hadapsar, Pune.

1. The monthly rent shall be Rs. 25,000/- payable on or before the 5th of every month.
2. The Tenant shall pay a security deposit equal to six months rent. The deposit is non-refundable and shall be forfeited if the Tenant vacates before 24 months.
3. The Landlord may terminate this agreement at any time without notice and at his sole discretion.
4. The Tenant may vacate by giving one month notice in writing.
5. In case of delay in payment, the Tenant shall pay a penalty of 5% per month on the outstanding amount.
6. The Landlord may increase the rent at any time as he deems fit. Revised monthly rent shall be Rs. 28,000/- from the second month.
7. The Tenant shall indemnify the Landlord against all claims whatsoever arising out of the use of the premises.
8. The Tenant waives all rights to challenge any action of the Landlord.
9. The Landlord may enter and inspect the premises at any time without notice.
10. There is a lock-in period of 11 months during which the Tenant cannot terminate.
Signed by both parties.""",
"04_power_of_attorney": """GENERAL POWER OF ATTORNEY
I, Ramesh Patil (the Principal), resident of Pune, hereby appoint Mahesh Patil (the Agent) as my true and lawful attorney to manage the property at Survey No. 45/2, Hadapsar, Pune, to collect rent and to pay property taxes on my behalf.
1. The Agent shall not sell, mortgage or transfer the said property.
2. This power shall remain valid until revoked by the Principal in writing.
Executed on 10-01-2025 on e-stamp paper and notarised.""",
"05_property_tax_receipt": """PUNE MUNICIPAL CORPORATION - PROPERTY TAX RECEIPT
Assessment year 2024-25
Owner name: Ramesh R. Patil
Property ID: PMC-45-2-1182
Ward number 12, Hadapsar
Built-up area 1,200 sq. ft.
Total property tax paid Rs. 18,450/- on 14-06-2024. Mode: online. No arrears.""",

"B1_sale_deed_mismatch": """DEED OF SALE
THIS DEED OF SALE is made at Pune on this 20th day of June 2025 between Vikram Kulkarni (hereinafter called the Vendor) and Neha Gupta (hereinafter called the Purchaser).

1. The Vendor is the owner of the flat admeasuring 900 sq. ft. situated on land bearing Survey No. 78/1, Village Wagholi, Pune.
2. The Vendor sells the said property to the Purchaser for a total sale consideration of Rs. 60,00,000/-, the receipt of which the Vendor acknowledges.
3. The Vendor assures that the title is clear and free from encumbrance and shall indemnify the Purchaser against any defect in title.
4. Possession is handed over to the Purchaser on this day.
5. Stamp duty paid through e-stamp. Registered before the Sub-Registrar, Haveli No. 2, Pune.
IN WITNESS WHEREOF the parties have signed in the presence of the witnesses.""",
"B2_ownership_7_12_other_owner": """7/12 EXTRACT (SATBARA UTARA) - RECORD OF RIGHTS
Village: Wagholi, Taluka Haveli, District Pune
Survey No. 78/2
Holder (occupant): Suresh Pawar
Total area: 150 sq. m
Other rights / encumbrances column: Bank of Maharashtra loan Rs. 20,00,000/-.""",
"C1_lease_deed_clean": """LEASE DEED
This Lease Deed is made at Mumbai on 05-05-2025 between Anjali Mehta (the Lessor) and Rahul Verma (the Lessee).

1. The Lessor demises the commercial premises at Survey No. 12/3, Andheri, Mumbai to the Lessee for a lease term of 9 years commencing 05-05-2025.
2. The lease rent shall be Rs. 60,000/- per month, with an annual escalation of 5%.
3. The Lessee shall pay a refundable security deposit of Rs. 3,00,000/- which shall be returned within 30 days of handing back possession, after deducting proven arrears.
4. Either party may terminate this lease by giving 90 days written notice.
5. The Lessee shall not assign or sublet the premises without the written consent of the Lessor.
6. The Lessee shall bear electricity, water and maintenance charges. The Lessor shall bear property tax.
7. This lease is stamped with e-stamp duty and shall be registered with the Sub-Registrar.
8. Disputes shall be referred to arbitration at Mumbai.
Witness 1: Priya Kulkarni. Witness 2: Amit Sharma.""",
"06_encumbrance_certificate": """ENCUMBRANCE CERTIFICATE (FORM 15)
Issued by the Sub-Registrar Office, Haveli, Pune.
Certified that no encumbrance is found on the property bearing Survey No. 45/2, Village Hadapsar, in the name of Ramesh Patil for the period 01-01-2000 to 31-12-2024. Nil encumbrance.""",
}


def write_pdf(path, text):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    from html import escape
    ss = getSampleStyleSheet()
    story = []
    for i, line in enumerate(text.split("\n")):
        if not line.strip():
            story.append(Spacer(1, 6)); continue
        story.append(Paragraph(escape(line), ss["Title" if i == 0 else "BodyText"]))
    SimpleDocTemplate(str(path), pagesize=A4).build(story)


def write_png(path, text):
    from PIL import Image, ImageDraw, ImageFont
    font = None
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            font = ImageFont.truetype(p, 30); break
    font = font or ImageFont.load_default()
    lines = [l for raw in text.split("\n") for l in (textwrap.wrap(raw, 55) or [""])]
    img = Image.new("RGB", (1500, 60 + 48 * len(lines)), "white")
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        d.text((40, 30 + 48 * i), l, fill="black", font=font)
    img.save(path)


if __name__ == "__main__":
    for name, text in DOCS.items():
        (OUT / f"{name}.txt").write_text(text, encoding="utf-8")
        write_pdf(OUT / f"{name}.pdf", text)
    write_png(OUT / "07_scanned_tax_receipt.png", DOCS["05_property_tax_receipt"])
    print("samples written:", len(list(OUT.iterdir())))
