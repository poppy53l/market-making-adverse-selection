"""Render every report page to local QA images; export text/layout diagnostics."""
from pathlib import Path
from publication_io import write_json, write_text
import json
import pymupdf

root = Path(__file__).resolve().parents[1]
folder = root/"qa/rendered"
folder.mkdir(parents=True, exist_ok=True)
doc = pymupdf.open(root/"report/market-making-adverse-selection.pdf")
records = []
for i, page in enumerate(doc):
    page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save(folder/f"page-{i+1:02}.png")
    write_text(folder/f"page-{i+1:02}.txt", page.get_text())
    records.append({"page":i+1, "words":len(page.get_text().split()),
                    "links":len(page.get_links()), "size":list(page.rect)})
write_json(folder/"pages.json", {"metadata":doc.metadata,"pages":records})
print(f"Rendered all {len(doc)} pages")
