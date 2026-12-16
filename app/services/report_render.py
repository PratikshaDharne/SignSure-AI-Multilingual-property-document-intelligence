"""Render the final report as a self-contained HTML file (all languages,
print-to-PDF friendly) and as a PDF (English; reportlab cannot shape
Devanagari, so Hindi/Marathi use the HTML download)."""
import io
from html import escape as e

LABELS = {
    "en": {"verification": "Ownership verification", "risks": "Risk analysis", "docs": "Documents", "missing": "Missing documents",
           "next": "Recommended next steps", "refs": "Legal references", "clauses": "Clause-by-clause explanation",
           "consistency": "Cross-document comparison", "original": "Original", "simple": "In simple words", "generated": "Generated"},
    "hi": {"verification": "स्वामित्व सत्यापन", "risks": "जोखिम विश्लेषण", "docs": "दस्तावेज़", "missing": "अनुपलब्ध दस्तावेज़",
           "next": "सुझाए गए अगले कदम", "refs": "क़ानूनी संदर्भ", "clauses": "खंड-दर-खंड स्पष्टीकरण",
           "consistency": "दस्तावेज़ों की तुलना", "original": "मूल पाठ", "simple": "सरल शब्दों में", "generated": "तैयार किया गया"},
    "mr": {"verification": "मालकी पडताळणी", "risks": "जोखीम विश्लेषण", "docs": "दस्तऐवज", "missing": "अनुपलब्ध दस्तऐवज",
           "next": "सुचवलेली पुढील पावले", "refs": "कायदेशीर संदर्भ", "clauses": "कलम-दर-कलम स्पष्टीकरण",
           "consistency": "दस्तऐवजांची तुलना", "original": "मूळ मजकूर", "simple": "सोप्या शब्दांत", "generated": "तयार केले"},
}


ST = {
    "en": {"verified": "Verified", "consistent": "Consistent", "mismatch": "Mismatch", "insufficient": "Insufficient evidence", "not_checked": "Not checked", "review": "Needs review"},
    "hi": {"verified": "सत्यापित", "consistent": "सुसंगत", "mismatch": "बेमेल", "insufficient": "अपर्याप्त प्रमाण", "not_checked": "जाँच नहीं हुई", "review": "समीक्षा आवश्यक"},
    "mr": {"verified": "पडताळले", "consistent": "सुसंगत", "mismatch": "विसंगत", "insufficient": "अपुरे पुरावे", "not_checked": "तपासले नाही", "review": "तपासणी आवश्यक"},
}


CH = {"en": {"title": "Charges & prices mentioned", "cols": ["Document", "Charge", "Amount", "How often", "When it applies", "Clause"]},
      "hi": {"title": "उल्लिखित शुल्क और कीमतें", "cols": ["दस्तावेज़", "शुल्क", "राशि", "कितनी बार", "कब लागू होगा", "खंड"]},
      "mr": {"title": "नमूद केलेले शुल्क आणि किमती", "cols": ["कागदपत्र", "शुल्क", "रक्कम", "किती वेळा", "केव्हा लागू", "कलम"]}}


def to_html(rep: dict) -> str:
    lang = rep.get("language", "en")
    t = LABELS[lang]
    col = {"low": "#1a7f4b", "medium": "#b7791f", "high": "#c0392b"}.get(rep["overall_risk"], "#333")
    o = [f"<!doctype html><html lang='{lang}'><head><meta charset='utf-8'><title>{e(rep['title'])}</title><style>"
         "body{font:15px/1.55 system-ui,'Noto Sans','Noto Sans Devanagari',sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1b2430}"
         "h1{margin:0}h2{border-bottom:2px solid #e3e8ef;padding-bottom:.3rem;margin-top:2rem}"
         ".pill{display:inline-block;padding:.15rem .6rem;border-radius:99px;color:#fff;font-weight:600;font-size:.85rem}"
         ".card{border:1px solid #e3e8ef;border-radius:10px;padding:.8rem 1rem;margin:.6rem 0}"
         ".orig{color:#5b6675;font-size:.9rem}.warn{color:#c0392b}.ok{color:#1a7f4b}.muted{color:#5b6675;font-size:.85rem}"
         "@media print{body{margin:0}}</style></head><body>",
         f"<h1>{e(rep['title'])}</h1><p class='muted'>{t['generated']}: {e(rep['generated_at'])}</p>",
         f"<p><span class='pill' style='background:{col}'>{e(rep['overall_risk_label'])}</span> {e(rep['summary'])}</p>",
         f"<p class='muted'>{e(rep['disclaimer'])}</p>"]
    o.append(f"<h2>{t['next']}</h2><ol>" + "".join(f"<li>{e(s)}</li>" for s in rep["next_steps"]) + "</ol>")
    v = rep["verification"]
    o.append(f"<h2>{t['verification']}</h2><p class='muted'>{e(v['note'])}</p>")
    for c in v["checks"]:
        cls = "ok" if c["status"] in ("verified", "consistent") else "warn" if c["status"] == "mismatch" else ""
        o.append(f"<div class='card'><b>{e(c['title'])}</b> — <span class='{cls}'>{e(ST[lang].get(c['status'], c['status']))}</span><br>{e(c['detail'])}</div>")
    if rep.get("charges"):
        h = CH[lang]
        o.append(f"<h2>{h['title']}</h2><table style='border-collapse:collapse;width:100%;font-size:.9rem'><tr>" + "".join(
            f"<th style='text-align:left;border-bottom:2px solid #e3e8ef;padding:4px'>{e(x)}</th>" for x in h["cols"]) + "</tr>")
        for c in rep["charges"]:
            cells = [c["doc"], c["type_label"], c["amount"], c["frequency"], c["condition"], c["clause"]]
            o.append("<tr>" + "".join(f"<td style='border-bottom:1px solid #eef1f5;padding:4px;vertical-align:top'>{e(x)}</td>" for x in cells) + "</tr>")
        o.append("</table>")
    cons = rep["consistency"]
    o.append(f"<h2>{t['consistency']}</h2><p>{e(cons['summary'])}</p>")
    for f in cons["findings"]:
        o.append(f"<div class='card'><b>{e(f['field'])}</b> ({e(' / '.join(f['documents']))}) — {e(ST[lang].get(f['status'], f['status']))}<br>{e(f['detail'])}</div>")
    if rep["missing_documents"]:
        o.append(f"<h2>{t['missing']}</h2><ul>" + "".join(f"<li>{e(m['label'])}</li>" for m in rep["missing_documents"]) + "</ul>")
    for d in rep["documents"]:
        o.append(f"<h2>{t['docs']}: {e(d['filename'])}</h2><p><b>{e(d['label'])}</b> ({d['confidence']:.0%})</p>")
        r = d["risk"]
        o.append(f"<h3>{t['risks']} — {e(r['overall'])}</h3><p class='muted'>{e(rep['risk_disclaimer'])}</p>")
        for f in r["flagged_clauses"]:
            o.append(f"<div class='card'><b class='warn'>{e(f['title'])}</b> [{e(f['severity'])}] — {e(f['label'])}<br>{e(f['why'])}<br>"
                     f"<span class='orig'>“{e(f['clause_text'][:300])}”</span><br><i>{e(f['suggestion'])}</i></div>")
        for m in r["missing_obligations"] + r["contradictions"]:
            o.append(f"<div class='card'><b>{e(m['title'])}</b><br>{e(m['why'])}</div>")
        o.append(f"<h3>{t['clauses']}</h3>")
        for x in d["explanations"]:
            wo = f"<br><span class='warn'>{e(x['watch_out'])}</span>" if x.get("watch_out") else ""
            o.append(f"<div class='card'><div class='orig'>{t['original']}: {e(x['original'][:400])}</div><div><b>{t['simple']}:</b> {e(x['simple'])}{wo}</div></div>")
    if rep["legal_references"]:
        o.append(f"<h2>{t['refs']}</h2>")
        for h in rep["legal_references"]:
            o.append(f"<div class='card'><b>{e(h['title'])}</b> — {e(h['law'])} {e(h['section'])}<br>{e(h['text'])}</div>")
    o.append("</body></html>")
    return "".join(o)


def to_pdf(rep: dict) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    ss = getSampleStyleSheet()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=rep["title"], leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    S = []

    def P(txt, st="BodyText"):
        S.append(Paragraph(e(str(txt)), ss[st]))

    P(rep["title"], "Title")
    P(f"Overall screening risk: {rep['overall_risk_label']}  |  Generated: {rep['generated_at']}")
    P(rep["summary"])
    P(rep["disclaimer"], "Italic")
    S.append(Spacer(1, 8))
    P("Recommended next steps", "Heading2")
    for i, s in enumerate(rep["next_steps"], 1):
        P(f"{i}. {s}")
    P("Ownership verification", "Heading2")
    P(rep["verification"]["note"], "Italic")
    for c in rep["verification"]["checks"]:
        P(f"[{c['status'].upper()}] {c['title']}: {c['detail']}")
    if rep.get("charges"):
        P("Charges & prices mentioned", "Heading2")
        for c in rep["charges"]:
            P(f"{c['type_label']}: {c['amount']} {c['frequency']} - {c['condition']} ({c['doc']})")
    P("Cross-document comparison", "Heading2")
    P(rep["consistency"]["summary"])
    for f in rep["consistency"]["findings"]:
        P(f"[{f['status'].upper()}] {f['field']}: {f['detail']}")
    for m in rep["missing_documents"]:
        P(f"Missing: {m['label']}")
    for d in rep["documents"]:
        P(f"{d['filename']} - {d['label']} ({d['confidence']:.0%})", "Heading2")
        P(f"Risk level: {d['risk']['overall']}")
        for f in d["risk"]["flagged_clauses"]:
            P(f"[{f['severity'].upper()}] {f['title']}: {f['why']} Suggestion: {f['suggestion']}")
        for m in d["risk"]["missing_obligations"] + d["risk"]["contradictions"]:
            P(f"{m['title']}: {m['why']}")
        P("Clause-by-clause explanation", "Heading3")
        for x in d["explanations"]:
            P(f"{x['clause_id']}. {x['simple']}")
            P(x["original"][:300], "Italic")
    P("Legal references", "Heading2")
    for h in rep["legal_references"]:
        P(f"{h['title']} ({h['law']} {h['section']}): {h['text']}")
    P(rep["risk_disclaimer"], "Italic")
    doc.build(S)
    return buf.getvalue()
