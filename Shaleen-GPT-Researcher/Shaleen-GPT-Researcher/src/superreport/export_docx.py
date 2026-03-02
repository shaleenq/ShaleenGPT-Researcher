from pathlib import Path
from docx import Document

def md_to_docx_simple(md: str, out_path: Path) -> None:
    """Simple Markdown -> DOCX exporter (headings + paragraphs).
    For perfect fidelity, use pandoc; this stays pure-Python.
    """
    doc = Document()
    for line in md.splitlines():
        line = line.rstrip()
        if line.startswith("# "):
            doc.add_heading(line[2:], level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:], level=2)
        elif line.startswith("### "):
            doc.add_heading(line[4:], level=3)
        elif line.strip() == "":
            continue
        else:
            doc.add_paragraph(line)
    doc.save(str(out_path))
