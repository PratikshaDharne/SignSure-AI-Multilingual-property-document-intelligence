"""Hindi/Marathi PDFs whose text layer is Latin gibberish must be OCR-ed (or rejected with a clear message)."""
import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.services import ocr

GIBBERISH = ("fafere atec | sa aes HAT arf Us fecraeare T sree oer FF Ferd fare at freaferhac arfarat ar srberte Heer ater Te ea PAT "
             "ware alee Ferererare ahear at sree gee TT SEAT HITT THR HAT ATHST AT WAT Ss Me TAT TEAST TET afore were feerrare eater yferes art Hr ") * 2


def make_pdf(tmp_path, text):
    p = tmp_path / "g.pdf"
    c = canvas.Canvas(str(p), pagesize=A4)
    y = 800
    for i in range(0, len(text), 90):
        c.drawString(40, y, text[i:i + 90]); y -= 14
    c.save()
    return p


def test_detector():
    assert ocr._garbled_latin(GIBBERISH)
    assert not ocr._garbled_latin("This Rental Agreement is made at Pune between the Landlord and the Tenant and shall be governed by the law " * 3)
    assert not ocr._garbled_latin("Owner Name Ramesh Patil Survey Number 45/2 Village Hadapsar Taluka Haveli District Pune Area 1200 sq ft Tax Paid 2025 " * 2)


def test_garbled_layer_triggers_ocr(tmp_path, monkeypatch):
    good = "यह विक्रय विलेख पुणे में 12 मार्च 2025 को निष्पादित किया गया। विक्रेता रमेश पाटील और क्रेता सुनीता देशमुख।"
    monkeypatch.setattr(ocr, "_ocr_image", lambda img: good)
    text, used = ocr.extract_text(make_pdf(tmp_path, GIBBERISH))
    assert used and "विक्रय" in text


def test_unreadable_is_rejected_with_clear_message(tmp_path, monkeypatch):
    monkeypatch.setattr(ocr, "_ocr_image", lambda img: GIBBERISH)  # OCR without Hindi pack reads it as gibberish again
    with pytest.raises(ocr.GarbledTextError):
        ocr.extract_text(make_pdf(tmp_path, GIBBERISH))
