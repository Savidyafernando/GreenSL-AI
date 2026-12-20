from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

from green_assessment.services import document_extraction as extraction
from green_assessment.services.dataset_source_pipeline import _count_pdf_pages
from samples.generate_samples import pdf


def test_digital_pdf_uses_text_extraction_without_ocr(tmp_path, monkeypatch):
    path = tmp_path / "digital.pdf"
    pdf(path, "DEMO / TEST ONLY\nPV supplies 45% of building electricity contract demand.")
    monkeypatch.setattr(extraction, "_run_ocr", lambda image: pytest.fail("Digital PDF should not require OCR"))
    text, method = extraction._extract_pdf_text(path)
    assert method == "pypdf_direct"
    assert "--- PAGE 1 ---" in text
    assert "45%" in text
    assert _count_pdf_pages(path) == 1


def test_multipage_pdf_preserves_page_markers_and_numbers(tmp_path):
    path = tmp_path / "pages.pdf"
    document = canvas.Canvas(str(path), pagesize=(595, 842))
    for value in [45, 60]:
        document.drawString(45, 780, f"DEMO / TEST ONLY. PV supplies {value}% of building electricity demand.")
        document.showPage()
    document.save()
    text, method = extraction._extract_pdf_text(path)
    assert method == "pypdf_direct"
    assert _count_pdf_pages(path) == 2
    assert text.index("--- PAGE 1 ---") < text.index("45%") < text.index("--- PAGE 2 ---") < text.index("60%")


def test_image_only_pdf_renders_at_original_scale(tmp_path, monkeypatch):
    path = tmp_path / "scanned.pdf"
    pdf(path, "DEMO / TEST ONLY\nRainwater provides 12% of total building water demand.", scanned=True)
    with path.open("rb") as stream:
        assert not PdfReader(stream).pages[0].extract_text().strip()
    sizes = []

    def ocr(image):
        sizes.append(image.size)
        return "Rainwater provides 12% of total building water demand."

    monkeypatch.setattr(extraction, "_run_ocr", ocr)
    text, method = extraction._extract_pdf_text(path)
    assert method == "pdfium_render_tesseract_ocr"
    assert sizes == [(1190, 1684)]
    assert text.startswith("--- PAGE 1 ---\n")
    assert "12%" in text


def test_rotated_scanned_pdf_preserves_rotation(tmp_path, monkeypatch):
    path = tmp_path / "scanned.pdf"
    rotated = tmp_path / "rotated.pdf"
    pdf(path, "DEMO / TEST ONLY\nCO2 sensors maintain indoor CO2 below 900 ppm.", scanned=True)
    writer = PdfWriter()
    with path.open("rb") as stream:
        reader = PdfReader(stream)
        writer.add_page(reader.pages[0].rotate(90))
        writer.write(rotated)
    sizes = []
    monkeypatch.setattr(extraction, "_run_ocr", lambda image: sizes.append(image.size) or "DEMO / TEST")
    extraction._extract_scanned_pdf_text(rotated)
    assert sizes == [(1684, 1190)]


def test_real_tesseract_can_read_existing_scanned_sample():
    path = Path(__file__).resolve().parents[1] / "samples" / "DEMO_Indoor_Scanned.pdf"
    text, method = extraction._extract_pdf_text(path)
    assert method == "pdfium_render_tesseract_ocr"
    assert "DEMO / TEST ONLY" in text
    assert "900" in text and "ppm" in text.lower()


def test_rendering_calls_are_serialized_and_can_release_files(tmp_path, monkeypatch):
    path = tmp_path / "scanned.pdf"
    pdf(path, "DEMO / TEST ONLY\nThis page is an image and requires local OCR.", scanned=True)
    monkeypatch.setattr(extraction, "_run_ocr", lambda image: "Controlled OCR result")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(extraction._extract_scanned_pdf_text, [path, path]))
    assert len(results) == 2 and results[0] == results[1]
    renamed = path.with_name("released.pdf")
    path.rename(renamed)
    assert renamed.exists()


@pytest.mark.parametrize("operation", [extraction._extract_pdf_text, _count_pdf_pages])
def test_malformed_pdf_returns_clean_extraction_error(tmp_path, operation):
    path = tmp_path / "invalid.pdf"
    path.write_bytes(b"This is not a valid PDF file.")
    with pytest.raises(extraction.DocumentExtractionError):
        operation(path)


def test_missing_pdf_libraries_report_clear_errors(tmp_path, monkeypatch):
    import builtins
    original_import = builtins.__import__

    def blocked_import(name, *args, **kwargs):
        if name in {"pypdf", "pypdfium2"}:
            raise ImportError("Simulated missing PDF dependency")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked_import)
    with pytest.raises(extraction.DocumentExtractionError, match="pypdf is not installed"):
        extraction._extract_pdf_text(tmp_path / "missing.pdf")
    with pytest.raises(extraction.DocumentExtractionError, match="pypdfium2"):
        extraction._extract_scanned_pdf_text(tmp_path / "missing.pdf")


def test_whole_sample_generator_works_without_overwriting_existing_samples(tmp_path, monkeypatch):
    from samples import generate_samples
    monkeypatch.setattr(generate_samples, "ROOT", tmp_path)
    generate_samples.main()
    assert len(list(tmp_path.glob("DEMO_*"))) == 6
    for filename in ["DEMO_Energy.pdf", "DEMO_Materials.pdf"]:
        with (tmp_path / filename).open("rb") as stream:
            assert "DEMO / TEST ONLY" in PdfReader(stream).pages[0].extract_text()
    with (tmp_path / "DEMO_Indoor_Scanned.pdf").open("rb") as stream:
        assert not PdfReader(stream).pages[0].extract_text().strip()
