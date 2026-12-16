"""Synthetic training corpus for the baseline document classifier.

Generates varied, templated snippets per document type. This bootstraps a
working baseline; for production accuracy, retrain on real, labelled and
anonymised documents (see README -> "Improving the models").
"""
import random

DOC_TYPES = [
    "sale_deed", "rental_agreement", "lease_agreement", "property_tax_receipt",
    "encumbrance_certificate", "power_of_attorney", "ownership_record",
]

_NAMES = ["Ramesh Patil", "Sunita Deshmukh", "Amit Sharma", "Priya Kulkarni", "Vijay Joshi",
          "Anjali Mehta", "Suresh Pawar", "Neha Gupta", "Rahul Verma", "Kavita Rao"]
_PLACES = ["Pune", "Mumbai", "Nagpur", "Nashik", "Thane", "Aurangabad", "Delhi", "Bengaluru", "Hyderabad"]

_T = {
    "sale_deed": [
        "THIS DEED OF SALE is made at {p} between {a} (the Vendor) and {b} (the Purchaser). The Vendor hereby sells, conveys and transfers the property absolutely for a total sale consideration of Rs. {n}. The Vendor has received the full consideration. Survey No. {s}. The Vendor assures clear and marketable title, free from encumbrances. Possession handed over to the Purchaser. Registered before the Sub-Registrar.",
        "SALE DEED executed on this day by {a} as Vendor in favour of {b} as Vendee. The vendor transfers all rights, title and interest in the flat. Consideration Rs. {n} paid. Vendee shall bear stamp duty and registration charges. Vendor indemnifies the vendee against defects in title.",
        "ABSOLUTE SALE DEED. The Seller {a} agrees to sell and the Buyer {b} agrees to purchase the plot bearing Survey No. {s} at {p} for Rs. {n}. Conveyance of title, delivery of possession, vendor covenants title is free from mortgage.",
    ],
    "rental_agreement": [
        "RENTAL AGREEMENT made at {p} between {a} (Landlord) and {b} (Tenant). Monthly rent Rs. {n} payable on or before the 5th of each month. Security deposit Rs. {n}. The tenant shall pay maintenance and electricity charges. Tenancy for 11 months. Notice of one month for vacating.",
        "LEAVE AND LICENSE AGREEMENT between {a} (Licensor) and {b} (Licensee) for the premises at {p}. Monthly license fee Rs. {n}. Refundable security deposit. Lock-in period six months. Licensee shall not sublet. Licence period eleven months.",
        "This rent agreement is executed between landlord {a} and tenant {b}. Rent of Rs. {n} per month, annual escalation, deposit refundable on vacating, tenant to keep premises in good condition, landlord may inspect with notice.",
    ],
    "lease_agreement": [
        "LEASE DEED executed at {p} between {a} (the Lessor) and {b} (the Lessee). The Lessor demises the premises for a lease term of 30 years at a lease rent of Rs. {n} per annum. The lessee shall pay premium, shall not assign without consent and shall indemnify the lessor against claims. On expiry the lessee shall deliver vacant possession.",
        "LEASE AGREEMENT between Lessor {a} and Lessee {b}. Term of lease nine years, renewable. Lease rent Rs. {n}. The lessee shall use the property for commercial purposes only. Forfeiture and re-entry on breach. Registered lease.",
        "This indenture of lease demises the land bearing Survey No. {s} to the lessee {b} for a term of 99 years, reserving a yearly lease rent. Lessor covenants quiet enjoyment.",
    ],
    "property_tax_receipt": [
        "{p} MUNICIPAL CORPORATION PROPERTY TAX RECEIPT. Assessment year 2024-25. Property tax paid Rs. {n}. Owner name {a}. Ward number 12. Property ID {s}. Payment mode online. Receipt number issued. Tax paid up to date, no arrears.",
        "PROPERTY TAX BILL AND RECEIPT. Municipal ward, assessed annual value, general tax, water tax, sewerage tax, total tax paid Rs. {n} by {a}. Financial year 2023-24. Penalty nil.",
    ],
    "encumbrance_certificate": [
        "ENCUMBRANCE CERTIFICATE issued by the Sub-Registrar office {p}. Certified that no encumbrance is found on the property bearing Survey No. {s} for the period 01-01-2000 to 31-12-2024 in the name of {a}. Nil encumbrance. Search of registers conducted. Fee paid.",
        "FORM 15 ENCUMBRANCE CERTIFICATE. Details of transactions registered: mortgage, sale, gift, release registered during the period. Owner {a}. Sub-Registrar {p}. The property is free from encumbrance.",
    ],
    "power_of_attorney": [
        "GENERAL POWER OF ATTORNEY. I, {a} (the Principal), hereby appoint {b} as my true and lawful attorney (the Agent) to manage, sell, lease and register the property at {p} on my behalf, to appear before the Sub-Registrar and sign documents. The Principal ratifies all acts done by the attorney.",
        "SPECIAL POWER OF ATTORNEY executed by {a} constituting {b} as attorney to deal with Survey No. {s}, to execute sale deed, receive consideration and present documents for registration. This power is irrevocable only if stated.",
    ],
    "ownership_record": [
        "7/12 EXTRACT (SATBARA UTARA) Village {p}. Survey No. {s}. Holder (occupant) {a}. Area 0.{n} hectare. Mutation entry (ferfar) number. Record of rights. Cultivable area, encumbrances column nil.",
        "PROPERTY CARD / RECORD OF RIGHTS. City Survey No. {s}. Owner {a}. Area {n} sq.m. Mutation entries, khata number, khasra number. Land revenue details. Village {p}.",
        "KHATA CERTIFICATE AND EXTRACT. Owner {a}. Property ID {s}. Area in sq. ft. Patta and record of rights as per revenue records of {p}.",
    ],
}


_T_DEV = {
    "sale_deed": [
        "विक्रय विलेख आज {p} में निष्पादित। श्री {a} (विक्रेता) और श्री {b} (क्रेता)। प्रतिफल रु. {n}/- प्राप्त। विक्रेता स्वामित्व का आश्वासन देता है, कब्ज़ा सौंपा, उप-पंजीयक के समक्ष पंजीकरण, स्टाम्प शुल्क क्रेता वहन करेगा। सर्वे नं. {s}।",
        "खरेदीखत आज {p} येथे लिहून दिले. श्री. {a} (विक्रेता) व श्री. {b} (खरेदीदार). मोबदला रु. {n}/- मिळाला. विक्रेता मालकीहक्काची हमी देतो, ताबा दिला, दुय्यम निबंधकांसमोर नोंदणी, मुद्रांक शुल्क खरेदीदार भरेल. सर्व्हे नं. {s}.",
    ],
    "rental_agreement": [
        "किराया अनुबंध {p} में। श्री {a} (मकान मालिक) और श्री {b} (किरायेदार)। मासिक किराया रु. {n}/-, सुरक्षा जमा वापसी योग्य, 11 माह की अवधि, लॉक-इन, 30 दिन की लिखित सूचना, बिजली पानी रखरखाव किरायेदार देगा।",
        "भाडेकरार {p} येथे. श्री. {a} (घरमालक) व श्री. {b} (भाडेकरू). दरमहा भाडे रु. {n}/-, अनामत रक्कम परत केली जाईल, ११ महिन्यांचा कालावधी, लॉक-इन, ३० दिवसांची लेखी नोटीस, वीज पाणी देखभाल भाडेकरू भरेल.",
    ],
    "lease_agreement": [
        "पट्टा विलेख {p}। श्री {a} (पट्टादाता) और श्री {b} (पट्टेदार)। पट्टा अवधि 30 वर्ष, वार्षिक पट्टा किराया रु. {n}/-, प्रीमियम, हस्तांतरण हेतु सहमति, पुनः प्रवेश एवं जब्ती।",
        "भाडेपट्टा करार {p} येथे. श्री. {a} (पट्टादाता) व श्री. {b} (पट्टेदार). पट्टा कालावधी ३० वर्षे, वार्षिक पट्टा भाडे रु. {n}/-, प्रीमियम, हस्तांतरणासाठी संमती, पुनःप्रवेश.",
    ],
    "property_tax_receipt": [
        "{p} नगर निगम संपत्ति कर रसीद। निर्धारण वर्ष 2024-25। मालक श्री {a}। संपत्ति कर रु. {n}/- भुगतान किया, कोई बकाया नहीं। संपत्ति क्रमांक {s}।",
        "{p} महानगरपालिका मिळकत कर पावती. कर आकारणी वर्ष 2024-25. मालक श्री. {a}. मिळकत कर रु. {n}/- भरला, थकबाकी नाही. मिळकत क्रमांक {s}.",
    ],
    "encumbrance_certificate": [
        "भार प्रमाणपत्र। उप-पंजीयक कार्यालय {p}। प्रमाणित किया जाता है कि सर्वे नं. {s} की संपत्ति पर श्री {a} के नाम कोई भार नहीं पाया गया। शून्य भार।",
        "बोजा प्रमाणपत्र. दुय्यम निबंधक कार्यालय {p}. प्रमाणित करण्यात येते की सर्व्हे नं. {s} च्या मिळकतीवर श्री. {a} यांच्या नावे कोणताही बोजा आढळला नाही. बोजा शून्य.",
    ],
    "power_of_attorney": [
        "मुखत्यारनामा (पावर ऑफ अटॉर्नी)। मैं श्री {a} (मुख्य) श्री {b} को अपना अटॉर्नी नियुक्त करता हूँ कि वह मेरी ओर से संपत्ति सर्वे नं. {s} का प्रबंधन, उप-पंजीयक के समक्ष हस्ताक्षर करे।",
        "कुलमुखत्यारपत्र. मी श्री. {a} श्री. {b} यांना माझे मुखत्यार नेमतो, त्यांनी माझ्या वतीने मिळकत सर्व्हे नं. {s} चे व्यवस्थापन, दुय्यम निबंधकांसमोर सही करावी.",
    ],
    "ownership_record": [
        "सात बारा उतारा। गाँव {p}। सर्वे नं. {s}। धारक श्री {a}। क्षेत्र {n} वर्ग मीटर। फेरफार नोंद। अधिकार अभिलेख, भार के कॉलम में शून्य।",
        "७/१२ उतारा. गाव {p}. सर्व्हे नं. {s}. भोगवटादार श्री. {a}. क्षेत्र {n} चौरस मीटर. फेरफार नोंद. हक्क नोंदवही, इतर हक्क रकान्यात काही नाही.",
    ],
}
_NAMES_DEV = ["रमेश पाटिल", "सुनीता देशमुख", "अमित शर्मा", "प्रिया कुलकर्णी", "विजय जोशी", "अंजली मेहता", "सुरेश पवार", "राहुल वर्मा"]
_PLACES_DEV = ["पुणे", "मुंबई", "नागपुर", "नाशिक", "ठाणे", "दिल्ली", "भोपाल"]


def build_corpus(per_template=24, seed=7):
    rnd = random.Random(seed)
    texts, labels = [], []
    for label, templates in _T.items():
        for tpl in templates:
            for _ in range(per_template):
                t = tpl.format(
                    a=rnd.choice(_NAMES), b=rnd.choice(_NAMES), p=rnd.choice(_PLACES),
                    n=f"{rnd.randint(10, 9999) * 100:,}", s=f"{rnd.randint(1, 999)}/{rnd.randint(1, 20)}",
                )
                words = t.split()
                if rnd.random() < 0.5 and len(words) > 30:  # simulate truncated / noisy OCR
                    cut = rnd.randint(20, len(words))
                    words = words[:cut]
                texts.append(" ".join(words))
                labels.append(label)
    for label, templates in _T_DEV.items():
        for tpl in templates:
            for _ in range(per_template):
                t = tpl.format(a=rnd.choice(_NAMES_DEV), b=rnd.choice(_NAMES_DEV), p=rnd.choice(_PLACES_DEV),
                               n=f"{rnd.randint(10, 9999) * 100:,}", s=f"{rnd.randint(1, 999)}/{rnd.randint(1, 20)}")
                words = t.split()
                if rnd.random() < 0.4 and len(words) > 14:
                    words = words[: rnd.randint(10, len(words))]
                texts.append(" ".join(words))
                labels.append(label)
    return texts, labels
