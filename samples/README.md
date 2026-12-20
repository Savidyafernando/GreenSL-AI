# Controlled demonstration documents

Run `python samples/generate_samples.py` from the project root after installing the backend dependencies.

These newly authored short documents are DEMO / TEST evidence. They are not client documents, training data or expert-validated industry evidence. They are not copied from team uploads.

| File | Upload category | Extraction |
|---|---|---|
| DEMO_Energy.pdf | Energy Reports | Digital PDF |
| DEMO_Materials.pdf | Material Specifications | Digital PDF |
| DEMO_Water.docx | Water Reports | DOCX |
| DEMO_Fixtures.docx | Water Reports | DOCX |
| DEMO_Wastewater.docx | Water Reports | DOCX |
| DEMO_Indoor_Scanned.pdf | Indoor Environmental Quality Reports | Image-only PDF; requires local Tesseract OCR |

The documents contain numeric inputs, not hard-coded expected marks. The application uses its existing seeded scoring rules to determine proposed marks. The current implementation supports deterministic EQ1 evaluation when CO2 monitoring and the required numeric concentration are present; other subjective indoor criteria remain review/manual items.

The generator uses ReportLab's BSD-licensed core with the built-in Helvetica font, and pypdfium2 only to render the image-only sample. It does not use optional bundled fonts. Existing sample files are not rewritten during PDF migration tests; new generator outputs are checked in temporary directories.
