"""Build 6 specimen legal documents (Sale Deed + Rental Agreement in English,
Hindi and Marathi) as properly laid-out A4 PDFs using Chromium (Playwright).

Requires:  pip install playwright && playwright install chromium
Output:    samples/standard/*.pdf   (all parties, numbers and addresses are fictitious)
"""
from html import escape as e
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "samples" / "standard"

CSS = """
body{font-family:'Liberation Serif','Times New Roman','FreeSerif',serif;font-size:11.5pt;line-height:1.62;color:#111;margin:0;padding:0}
.page{padding:0}
.stamp{border:1.2px solid #222;padding:6px 12px;font-size:9.5pt;margin:0 0 18px auto;width:80%;text-align:center;letter-spacing:.2px}
h1{text-align:center;font-size:17pt;margin:6px 0 2px;letter-spacing:1px;text-transform:uppercase}
.sub{text-align:center;font-size:10.5pt;margin-bottom:14px}
p{margin:0 0 9px;text-align:justify}
.party{margin:6px 0 6px 0}
.part{text-align:right;font-weight:bold;font-size:10.5pt}
.mid{text-align:center;font-weight:bold;margin:8px 0}
h2{font-size:12pt;margin:14px 0 6px;text-align:left;text-transform:uppercase}
ol.rec{list-style:upper-alpha;padding-left:28px;margin:0 0 8px}ol.rec li{margin-bottom:7px;text-align:justify}
ol.cl{padding-left:0;margin:0;list-style:none;counter-reset:c}
ol.cl li{counter-increment:c;margin-bottom:9px;text-align:justify;padding-left:26px;position:relative}
ol.cl li:before{content:counter(c) ".";position:absolute;left:0;font-weight:bold}
ol.cl li b{font-weight:bold}
.sched{border:1px solid #333;padding:8px 12px;margin:6px 0 10px}
.sched div{margin:2px 0}
.sig{display:flex;justify-content:space-between;gap:30px;margin-top:34px;page-break-inside:avoid}
.sig div{flex:1;text-align:center;font-size:10.5pt}
.sig .line{border-top:1px solid #111;margin-top:48px;padding-top:4px}
.wit{margin-top:22px;page-break-inside:avoid}
.wit table{width:100%;border-collapse:collapse}.wit td{width:50%;padding:6px 8px;vertical-align:top;font-size:10.5pt}
"""

# ------------------------------------------------------------------ DATA
# Each doc: title, subtitle, stamp, intro, parties[(html, part_label)], recitals_title, recitals[], witness_title,
# clauses[(heading, text)], schedule_title, schedule[], closing, sign[(label,sub)], wit_title, wit_name, wit_addr, footer
D = {}

# ============================ SALE DEED ============================
D["SaleDeed_English"] = dict(
    lang="en", file="SaleDeed_English.pdf",
    title="Sale Deed", subtitle="(Conveyance of Immovable Property)",
    stamp="NON-JUDICIAL e-STAMP &nbsp;|&nbsp; Certificate No.: ______________ &nbsp;|&nbsp; Stamp Duty: Rs. ______________",
    intro="THIS DEED OF SALE is made and executed at Pune on this 12th day of March 2025",
    parties=[
        ("<b>Mr. Ramesh Patil</b>, aged 52 years, occupation: service, residing at Flat No. 12, Ganga Heights, Kothrud, Pune 411038 (hereinafter called <b>“the Vendor”</b>, which expression shall, unless repugnant to the context or meaning thereof, include his heirs, legal representatives, executors, administrators and assigns) of the FIRST PART", None),
        ("AND", "mid"),
        ("<b>Mrs. Sunita Deshmukh</b>, aged 45 years, occupation: business, residing at Flat No. 7, Lake View Apartments, Aundh, Pune 411007 (hereinafter called <b>“the Purchaser”</b>, which expression shall, unless repugnant to the context or meaning thereof, include her heirs, legal representatives, executors, administrators and assigns) of the SECOND PART", None),
    ],
    recitals_title="WHEREAS:",
    recitals=[
        "The Vendor is the absolute owner of Flat No. 502 on the fifth floor of the building known as “Sai Residency”, constructed on land bearing Survey No. 45/2, Village Hadapsar, Taluka Haveli, District Pune, admeasuring 1,200 sq. ft. built-up area, more particularly described in the Schedule hereunder written (hereinafter called “the Schedule Property”), having acquired the same by a registered Sale Deed dated 15-06-2015 and the Vendor’s name is recorded in the revenue records.",
        "The Vendor has agreed to sell and the Purchaser has agreed to purchase the Schedule Property, free from all encumbrances, for a total consideration of Rs. 85,00,000/- (Rupees Eighty Five Lakh only) under an Agreement for Sale dated 10-01-2025.",
    ],
    witness_title="NOW THIS DEED WITNESSETH AS FOLLOWS:",
    clauses=[
        ("Consideration.", "In consideration of the sum of Rs. 85,00,000/- (Rupees Eighty Five Lakh only), of which Rs. 8,50,000/- was paid as earnest money at the time of the Agreement for Sale and the balance Rs. 76,50,000/- has been paid by RTGS before the execution of this Deed, the receipt of which the Vendor hereby admits and acknowledges, the Vendor hereby sells."),
        ("Transfer.", "The Vendor hereby sells, conveys and transfers unto the Purchaser the Schedule Property together with all rights, title, interest, easements and appurtenances thereto, absolutely and forever."),
        ("Assurance of title.", "The Vendor declares and assures that he has a clear and marketable title to the Schedule Property and that the same is free from any mortgage, charge, lien, lis pendens, attachment, acquisition or other encumbrance."),
        ("Possession.", "The Vendor has delivered vacant and peaceful possession of the Schedule Property to the Purchaser on the date of this Deed."),
        ("Indemnity.", "If the Purchaser suffers any loss owing to a defect in the Vendor’s title or a breach of any assurance given in this Deed, the Vendor shall indemnify the Purchaser against such loss."),
        ("Taxes and outgoings.", "All property tax, society charges and other outgoings up to the date of possession shall be borne by the Vendor and thereafter by the Purchaser."),
        ("Further assurance.", "At the request and cost of the Purchaser, the Vendor shall execute such further documents and assist in the mutation of the Purchaser’s name in the revenue and society records as may be required to perfect the title."),
        ("Stamp duty and registration.", "Stamp duty payable on this Deed has been paid by e-stamp and the registration charges shall be borne by the Purchaser. This Deed is being presented for registration before the Sub-Registrar, Haveli, Pune."),
        ("Title documents.", "The Vendor has handed over to the Purchaser all original title documents relating to the Schedule Property."),
        ("Jurisdiction.", "The courts at Pune shall have jurisdiction in respect of any dispute arising out of this Deed."),
    ],
    schedule_title="SCHEDULE OF THE PROPERTY",
    schedule=["Flat No. 502, fifth floor, “Sai Residency”, constructed on land bearing Survey No. 45/2, Village Hadapsar, Taluka Haveli, District Pune, admeasuring 1,200 sq. ft. built-up area.",
              "Bounded: East — Internal road; West — Building B; North — Open space; South — Sai Residency, Block A."],
    closing="IN WITNESS WHEREOF the Vendor and the Purchaser have signed this Deed on the day, month and year first hereinabove written in the presence of the following witnesses.",
    sign=[("VENDOR", "(Mr. Ramesh Patil)"), ("PURCHASER", "(Mrs. Sunita Deshmukh)")],
    wit_title="WITNESSES:", wit_name="Name", wit_addr="Address", sig_label="Signature",
    footer="SPECIMEN DOCUMENT — fictitious parties, for software testing only; not a legal instrument.",
)

D["SaleDeed_Hindi"] = dict(
    lang="hi", file="SaleDeed_Hindi.pdf",
    title="विक्रय विलेख", subtitle="(स्थावर संपत्ति का अंतरण — सेल डीड)",
    stamp="गैर-न्यायिक ई-स्टाम्प &nbsp;|&nbsp; प्रमाणपत्र क्र.: ______________ &nbsp;|&nbsp; स्टाम्प शुल्क: रु. ______________",
    intro="यह विक्रय विलेख आज दिनांक 12 मार्च 2025 को पुणे में निष्पादित किया गया है",
    parties=[
        ("<b>श्री रमेश पाटिल</b>, आयु 52 वर्ष, व्यवसाय — नौकरी, निवासी फ्लैट नं. 12, गंगा हाइट्स, कोथरूड, पुणे – 411038 (जिसे इसमें आगे <b>“विक्रेता”</b> कहा गया है, और जिस अभिव्यक्ति में, जब तक संदर्भ से विपरीत न हो, उसके उत्तराधिकारी, विधिक प्रतिनिधि, निष्पादक, प्रशासक एवं समनुदेशिती सम्मिलित माने जाएँगे) — <b>प्रथम पक्ष</b>", None),
        ("और", "mid"),
        ("<b>श्रीमती सुनीता देशमुख</b>, आयु 45 वर्ष, व्यवसाय — व्यापार, निवासी फ्लैट नं. 7, लेक व्यू अपार्टमेंट्स, औंध, पुणे – 411007 (जिसे इसमें आगे <b>“क्रेता”</b> कहा गया है, और जिस अभिव्यक्ति में, जब तक संदर्भ से विपरीत न हो, उसके उत्तराधिकारी, विधिक प्रतिनिधि, निष्पादक, प्रशासक एवं समनुदेशिती सम्मिलित माने जाएँगे) — <b>द्वितीय पक्ष</b>", None),
    ],
    recitals_title="जबकि:",
    recitals=[
        "विक्रेता “साई रेसिडेंसी” नामक इमारत की पाँचवीं मंज़िल पर स्थित फ्लैट नं. 502 का पूर्ण स्वामी है, जो सर्वे नं. 45/2, ग्राम हडपसर, तालुका हवेली, ज़िला पुणे की भूमि पर निर्मित है तथा जिसका निर्मित क्षेत्रफल 1,200 वर्ग फीट है और जिसका विस्तृत वर्णन नीचे अनुसूची में किया गया है (जिसे आगे “अनुसूचित संपत्ति” कहा गया है)। विक्रेता ने इसे दिनांक 15-06-2015 के पंजीकृत विक्रय विलेख द्वारा प्राप्त किया है और राजस्व अभिलेखों में उसका नाम दर्ज है।",
        "विक्रेता ने अनुसूचित संपत्ति को सभी भारों से मुक्त रूप में कुल प्रतिफल रु. 85,00,000/- (अक्षरे: पचासी लाख रुपये मात्र) में बेचने तथा क्रेता ने दिनांक 10-01-2025 के बिक्री अनुबंध के अंतर्गत उसे खरीदने की सहमति दी है।",
    ],
    witness_title="अतः यह विलेख निम्नानुसार साक्ष्य देता है:",
    clauses=[
        ("प्रतिफल।", "उक्त संपत्ति के विक्रय का कुल प्रतिफल रु. 85,00,000/- (अक्षरे: पचासी लाख रुपये मात्र) तय हुआ है, जिसमें से रु. 8,50,000/- बिक्री अनुबंध के समय अग्रिम राशि के रूप में तथा शेष रु. 76,50,000/- इस विलेख के निष्पादन से पूर्व आरटीजीएस द्वारा विक्रेता को प्राप्त हो चुके हैं, जिसकी विक्रेता एतद्द्वारा पावती देता है।"),
        ("अंतरण।", "विक्रेता एतद्द्वारा अनुसूचित संपत्ति को उसके समस्त अधिकारों, स्वामित्व, हित, सुखाधिकारों एवं उपांगों सहित क्रेता को सदा के लिए पूर्ण रूप से बेचता, हस्तांतरित एवं अंतरित करता है।"),
        ("स्वामित्व का आश्वासन।", "विक्रेता घोषणा करता है तथा आश्वासन देता है कि अनुसूचित संपत्ति पर उसका स्पष्ट एवं विपणन योग्य स्वामित्व है तथा संपत्ति किसी भी बंधक, भार, धारणाधिकार, लंबित मुकदमे, कुर्की, अधिग्रहण अथवा अन्य बोझ से मुक्त है।"),
        ("कब्ज़ा।", "विक्रेता ने इस विलेख की तिथि को अनुसूचित संपत्ति का रिक्त एवं शांतिपूर्ण कब्ज़ा क्रेता को सौंप दिया है।"),
        ("क्षतिपूर्ति।", "यदि विक्रेता के स्वामित्व में किसी दोष अथवा इस विलेख में दिए गए आश्वासनों के उल्लंघन के कारण क्रेता को कोई हानि होती है, तो विक्रेता उसकी क्षतिपूर्ति करेगा।"),
        ("कर एवं देय राशियाँ।", "कब्ज़ा सौंपने की तिथि तक संपत्ति कर, सोसायटी शुल्क तथा अन्य देय राशियाँ विक्रेता वहन करेगा तथा उसके पश्चात् क्रेता वहन करेगा।"),
        ("आगे का आश्वासन।", "क्रेता के अनुरोध एवं व्यय पर विक्रेता स्वामित्व को पूर्णतः प्रभावी बनाने हेतु आवश्यक अन्य दस्तावेज़ निष्पादित करेगा तथा राजस्व एवं सोसायटी अभिलेखों में क्रेता का नाम दर्ज कराने (नामांतरण) में सहयोग करेगा।"),
        ("स्टाम्प शुल्क एवं पंजीकरण।", "इस विलेख पर देय स्टाम्प शुल्क ई-स्टाम्प द्वारा चुकाया जा चुका है तथा पंजीकरण शुल्क क्रेता वहन करेगा। यह विलेख उप-पंजीयक, हवेली, पुणे के समक्ष पंजीकरण हेतु प्रस्तुत किया जा रहा है।"),
        ("स्वामित्व दस्तावेज़।", "विक्रेता ने अनुसूचित संपत्ति से संबंधित सभी मूल स्वामित्व दस्तावेज़ क्रेता को सौंप दिए हैं।"),
        ("क्षेत्राधिकार।", "इस विलेख से उत्पन्न किसी भी विवाद के लिए पुणे के न्यायालयों का क्षेत्राधिकार होगा।"),
    ],
    schedule_title="संपत्ति की अनुसूची",
    schedule=["फ्लैट नं. 502, पाँचवीं मंज़िल, “साई रेसिडेंसी”, सर्वे नं. 45/2 की भूमि पर निर्मित, ग्राम हडपसर, तालुका हवेली, ज़िला पुणे, निर्मित क्षेत्रफल 1,200 वर्ग फीट।",
              "सीमाएँ: पूर्व — आंतरिक सड़क; पश्चिम — इमारत बी; उत्तर — खुली जगह; दक्षिण — साई रेसिडेंसी, ब्लॉक ए।"],
    closing="इसके साक्ष्य में विक्रेता एवं क्रेता ने उपरोक्त प्रारंभ में लिखी तिथि को निम्नलिखित साक्षियों की उपस्थिति में इस विलेख पर हस्ताक्षर किए।",
    sign=[("विक्रेता", "(श्री रमेश पाटिल)"), ("क्रेता", "(श्रीमती सुनीता देशमुख)")],
    wit_title="साक्षी:", wit_name="नाम", wit_addr="पता", sig_label="हस्ताक्षर",
    footer="नमूना दस्तावेज़ — काल्पनिक पक्षकार, केवल सॉफ़्टवेयर परीक्षण हेतु; यह वैधानिक दस्तावेज़ नहीं है।",
)

D["SaleDeed_Marathi"] = dict(
    lang="mr", file="SaleDeed_Marathi.pdf",
    title="खरेदीखत", subtitle="(स्थावर मिळकतीचे हस्तांतरण — सेल डीड)",
    stamp="ई-स्टॅम्प (अन्यायिक) &nbsp;|&nbsp; प्रमाणपत्र क्र.: ______________ &nbsp;|&nbsp; मुद्रांक शुल्क रु. ______________",
    intro="हे खरेदीखत आज दिनांक १२ मार्च २०२५ रोजी पुणे येथे लिहून देण्यात आले आहे",
    parties=[
        ("<b>श्री. रमेश पाटील</b>, वय ५२ वर्षे, व्यवसाय — नोकरी, राहणार फ्लॅट नं. १२, गंगा हाइट्स, कोथरूड, पुणे – ४११०३८ (यापुढे <b>‘विक्रेता’</b> असे संबोधले जाईल, ज्यामध्ये संदर्भास विरुद्ध नसल्यास त्यांचे वारस, कायदेशीर प्रतिनिधी, कार्यकारी, प्रशासक व हक्कनिर्बंधक यांचा समावेश होईल) — <b>पहिला पक्ष</b>", None),
        ("आणि", "mid"),
        ("<b>सौ. सुनीता देशमुख</b>, वय ४५ वर्षे, व्यवसाय — व्यापार, राहणार फ्लॅट नं. ७, लेक व्ह्यू अपार्टमेंट्स, औंध, पुणे – ४११००७ (यापुढे <b>‘खरेदीदार’</b> असे संबोधले जाईल, ज्यामध्ये संदर्भास विरुद्ध नसल्यास त्यांचे वारस, कायदेशीर प्रतिनिधी, कार्यकारी, प्रशासक व हक्कनिर्बंधक यांचा समावेश होईल) — <b>दुसरा पक्ष</b>", None),
    ],
    recitals_title="ज्याअर्थी:",
    recitals=[
        "पुणे जिल्ह्यातील हवेली तालुक्यातील मौजे हडपसर येथील सर्व्हे नं. ४५/२ या जमिनीवर बांधलेल्या ‘साई रेसिडेन्सी’ इमारतीतील पाचव्या मजल्यावरील फ्लॅट नं. ५०२, बांधीव क्षेत्रफळ १,२०० चौरस फूट (ज्याचे सविस्तर वर्णन खाली अनुसूचीत दिले आहे व ज्यास यापुढे ‘अनुसूचीतील मिळकत’ असे म्हटले आहे) ही विक्रेत्याच्या पूर्ण मालकीची असून तो दिनांक १५-०६-२०१५ रोजीच्या नोंदणीकृत खरेदीखताने तिचा मालक झाला आहे व महसूल अभिलेखात त्याचे नाव नोंदलेले आहे.",
        "विक्रेत्याने अनुसूचीतील मिळकत सर्व बोजांपासून मुक्त स्वरूपात एकूण मोबदला रु. ८५,००,०००/- (अक्षरी रुपये पंच्याऐंशी लाख फक्त) ला विकण्याचे व खरेदीदाराने दिनांक १०-०१-२०२५ च्या साठेखतानुसार ती विकत घेण्याचे कबूल केले आहे.",
    ],
    witness_title="त्यामुळे हे खरेदीखत पुढीलप्रमाणे साक्ष देते:",
    clauses=[
        ("मोबदला.", "सदर मिळकतीच्या विक्रीचा एकूण मोबदला रु. ८५,००,०००/- (अक्षरी रुपये पंच्याऐंशी लाख फक्त) ठरला असून, त्यापैकी रु. ८,५०,०००/- साठेखताच्या वेळी बयाणा म्हणून व उर्वरित रु. ७६,५०,०००/- हे या खरेदीखताच्या नोंदणीपूर्वी आरटीजीएसद्वारे विक्रेत्यास मिळाले असून त्याची पोहोच विक्रेता याद्वारे देत आहे."),
        ("हस्तांतरण.", "विक्रेता याद्वारे अनुसूचीतील मिळकत तिच्या सर्व हक्क, मालकी, हितसंबंध, सुविधाधिकार व अनुषंगिक बाबींसह खरेदीदारास कायमस्वरूपी व पूर्णतः विकतो, हस्तांतरित करतो व खरेदीखताने लिहून देतो."),
        ("मालकीहक्काची हमी.", "विक्रेता घोषित करतो व हमी देतो की सदर मिळकतीवर त्याचा स्पष्ट व विक्रीयोग्य मालकीहक्क आहे आणि ती कोणत्याही गहाण, बोजा, धारणाधिकार, प्रलंबित दावा, जप्ती, संपादन किंवा इतर बोजापासून मुक्त आहे."),
        ("ताबा.", "विक्रेत्याने या खरेदीखताच्या तारखेस अनुसूचीतील मिळकतीचा रिकामा व शांततापूर्ण ताबा खरेदीदारास दिला आहे."),
        ("नुकसानभरपाई.", "विक्रेत्याच्या मालकीहक्कातील दोषामुळे किंवा या खरेदीखतातील हमींचा भंग झाल्यामुळे खरेदीदारास कोणतेही नुकसान झाल्यास त्याची भरपाई विक्रेता करेल."),
        ("कर व देणी.", "ताबा देण्याच्या तारखेपर्यंतचा मिळकत कर, सोसायटी देखभाल शुल्क व इतर देणी विक्रेता भरेल आणि त्यानंतरची खरेदीदार भरेल."),
        ("पुढील हमी.", "खरेदीदाराच्या विनंतीनुसार व खर्चाने मालकी पूर्णतः प्रस्थापित करण्यासाठी आवश्यक ती अन्य कागदपत्रे विक्रेता करून देईल व महसूल तसेच सोसायटी अभिलेखात खरेदीदाराचे नाव नोंदविण्यासाठी (फेरफार) सहकार्य करेल."),
        ("मुद्रांक शुल्क व नोंदणी.", "या खरेदीखतावरील देय मुद्रांक शुल्क ई-स्टॅम्पद्वारे भरण्यात आले असून नोंदणी शुल्क खरेदीदार भरेल. हे खरेदीखत सह-दुय्यम निबंधक, हवेली, पुणे यांच्यासमोर नोंदणीसाठी सादर करण्यात येत आहे."),
        ("मूळ कागदपत्रे.", "विक्रेत्याने अनुसूचीतील मिळकतीशी संबंधित सर्व मूळ मालकी कागदपत्रे खरेदीदारास सुपूर्द केली आहेत."),
        ("कार्यक्षेत्र.", "या खरेदीखतातून उद्भवणाऱ्या कोणत्याही वादासाठी पुणे येथील न्यायालयांना कार्यक्षेत्र असेल."),
    ],
    schedule_title="मिळकतीची अनुसूची",
    schedule=["फ्लॅट नं. ५०२, पाचवा मजला, ‘साई रेसिडेन्सी’, सर्व्हे नं. ४५/२ या जमिनीवर बांधलेला, मौजे हडपसर, तालुका हवेली, जिल्हा पुणे, बांधीव क्षेत्रफळ १,२०० चौरस फूट.",
              "चतुःसीमा: पूर्वेस — अंतर्गत रस्ता; पश्चिमेस — इमारत बी; उत्तरेस — मोकळी जागा; दक्षिणेस — साई रेसिडेन्सी, ब्लॉक ए."],
    closing="याचे साक्षीदाखल विक्रेता व खरेदीदार यांनी वर नमूद तारखेस खालील साक्षीदारांसमक्ष या खरेदीखतावर सह्या केल्या आहेत.",
    sign=[("लिहून देणार (विक्रेता)", "(श्री. रमेश पाटील)"), ("लिहून घेणार (खरेदीदार)", "(सौ. सुनीता देशमुख)")],
    wit_title="साक्षीदार:", wit_name="नाव", wit_addr="पत्ता", sig_label="सही",
    footer="नमुना दस्तऐवज — काल्पनिक पक्षकार, फक्त सॉफ्टवेअर चाचणीसाठी; हा कायदेशीर दस्तऐवज नाही.",
)

# ============================ RENTAL AGREEMENT ============================
D["RentalAgreement_English"] = dict(
    lang="en", file="RentalAgreement_English.pdf",
    title="Rental Agreement", subtitle="(Residential Tenancy for 11 Months)",
    stamp="NON-JUDICIAL e-STAMP &nbsp;|&nbsp; Certificate No.: ______________ &nbsp;|&nbsp; Stamp Duty: Rs. ______________",
    intro="THIS RENTAL AGREEMENT is made and executed at Pune on this 25th day of March 2025",
    parties=[
        ("<b>Mrs. Anjali Mehta</b>, aged 48 years, residing at Flat No. 9, Orchid Park, Baner, Pune 411045 (hereinafter called <b>“the Landlord”</b>, which expression shall include her heirs, legal representatives and assigns) of the FIRST PART", None),
        ("AND", "mid"),
        ("<b>Mr. Rahul Verma</b>, aged 32 years, occupation: software engineer, presently residing at Pune (hereinafter called <b>“the Tenant”</b>, which expression shall include his heirs and legal representatives) of the SECOND PART", None),
    ],
    recitals_title="WHEREAS:",
    recitals=[
        "The Landlord is the owner of Flat No. 301, “Shree Apartments”, Baner, Pune 411045, constructed on land bearing Survey No. 112/4, admeasuring 850 sq. ft. built-up area (hereinafter called “the Premises”).",
        "The Tenant has requested the Landlord to let the Premises for residential use and the Landlord has agreed to do so on the terms and conditions set out below.",
    ],
    witness_title="NOW THIS AGREEMENT WITNESSETH AS FOLLOWS:",
    clauses=[
        ("Term.", "The tenancy shall be for a period of 11 months commencing from 01-04-2025 and ending on 28-02-2026."),
        ("Rent.", "The Tenant shall pay rent of Rs. 25,000/- per month in advance on or before the 5th day of each month by bank transfer. On renewal the rent shall be increased by 5% per annum."),
        ("Security deposit.", "The Tenant has paid Rs. 75,000/- (three months’ rent) as an interest-free refundable security deposit. The deposit shall be returned within 30 days of the Tenant handing back possession, after deducting only proven arrears of rent or damage beyond normal wear and tear."),
        ("Lock-in period.", "The first 6 months shall be a lock-in period. If the Tenant vacates the Premises during the lock-in period, the Tenant shall pay rent for the unexpired portion of the lock-in period."),
        ("Termination.", "After the lock-in period either party may terminate this Agreement by giving 30 days’ written notice. The Landlord may terminate this Agreement immediately if the Tenant fails to pay rent for two consecutive months or uses the Premises for any unlawful purpose."),
        ("Utilities and maintenance.", "The Tenant shall pay electricity, water, gas and internet charges. The society maintenance charge of Rs. 2,500/- per month shall be paid by the Tenant and the property tax shall be paid by the Landlord."),
        ("Use of premises.", "The Premises shall be used only for residential purposes. The Tenant shall not sublet the Premises or part with possession without the written consent of the Landlord."),
        ("Alterations and repairs.", "No structural alteration shall be made without the written permission of the Landlord. Minor repairs up to Rs. 1,000/- per occasion shall be carried out by the Tenant."),
        ("Inspection.", "The Landlord may inspect the Premises at reasonable hours after giving 24 hours’ prior notice to the Tenant."),
        ("Late payment.", "If rent is paid more than 7 days after the due date, the Tenant shall pay interest at 2% per month on the amount overdue."),
        ("Damage.", "The Tenant shall be responsible for any loss or damage to the Premises caused by the negligence of the Tenant or his visitors."),
        ("Stamp duty and registration.", "The stamp duty and registration charges of this Agreement shall be shared equally by the parties and this Agreement shall be registered before the Sub-Registrar under the Registration Act."),
        ("Police verification.", "The Tenant shall complete the tenant verification formalities with the local police station."),
        ("Handing back possession.", "On expiry or termination of this Agreement the Tenant shall hand back the Premises to the Landlord in the same condition, fair wear and tear excepted."),
        ("Jurisdiction.", "Any dispute arising out of this Agreement shall be subject to the jurisdiction of the courts at Pune."),
    ],
    schedule_title="SCHEDULE OF THE PREMISES",
    schedule=["Flat No. 301, “Shree Apartments”, Baner, Pune 411045, constructed on land bearing Survey No. 112/4, admeasuring 850 sq. ft. built-up area, together with one covered car parking space and the fixtures and fittings listed in the inventory annexed hereto."],
    closing="IN WITNESS WHEREOF the Landlord and the Tenant have signed this Agreement on the day, month and year first hereinabove written in the presence of the following witnesses.",
    sign=[("LANDLORD", "(Mrs. Anjali Mehta)"), ("TENANT", "(Mr. Rahul Verma)")],
    wit_title="WITNESSES:", wit_name="Name", wit_addr="Address", sig_label="Signature",
    footer="SPECIMEN DOCUMENT — fictitious parties, for software testing only; not a legal instrument.",
)

D["RentalAgreement_Hindi"] = dict(
    lang="hi", file="RentalAgreement_Hindi.pdf",
    title="किराया अनुबंध", subtitle="(आवासीय किरायेदारी — 11 माह)",
    stamp="गैर-न्यायिक ई-स्टाम्प &nbsp;|&nbsp; प्रमाणपत्र क्र.: ______________ &nbsp;|&nbsp; स्टाम्प शुल्क: रु. ______________",
    intro="यह किराया अनुबंध आज दिनांक 25 मार्च 2025 को पुणे में निष्पादित किया गया है",
    parties=[
        ("<b>श्रीमती अंजलि मेहता</b>, आयु 48 वर्ष, निवासी फ्लैट नं. 9, ऑर्किड पार्क, बाणेर, पुणे – 411045 (जिसे इसमें आगे <b>“मकान मालिक”</b> कहा गया है, जिसमें उसके उत्तराधिकारी, विधिक प्रतिनिधि एवं समनुदेशिती सम्मिलित माने जाएँगे) — <b>प्रथम पक्ष</b>", None),
        ("और", "mid"),
        ("<b>श्री राहुल वर्मा</b>, आयु 32 वर्ष, व्यवसाय — सॉफ़्टवेयर इंजीनियर, वर्तमान निवासी पुणे (जिसे इसमें आगे <b>“किरायेदार”</b> कहा गया है, जिसमें उसके उत्तराधिकारी एवं विधिक प्रतिनिधि सम्मिलित माने जाएँगे) — <b>द्वितीय पक्ष</b>", None),
    ],
    recitals_title="जबकि:",
    recitals=[
        "मकान मालिक “श्री अपार्टमेंट्स”, बाणेर, पुणे – 411045 में स्थित फ्लैट नं. 301 की स्वामी है, जो सर्वे नं. 112/4 की भूमि पर निर्मित है तथा जिसका निर्मित क्षेत्रफल 850 वर्ग फीट है (जिसे आगे “परिसर” कहा गया है)।",
        "किरायेदार ने मकान मालिक से परिसर को आवासीय उपयोग हेतु किराये पर देने का अनुरोध किया है तथा मकान मालिक ने नीचे लिखी शर्तों पर इसकी सहमति दी है।",
    ],
    witness_title="अतः यह अनुबंध निम्नानुसार साक्ष्य देता है:",
    clauses=[
        ("अवधि।", "यह किरायेदारी दिनांक 01-04-2025 से प्रारंभ होकर 11 माह की अवधि के लिए, अर्थात् दिनांक 28-02-2026 तक रहेगी।"),
        ("किराया।", "किरायेदार प्रतिमाह रु. 25,000/- किराया प्रत्येक माह की 5 तारीख तक अग्रिम रूप से बैंक हस्तांतरण द्वारा देगा। नवीनीकरण पर किराये में 5% वार्षिक वृद्धि होगी।"),
        ("सुरक्षा जमा।", "किरायेदार ने रु. 75,000/- (तीन माह का किराया) ब्याज-रहित वापसी योग्य सुरक्षा जमा के रूप में दिया है। किरायेदार द्वारा कब्ज़ा लौटाने के 30 दिनों के भीतर, केवल सिद्ध बकाया किराये अथवा सामान्य घिसावट से अधिक क्षति की कटौती के बाद, यह राशि लौटा दी जाएगी।"),
        ("लॉक-इन अवधि।", "प्रथम 6 माह लॉक-इन अवधि होगी। यदि किरायेदार लॉक-इन अवधि में परिसर खाली करता है तो उसे लॉक-इन की शेष अवधि का किराया देना होगा।"),
        ("समाप्ति।", "लॉक-इन अवधि के बाद कोई भी पक्ष 30 दिन की लिखित सूचना देकर यह अनुबंध समाप्त कर सकता है। लगातार दो माह किराया न चुकाने अथवा परिसर का अवैध उपयोग करने की स्थिति में मकान मालिक अनुबंध तत्काल समाप्त कर सकता है।"),
        ("बिजली, पानी एवं रखरखाव।", "बिजली, पानी, गैस और इंटरनेट के शुल्क किरायेदार देगा। सोसायटी रखरखाव शुल्क रु. 2,500/- प्रतिमाह किरायेदार देगा तथा संपत्ति कर मकान मालिक देगी।"),
        ("परिसर का उपयोग।", "परिसर का उपयोग केवल आवासीय प्रयोजन के लिए किया जाएगा। मकान मालिक की लिखित सहमति के बिना किरायेदार परिसर को उप-किराये पर नहीं देगा और न ही कब्ज़ा हस्तांतरित करेगा।"),
        ("परिवर्तन एवं मरम्मत।", "मकान मालिक की लिखित अनुमति के बिना कोई संरचनात्मक परिवर्तन नहीं किया जाएगा। प्रति अवसर रु. 1,000/- तक की छोटी मरम्मत किरायेदार कराएगा।"),
        ("निरीक्षण।", "मकान मालिक किरायेदार को 24 घंटे की पूर्व सूचना देकर उचित समय पर परिसर का निरीक्षण कर सकती है।"),
        ("विलंब से भुगतान।", "यदि किराया देय तिथि के 7 दिन बाद चुकाया जाता है तो किरायेदार को बकाया राशि पर 2% प्रति माह की दर से ब्याज देना होगा।"),
        ("क्षति।", "किरायेदार अथवा उसके आगंतुकों की लापरवाही से परिसर को हुई किसी भी हानि अथवा क्षति के लिए किरायेदार उत्तरदायी होगा।"),
        ("स्टाम्प शुल्क एवं पंजीकरण।", "इस अनुबंध का स्टाम्प शुल्क तथा पंजीकरण शुल्क दोनों पक्ष बराबर वहन करेंगे और यह अनुबंध पंजीकरण अधिनियम के अंतर्गत उप-पंजीयक के समक्ष पंजीकृत किया जाएगा।"),
        ("पुलिस सत्यापन।", "किरायेदार स्थानीय पुलिस थाने में किरायेदार सत्यापन की औपचारिकताएँ पूर्ण करेगा।"),
        ("कब्ज़ा वापसी।", "अनुबंध की अवधि समाप्त होने अथवा समाप्त किए जाने पर किरायेदार सामान्य घिसावट को छोड़कर परिसर उसी स्थिति में मकान मालिक को लौटाएगा।"),
        ("क्षेत्राधिकार।", "इस अनुबंध से उत्पन्न किसी भी विवाद के लिए पुणे के न्यायालयों का क्षेत्राधिकार होगा।"),
    ],
    schedule_title="परिसर की अनुसूची",
    schedule=["फ्लैट नं. 301, “श्री अपार्टमेंट्स”, बाणेर, पुणे – 411045, सर्वे नं. 112/4 की भूमि पर निर्मित, निर्मित क्षेत्रफल 850 वर्ग फीट, एक आच्छादित कार पार्किंग स्थान तथा संलग्न सूची में उल्लिखित फिक्स्चर एवं फिटिंग्स सहित।"],
    closing="इसके साक्ष्य में मकान मालिक एवं किरायेदार ने उपरोक्त प्रारंभ में लिखी तिथि को निम्नलिखित साक्षियों की उपस्थिति में इस अनुबंध पर हस्ताक्षर किए।",
    sign=[("मकान मालिक", "(श्रीमती अंजलि मेहता)"), ("किरायेदार", "(श्री राहुल वर्मा)")],
    wit_title="साक्षी:", wit_name="नाम", wit_addr="पता", sig_label="हस्ताक्षर",
    footer="नमूना दस्तावेज़ — काल्पनिक पक्षकार, केवल सॉफ़्टवेयर परीक्षण हेतु; यह वैधानिक दस्तावेज़ नहीं है।",
)

D["RentalAgreement_Marathi"] = dict(
    lang="mr", file="RentalAgreement_Marathi.pdf",
    title="भाडेकरार", subtitle="(निवासी भाडेपट्टा — ११ महिने)",
    stamp="ई-स्टॅम्प (अन्यायिक) &nbsp;|&nbsp; प्रमाणपत्र क्र.: ______________ &nbsp;|&nbsp; मुद्रांक शुल्क रु. ______________",
    intro="हा भाडेकरार आज दिनांक २५ मार्च २०२५ रोजी पुणे येथे करण्यात आला आहे",
    parties=[
        ("<b>सौ. अंजली मेहता</b>, वय ४८ वर्षे, राहणार फ्लॅट नं. ९, ऑर्किड पार्क, बाणेर, पुणे – ४११०४५ (यापुढे <b>‘घरमालक’</b> असे संबोधले जाईल, ज्यामध्ये त्यांचे वारस, कायदेशीर प्रतिनिधी व हक्कनिर्बंधक यांचा समावेश होईल) — <b>पहिला पक्ष</b>", None),
        ("आणि", "mid"),
        ("<b>श्री. राहुल वर्मा</b>, वय ३२ वर्षे, व्यवसाय — सॉफ्टवेअर इंजिनिअर, सध्या राहणार पुणे (यापुढे <b>‘भाडेकरू’</b> असे संबोधले जाईल, ज्यामध्ये त्यांचे वारस व कायदेशीर प्रतिनिधी यांचा समावेश होईल) — <b>दुसरा पक्ष</b>", None),
    ],
    recitals_title="ज्याअर्थी:",
    recitals=[
        "घरमालक ह्या ‘श्री अपार्टमेंट्स’, बाणेर, पुणे – ४११०४५ येथील फ्लॅट नं. ३०१ च्या मालक असून तो सर्व्हे नं. ११२/४ या जमिनीवर बांधलेला आहे व त्याचे बांधीव क्षेत्रफळ ८५० चौरस फूट आहे (यापुढे ‘सदर मिळकत’ असे म्हटले आहे).",
        "भाडेकरूने सदर मिळकत निवासी वापरासाठी भाड्याने देण्याची विनंती घरमालकास केली असून घरमालकाने खालील अटींवर ती मान्य केली आहे.",
    ],
    witness_title="त्यामुळे हा करार पुढीलप्रमाणे साक्ष देतो:",
    clauses=[
        ("कालावधी.", "हा भाडेपट्टा दिनांक ०१-०४-२०२५ पासून ११ महिन्यांसाठी, म्हणजेच दिनांक २८-०२-२०२६ पर्यंत राहील."),
        ("भाडे.", "भाडेकरू दरमहा रु. २५,०००/- भाडे प्रत्येक महिन्याच्या ५ तारखेपर्यंत अग्रिम स्वरूपात बँक हस्तांतरणाद्वारे देईल. नूतनीकरणाच्या वेळी भाड्यात वार्षिक ५% वाढ होईल."),
        ("अनामत रक्कम.", "भाडेकरूने रु. ७५,०००/- (तीन महिन्यांचे भाडे) बिनव्याजी परतावा योग्य अनामत रक्कम म्हणून दिली आहे. भाडेकरूने ताबा परत केल्यानंतर ३० दिवसांच्या आत, केवळ सिद्ध झालेली थकबाकी किंवा सामान्य झीज वगळता झालेल्या नुकसानीची वजावट करून ही रक्कम परत केली जाईल."),
        ("लॉक-इन कालावधी.", "पहिले ६ महिने लॉक-इन कालावधी राहील. लॉक-इन कालावधीत भाडेकरूने मिळकत सोडल्यास त्याला उर्वरित लॉक-इन कालावधीचे भाडे द्यावे लागेल."),
        ("समाप्ती.", "लॉक-इन कालावधीनंतर कोणताही पक्ष ३० दिवसांची लेखी नोटीस देऊन हा करार संपुष्टात आणू शकेल. सलग दोन महिने भाडे न दिल्यास किंवा मिळकतीचा बेकायदेशीर वापर केल्यास घरमालक हा करार तात्काळ रद्द करू शकेल."),
        ("वीज, पाणी व देखभाल.", "वीज, पाणी, गॅस व इंटरनेट शुल्क भाडेकरू भरेल. सोसायटी देखभाल शुल्क रु. २,५००/- दरमहा भाडेकरू भरेल व मिळकत कर घरमालक भरेल."),
        ("मिळकतीचा वापर.", "मिळकतीचा वापर फक्त निवासी कारणासाठी केला जाईल. घरमालकाच्या लेखी संमतीशिवाय भाडेकरू मिळकत उपभाड्याने देणार नाही किंवा ताबा हस्तांतरित करणार नाही."),
        ("बदल व दुरुस्ती.", "घरमालकाच्या लेखी परवानगीशिवाय कोणताही संरचनात्मक बदल केला जाणार नाही. प्रत्येक प्रसंगी रु. १,०००/- पर्यंतची किरकोळ दुरुस्ती भाडेकरू करेल."),
        ("पाहणी.", "घरमालक भाडेकरूला २४ तास आधी सूचना देऊन योग्य वेळी मिळकतीची पाहणी करू शकेल."),
        ("विलंबाने भरणा.", "भाडे देय तारखेनंतर ७ दिवसांनी भरल्यास थकीत रकमेवर भाडेकरूला दरमहा २% दराने व्याज द्यावे लागेल."),
        ("नुकसान.", "भाडेकरू किंवा त्याच्या पाहुण्यांच्या निष्काळजीपणामुळे मिळकतीचे झालेल्या कोणत्याही नुकसानास भाडेकरू जबाबदार राहील."),
        ("मुद्रांक शुल्क व नोंदणी.", "या करारावरील मुद्रांक शुल्क व नोंदणी शुल्क दोन्ही पक्ष निम्मे निम्मे भरतील आणि हा करार नोंदणी अधिनियमानुसार दुय्यम निबंधकांसमोर नोंदविण्यात येईल."),
        ("पोलीस पडताळणी.", "भाडेकरू स्थानिक पोलीस ठाण्यात भाडेकरू पडताळणीची औपचारिकता पूर्ण करेल."),
        ("ताबा परत करणे.", "करार संपल्यावर किंवा संपुष्टात आणल्यावर भाडेकरू सामान्य झीज वगळता मिळकत त्याच स्थितीत घरमालकास परत करेल."),
        ("कार्यक्षेत्र.", "या कराराशी संबंधित कोणत्याही वादासाठी पुणे येथील न्यायालयांना कार्यक्षेत्र असेल."),
    ],
    schedule_title="मिळकतीची अनुसूची",
    schedule=["फ्लॅट नं. ३०१, ‘श्री अपार्टमेंट्स’, बाणेर, पुणे – ४११०४५, सर्व्हे नं. ११२/४ या जमिनीवर बांधलेला, बांधीव क्षेत्रफळ ८५० चौरस फूट, एक आच्छादित कार पार्किंग जागा तसेच संलग्न यादीत नमूद फिक्स्चर व फिटिंग्जसह."],
    closing="याचे साक्षीदाखल घरमालक व भाडेकरू यांनी वर नमूद तारखेस खालील साक्षीदारांसमक्ष या करारावर सह्या केल्या आहेत.",
    sign=[("घरमालक", "(सौ. अंजली मेहता)"), ("भाडेकरू", "(श्री. राहुल वर्मा)")],
    wit_title="साक्षीदार:", wit_name="नाव", wit_addr="पत्ता", sig_label="सही",
    footer="नमुना दस्तऐवज — काल्पनिक पक्षकार, फक्त सॉफ्टवेअर चाचणीसाठी; हा कायदेशीर दस्तऐवज नाही.",
)


def render(d):
    parts = [f"<html lang='{d['lang']}'><head><meta charset='utf-8'><style>{CSS}</style></head><body><div class='page'>"]
    parts.append(f"<div class='stamp'>{d['stamp']}</div>")
    parts.append(f"<h1>{e(d['title'])}</h1><div class='sub'>{e(d['subtitle'])}</div>")
    parts.append(f"<p><b>{e(d['intro'])}</b></p>")
    parts.append("<p class='mid'>—— " + ("BETWEEN" if d["lang"] == "en" else "मध्य" if d["lang"] == "hi" else "दरम्यान") + " ——</p>")
    for html, tag in d["parties"]:
        parts.append(f"<p class='mid'>{html}</p>" if tag == "mid" else f"<p class='party'>{html}</p>")
    parts.append(f"<h2>{e(d['recitals_title'])}</h2><ol class='rec'>" + "".join(f"<li>{e(r)}</li>" for r in d["recitals"]) + "</ol>")
    parts.append(f"<h2>{e(d['witness_title'])}</h2><ol class='cl'>" + "".join(f"<li><b>{e(h)}</b> {e(t)}</li>" for h, t in d["clauses"]) + "</ol>")
    parts.append(f"<h2>{e(d['schedule_title'])}</h2><div class='sched'>" + "".join(f"<div>{e(s)}</div>" for s in d["schedule"]) + "</div>")
    parts.append(f"<p>{e(d['closing'])}</p>")
    parts.append("<div class='sig'>" + "".join(f"<div><div class='line'><b>{e(a)}</b><br>{e(b)}</div></div>" for a, b in d["sign"]) + "</div>")
    parts.append(f"<div class='wit'><b>{e(d['wit_title'])}</b><table><tr>" + "".join(
        f"<td>{i}. {e(d['wit_name'])}: ____________________<br>{e(d['wit_addr'])}: ____________________<br>{e(d['sig_label'])}: ____________________</td>" for i in (1, 2)) + "</tr></table></div>")
    parts.append("</div></body></html>")
    return "".join(parts)


def to_text(d):
    import re
    strip = lambda h: re.sub(r"<[^>]+>", "", h).replace("&nbsp;", " ")
    L = [d["title"].upper() if d["lang"] == "en" else d["title"], d["subtitle"], strip(d["stamp"]), "", d["intro"], ""]
    for html, tag in d["parties"]:
        L += [strip(html), ""]
    L += [d["recitals_title"]]
    L += [f"{chr(65 + i)}. {r}" for i, r in enumerate(d["recitals"])]
    L += ["", d["witness_title"], ""]
    for i, (h, t) in enumerate(d["clauses"], 1):
        L += [f"{i}. {h} {t}", ""]
    L += [d["schedule_title"]] + d["schedule"] + ["", d["closing"], ""]
    L += ["        ".join(f"{a} {b}" for a, b in d["sign"]), "", d["wit_title"],
          f"1. {d['wit_name']}: ____________  {d['wit_addr']}: ____________  {d['sig_label']}: ________",
          f"2. {d['wit_name']}: ____________  {d['wit_addr']}: ____________  {d['sig_label']}: ________", "", d["footer"]]
    return "\n".join(L)


def main():
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for key, d in D.items():
            pg = b.new_page()
            pg.set_content(render(d))
            footer = ("<div style=\"width:100%;font-size:8pt;color:#555;display:flex;justify-content:space-between;padding:0 22mm;font-family:'FreeSerif','Liberation Serif',serif\">"
                      f"<span>{d['footer']}</span><span><span class='pageNumber'></span>/<span class='totalPages'></span></span></div>")
            pg.pdf(path=str(OUT / d["file"]), format="A4", margin={"top": "20mm", "bottom": "20mm", "left": "22mm", "right": "22mm"},
                   display_header_footer=True, header_template="<div></div>", footer_template=footer, print_background=True)
            pg.close()
            (OUT / d["file"].replace(".pdf", ".txt")).write_text(to_text(d), encoding="utf-8")
            print("wrote", d["file"])
        b.close()


if __name__ == "__main__":
    main()
