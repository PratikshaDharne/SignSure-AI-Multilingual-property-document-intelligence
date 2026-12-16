"""Text extraction from PDF / DOCX / images / TXT with OCR fallback."""
import io
import re
from pathlib import Path

from ..config import OCR_LANGS


_DEV = re.compile(r"[\u0900-\u097F]")
_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_langs_cache = None


def _ocr_langs() -> str:
    """Requested OCR languages that are actually installed (always keeps English)."""
    global _langs_cache
    if _langs_cache is None:
        import pytesseract

        try:
            have = set(pytesseract.get_languages(config=""))
        except Exception:
            have = {"eng"}
        want = [l for l in OCR_LANGS.split("+") if l in have]
        _langs_cache = "+".join(want) if want else "eng"
    return _langs_cache


def _ocr_image(img) -> str:
    import pytesseract

    try:
        return pytesseract.image_to_string(img, lang=_ocr_langs())
    except pytesseract.TesseractError:
        return pytesseract.image_to_string(img, lang="eng")


def _mostly_devanagari(txt: str) -> bool:
    letters = sum(1 for c in txt if c.isalpha())
    return letters > 0 and len(_DEV.findall(txt)) / letters > 0.15


_COMMON = set("the of and to in is shall a for by on at this that be with as or any from are was which his her their such not it its has have "
              "will may all hereby between party parties whereas agreement deed date rs no "
              "owner owners name names area survey number village taluka district tax receipt property paid amount total year land holder "
              "cultivator mutation entry rights other encumbrance certificate ward municipal corporation building flat plot hectare acre "
              "form record status location address period payment balance details remarks type sale lease rent mortgage".split())


class GarbledTextError(ValueError):
    pass


def _garbled_latin(txt: str) -> bool:
    """True for text that is Latin letters but not English: typical of Hindi/Marathi PDFs whose fonts map Devanagari
    glyphs to Latin code points (the text layer looks like 'fafere atec | sa aes HAT arf')."""
    words = re.findall(r"[A-Za-z]+", txt)
    if len(words) < 25 or len(_DEV.findall(txt)) > len(words):
        return False
    return sum(1 for w in words if len(w) > 2 and w.lower() in _COMMON) / len(words) < 0.06


def _pdf_text(path: Path):
    import pdfplumber

    parts, ocr_used = [], False
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            txt = (page.extract_text() or "").strip()
            # Devanagari text layers are usually mis-ordered (pre-base vowel signs, lost conjuncts),
            # so those pages are OCR-ed from the rendered image instead.
            if len(txt) < 25 or _mostly_devanagari(txt) or _garbled_latin(txt):
                try:
                    img = page.to_image(resolution=200).original
                    o = _ocr_image(img).strip()
                    if len(o) >= 25 or len(txt) < 25:
                        txt, ocr_used = o, True
                except Exception:
                    pass
            parts.append(txt)
    return "\n\f\n".join(parts), ocr_used


def _docx_text(path: Path) -> str:
    import docx

    d = docx.Document(str(path))
    lines = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            lines.append(" | ".join(c.text.strip() for c in row.cells))
    return "\n".join(lines)


def normalize(text: str) -> str:
    text = text.replace("\r", "\n").replace("\u00a0", " ").translate(_DEV_DIGITS)  # Devanagari digits -> ASCII for analysis
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text(path: Path):
    """Return (text, ocr_used)."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        text, ocr = _pdf_text(path)
    elif ext == ".docx":
        text, ocr = _docx_text(path), False
    elif ext == ".txt":
        text, ocr = path.read_text(encoding="utf-8", errors="ignore"), False
    else:
        from PIL import Image

        text, ocr = _ocr_image(Image.open(path)), True
    text = normalize(text)
    if _garbled_latin(text):
        raise GarbledTextError("The text in this file is not readable (Hindi/Marathi font encoding). Install Tesseract with the "
                               "Hindi/Marathi language packs (tesseract-ocr-hin, tesseract-ocr-mar) so it can be read by OCR, or upload a scan/photo of it.")
    return text, ocr


def qr_codes_from_file(path: Path):
    """Decode QR codes from an image or PDF pages. Returns list of strings."""
    try:
        import cv2
        import numpy as np
        from PIL import Image
    except ImportError:
        return []
    path = Path(path)
    images = []
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            import pypdfium2 as pdfium

            pdf = pdfium.PdfDocument(str(path))
            for i in range(min(len(pdf), 6)):
                images.append(pdf[i].render(scale=2).to_pil())
        elif ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
            images.append(Image.open(path))
    except Exception:
        return []
    found = []
    det = cv2.QRCodeDetector()
    for im in images:
        arr = np.array(im.convert("RGB"))
        try:
            val, _, _ = det.detectAndDecode(arr)
        except Exception:
            val = ""
        if val and val not in found:
            found.append(val)
    return found
