"""Module 7 - Agentic transaction intelligence.

Six specialised agents run in a FIXED workflow (no free-form planning) and may
only act through a registry of controlled tools. Every tool call is recorded
in a trace that ships with the report. Agents produce evidence and indicators;
they never issue legal decisions.
"""
import time
from datetime import datetime, timezone

from . import charges, classifier, clauses as clause_svc, consistency, rag, risk, translator, verification
from .ocr import qr_codes_from_file


class ToolRegistry:
    def __init__(self):
        self._tools, self.trace = {}, []

    def register(self, name, fn, doc=""):
        self._tools[name] = (fn, doc)

    def call(self, agent, name, **kw):
        if name not in self._tools:
            raise PermissionError(f"Tool '{name}' is not permitted")
        t0 = time.time()
        try:
            res = self._tools[name][0](**kw)
            ok = True
            return res
        except Exception as e:
            ok = False
            raise
        finally:
            self.trace.append({"agent": agent, "tool": name, "ok": ok, "ms": int((time.time() - t0) * 1000)})


def build_registry():
    r = ToolRegistry()
    r.register("classify_document", classifier.classify, "Classify document type")
    r.register("extract_entities", clause_svc.extract_entities, "NER / identifiers")
    r.register("analyse_clauses", clause_svc.analyse_clauses, "Segment + categorise clauses")
    r.register("explain_clauses", translator.explain_clauses, "Plain-language explanation")
    r.register("analyse_risks", risk.analyse_risks, "Risk screening")
    r.register("verify_property", verification.verify, "Ownership / identifier verification")
    r.register("compare_documents", consistency.analyse, "Cross-document consistency")
    r.register("retrieve_legal_context", rag.context_for, "RAG retrieval")
    r.register("read_qr", qr_codes_from_file, "QR decode (no network)")
    return r


class DocumentAgent:
    name = "Document Agent"

    def run(self, tools, state):
        for d in state["docs"]:
            c = tools.call(self.name, "classify_document", text=d["text"])
            d.update(doc_type=c["type"], label=c["label"], confidence=c["confidence"], scores=c["scores"])
            d["entities"] = tools.call(self.name, "extract_entities", text=d["text"])
            if d.get("path"):
                qr = tools.call(self.name, "read_qr", path=d["path"])
                if qr:
                    state["qr"][d["filename"]] = qr


class ClauseAgent:
    name = "Clause Agent"

    def run(self, tools, state):
        for d in state["docs"]:
            d["clauses"] = tools.call(self.name, "analyse_clauses", text=d["text"])


class RiskAgent:
    name = "Risk Agent"

    def run(self, tools, state):
        for d in state["docs"]:
            d["risk"] = tools.call(self.name, "analyse_risks", doc_type=d["doc_type"], clauses=d["clauses"], entities=d["entities"])
            d["explanations"] = tools.call(self.name, "explain_clauses", clauses=d["clauses"],
                                           risks=d["risk"]["flagged_clauses"], lang=state["lang"])


class VerificationAgent:
    name = "Verification Agent"

    def run(self, tools, state):
        state["verification"] = tools.call(self.name, "verify_property", docs=state["docs"], qr_by_doc=state["qr"])


class ConsistencyAgent:
    name = "Consistency Agent"

    def run(self, tools, state):
        state["consistency"] = tools.call(self.name, "compare_documents", docs=state["docs"])
        state["legal_refs"] = tools.call(self.name, "retrieve_legal_context",
                                         doc_types=[d["doc_type"] for d in state["docs"]], state=state.get("state"))


L = {
    "en": {"title": "Property Intelligence Report", "risk": {"low": "Low", "medium": "Medium", "high": "High"},
           "summary": "{n} document(s) analysed. Overall screening risk: {risk}. {flags} flagged clause(s), {mis} cross-document discrepancy(ies). Verification status: {ver}.",
           "ver": {"verified": "Verified against official records", "consistent_unverified": "Documents consistent, not verified against official records",
                   "discrepancies_found": "Discrepancies found", "insufficient_evidence": "Insufficient evidence"},
           "steps": {"verify": "Verify the property on the official land-records portal / Sub-Registrar office before paying.",
                     "lawyer": "Have a property lawyer review the flagged clauses before signing.",
                     "missing": "Obtain the missing documents listed in this report.",
                     "stamp": "Confirm stamp duty and registration are complete for each document.",
                     "mismatch": "Resolve the highlighted mismatches (names, survey number, area) with the seller."}},
    "hi": {"title": "संपत्ति विश्लेषण रिपोर्ट", "risk": {"low": "कम", "medium": "मध्यम", "high": "उच्च"},
           "summary": "{n} दस्तावेज़ का विश्लेषण किया गया। कुल जाँच-जोखिम: {risk}। {flags} चिह्नित खंड, {mis} दस्तावेज़ों के बीच विसंगतियाँ। सत्यापन स्थिति: {ver}।",
           "ver": {"verified": "आधिकारिक रिकॉर्ड से सत्यापित", "consistent_unverified": "दस्तावेज़ आपस में संगत हैं, आधिकारिक रिकॉर्ड से सत्यापित नहीं",
                   "discrepancies_found": "विसंगतियाँ मिलीं", "insufficient_evidence": "अपर्याप्त प्रमाण"},
           "steps": {"verify": "भुगतान से पहले आधिकारिक भू-अभिलेख पोर्टल / उप-पंजीयक कार्यालय में संपत्ति की जाँच करें।",
                     "lawyer": "हस्ताक्षर से पहले चिह्नित खंडों की किसी संपत्ति वकील से जाँच कराएँ।",
                     "missing": "इस रिपोर्ट में सूचीबद्ध अनुपलब्ध दस्तावेज़ प्राप्त करें।",
                     "stamp": "प्रत्येक दस्तावेज़ के लिए स्टांप ड्यूटी और रजिस्ट्रेशन पूरा होने की पुष्टि करें।",
                     "mismatch": "विक्रेता के साथ उजागर विसंगतियों (नाम, सर्वे नंबर, क्षेत्रफल) को सुलझाएँ।"}},
    "mr": {"title": "मालमत्ता विश्लेषण अहवाल", "risk": {"low": "कमी", "medium": "मध्यम", "high": "जास्त"},
           "summary": "{n} दस्तऐवजांचे विश्लेषण केले. एकूण तपासणी-जोखीम: {risk}. {flags} चिन्हांकित कलमे, {mis} दस्तऐवजांतील विसंगती. पडताळणी स्थिती: {ver}.",
           "ver": {"verified": "अधिकृत नोंदींशी पडताळले", "consistent_unverified": "दस्तऐवज एकमेकांशी सुसंगत, अधिकृत नोंदींशी पडताळलेले नाहीत",
                   "discrepancies_found": "विसंगती आढळल्या", "insufficient_evidence": "अपुरा पुरावा"},
           "steps": {"verify": "पैसे देण्यापूर्वी अधिकृत भूमी-अभिलेख पोर्टल / उप-निबंधक कार्यालयात मालमत्तेची पडताळणी करा.",
                     "lawyer": "सही करण्यापूर्वी चिन्हांकित कलमे मालमत्ता वकिलाकडून तपासून घ्या.",
                     "missing": "या अहवालात नमूद केलेली अनुपलब्ध कागदपत्रे मिळवा.",
                     "stamp": "प्रत्येक दस्तऐवजासाठी मुद्रांक शुल्क आणि नोंदणी पूर्ण असल्याची खात्री करा.",
                     "mismatch": "विक्रेत्यासोबत अधोरेखित विसंगती (नावे, सर्वे नंबर, क्षेत्रफळ) सोडवा."}},
}
DISC = {
    "en": "This report is an automated screening aid. It is not legal advice and does not certify title or ownership. Consult a qualified property lawyer before any transaction.",
    "hi": "यह रिपोर्ट एक स्वचालित जाँच-सहायक है। यह क़ानूनी सलाह नहीं है और स्वामित्व प्रमाणित नहीं करती। किसी भी लेन-देन से पहले योग्य संपत्ति वकील से परामर्श करें।",
    "mr": "हा अहवाल स्वयंचलित तपासणी-सहाय्य आहे. ही कायदेशीर सल्ला नाही आणि मालकी प्रमाणित करत नाही. कोणत्याही व्यवहारापूर्वी पात्र मालमत्ता वकिलाचा सल्ला घ्या.",
}


class ReportAgent:
    name = "Report Agent"

    def run(self, tools, state):
        lang = state["lang"]
        loc = L[lang]
        docs_out, flags, overall_rank = [], 0, 0
        rank = {"low": 0, "medium": 1, "high": 2}
        for d in state["docs"]:
            r = d["risk"]
            flags += len(r["flagged_clauses"])
            overall_rank = max(overall_rank, rank[r["overall"]])
            docs_out.append({
                "filename": d["filename"], "doc_type": d["doc_type"], "label": d["label"], "confidence": d["confidence"],
                "ocr_used": d.get("ocr_used", False), "entities": d["entities"], "text_preview": d["text"][:600],
                "explanations": d["explanations"],
                "risk": {**r, "flagged_clauses": [{**f, "label": translator.risk_label(f["category"], lang)} for f in r["flagged_clauses"]]},
            })
        ver, cons = state["verification"], state["consistency"]
        mism = cons["mismatch_count"] + sum(1 for c in ver["checks"] if c["status"] == "mismatch")
        if ver["overall"] == "discrepancies_found":
            overall_rank = max(overall_rank, 1)
        overall = ["low", "medium", "high"][overall_rank]
        steps = [loc["steps"]["verify"], loc["steps"]["lawyer"]]
        if cons["missing_documents"]:
            steps.append(loc["steps"]["missing"])
        if mism:
            steps.append(loc["steps"]["mismatch"])
        if any(m["title"].startswith("No stamp") for d in state["docs"] for m in d["risk"]["missing_obligations"]):
            steps.append(loc["steps"]["stamp"])
        rows = []
        for d in state["docs"]:
            rows += charges.extract({"filename": d["filename"], "text": d["text"]}, lang)
        state["report"] = {
            "title": loc["title"], "language": lang, "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "overall_risk": overall, "overall_risk_label": loc["risk"][overall],
            "summary": loc["summary"].format(n=len(docs_out), risk=loc["risk"][overall], flags=flags, mis=mism, ver=loc["ver"][ver["overall"]]),
            "documents": docs_out, "charges": rows, "verification": ver, "consistency": cons,
            "missing_documents": cons["missing_documents"], "legal_references": state.get("legal_refs", []),
            "next_steps": steps, "disclaimer": DISC[lang], "risk_disclaimer": risk.DISCLAIMER,
            "kb_version": rag.KB_VERSION, "agent_trace": tools.trace,
        }
        if lang != "en":
            from . import localize
            localize.localize_report(state["report"], lang)


WORKFLOW = [DocumentAgent(), ClauseAgent(), RiskAgent(), VerificationAgent(), ConsistencyAgent(), ReportAgent()]


def run_pipeline(docs: list, lang: str = "en", state_name: str = None) -> dict:
    lang = lang if lang in L else "en"
    tools = build_registry()
    state = {"docs": docs, "lang": lang, "state": state_name, "qr": {}}
    for agent in WORKFLOW:
        agent.run(tools, state)
    return state["report"]
