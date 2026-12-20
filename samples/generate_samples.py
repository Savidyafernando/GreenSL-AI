"""Create controlled demonstration documents, never research training data."""
from pathlib import Path
from io import BytesIO

import pypdfium2 as pdfium
from docx import Document
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent
ENERGY = """DEMO / TEST ONLY - GreenSL-AI energy design report
This is an invented demonstration building, not a real client project.
The rooftop photovoltaic system supplies 45% of building electricity contract demand.
The proposed solar installation has 72 kWp capacity. The building has 12 floors.
The Building Energy Index is 108 kWh/m2/year.
The power factor correction target is 0.99 at the main switchboard.
These values are controlled examples for checking document processing and deterministic
pre-assessment. They are not approved construction specifications or proof of compliance.
The assessor must check the source evidence and confirm any proposed scoring inputs.
No statement in this test document represents official UDA certification.
"""
MATERIALS = """DEMO / TEST ONLY - GreenSL-AI materials and transport report
This document contains controlled examples, not real client evidence.
Materials containing recycled content represent 5% of the total material cost.
Regional materials represent 30% of material cost and are sourced within 200 km.
The construction waste plan requires 55% of non-hazardous construction waste to be
recycled or salvaged rather than disposed. The transport plan allocates 6% of parking
spaces to carpools and vanpools. These are separate measures, not numbers to add together.
The demonstration is intended to check evidence traceability and review of proposed
inputs. A specialist must verify the supporting calculations before relying on the values.
"""
WATER = """DEMO / TEST ONLY - GreenSL-AI water report
This is controlled demonstration evidence, not a real client design.
Rainwater harvesting provides 12% of the total building water requirement.
The rainwater harvesting system collects roof runoff in a dedicated storage tank.
Collected rainwater is intended for suitable uses subject to the approved water balance.
This percentage describes the rainwater contribution, not the share of efficient fittings.
The report is a test of deterministic input extraction only.
The specialist should check the water balance, equipment schedules and proposed
calculations. The application must not treat this invented report as expert validation
or official certification of a building.
"""
FIXTURES = """DEMO / TEST ONLY - GreenSL-AI efficient fittings schedule
This is invented test evidence and is not a real client specification.
Water efficient fixtures and accessories are specified for 65% of washroom fixtures.
Sensor-controlled taps and low-flow sanitary fittings are included in the proposed schedule.
The percentage describes the share of water efficient accessories, not recycled water.
The specialist should compare the fixture count against the complete washroom schedule.
Product data and installation records are required before relying on the design proposal.
This controlled example checks document processing and deterministic scoring inputs only.
It is not expert-validated evidence or official UDA certification.
"""
WASTEWATER = """DEMO / TEST ONLY - GreenSL-AI wastewater reuse calculation
This is invented test evidence and is not a real client calculation.
Recycled wastewater provides 50% of the relevant non-potable reuse demand.
The wastewater recycling system collects suitable flows for treatment and controlled reuse.
The recycled wastewater balance should be checked against demand and treatment capacity.
The stated proportion is for wastewater recycling, not solid construction waste disposal.
The specialist must confirm the water balance, permitted reuse and treatment schedules.
This controlled example checks traceable document processing and scoring input extraction.
It does not establish official UDA certification or professional design approval.
"""
INDOOR = """DEMO / TEST ONLY - Indoor environment scanned report
This image-only page is controlled test evidence, not a client document.
CO2 sensors are provided in occupied spaces and controls maintain indoor CO2 below 900 ppm.
The daylight, artificial lighting and glare strategy requires specialist review.
An innovative proposal is mentioned, but its merit requires a committee assessment.
The document does not claim that all indoor environment requirements are satisfied.
The purpose of this page is to test local OCR, page traceability and review handling.
The assessor must verify complete drawings, schedules and calculations before deciding
compliance. These are invented demonstration statements, not certified industry data.
"""


def pdf(path, text, scanned=False):
    buffer = BytesIO()
    document = canvas.Canvas(buffer, pagesize=(595, 842))
    document.setTitle("GreenSL-AI DEMO / TEST document")
    document.setAuthor("GreenSL-AI")
    content = document.beginText(45, 797)
    content.setFont("Helvetica", 13)
    content.setLeading(18)
    for line in text.splitlines():
        for wrapped in simpleSplit(line, "Helvetica", 13, 505) or [""]:
            if content.getY() < 45:
                raise ValueError("Controlled sample text does not fit on one page.")
            content.textLine(wrapped)
    document.drawText(content)
    document.showPage()
    document.save()
    if scanned:
        with pdfium.PdfDocument(buffer.getvalue()) as digital:
            page = digital[0]
            bitmap = None
            image = None
            try:
                bitmap = page.render(scale=2, draw_annots=True)
                image = bitmap.to_pil()
                image_document = canvas.Canvas(str(path), pagesize=(595, 842))
                image_document.setTitle("GreenSL-AI DEMO / TEST scanned document")
                image_document.setAuthor("GreenSL-AI")
                image_document.drawImage(ImageReader(image), 0, 0, width=595, height=842)
                image_document.showPage()
                image_document.save()
            finally:
                if image is not None:
                    image.close()
                if bitmap is not None:
                    bitmap.close()
                page.close()
    else:
        Path(path).write_bytes(buffer.getvalue())


def main():
    pdf(ROOT / "DEMO_Energy.pdf", ENERGY)
    pdf(ROOT / "DEMO_Materials.pdf", MATERIALS)
    pdf(ROOT / "DEMO_Indoor_Scanned.pdf", INDOOR, scanned=True)
    for name, text in [("DEMO_Water.docx", WATER), ("DEMO_Fixtures.docx", FIXTURES), ("DEMO_Wastewater.docx", WASTEWATER)]:
        document = Document()
        for paragraph in text.splitlines():
            document.add_paragraph(paragraph)
        document.save(ROOT / name)
    print("Created six controlled DEMO / TEST documents in samples/.")


if __name__ == "__main__":
    main()
