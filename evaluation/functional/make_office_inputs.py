"""Generate synthetic two-page Office inputs. Use python-docx, python-pptx and Pillow."""

from io import BytesIO
from pathlib import Path
import sys
from docx import Document
from docx.shared import Inches as WordInches
from PIL import Image
from pptx import Presentation
from pptx.util import Inches

target = Path(sys.argv[1])
target.mkdir(parents=True, exist_ok=True)
doc = Document()
deck = Presentation()
for number, color in [(1, "red"), (2, "blue")]:
    image = BytesIO()
    Image.new("RGB", (96, 96), color).save(image, "PNG")
    if number == 2:
        doc.add_page_break()
    doc.add_paragraph(f"Page {number}")
    image.seek(0)
    doc.add_picture(image, width=WordInches(1))
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    image.seek(0)
    slide.shapes.add_picture(image, Inches(1), Inches(1), Inches(1), Inches(1))
doc.save(target / "sample.docx")
deck.save(target / "sample.pptx")
