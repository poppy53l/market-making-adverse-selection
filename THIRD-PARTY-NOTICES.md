# Third-party notices and scope review

The project's MIT and CC BY 4.0 grants cover only the author's original material.
No third-party component is relicensed by those grants.

## Fonts in the report and figures

Inspection of the published PDF's font resources identifies DejaVu Sans,
Latin Modern and AMS `MSBM10` subsets. Their glyphs/font programs remain under
their respective licenses, including when embedded in PDF or SVG figures.

| Component | Rights and retained notice |
|---|---|
| DejaVu Sans | Bitstream Vera permission notice; DejaVu changes are public domain; upstream notice also includes Arev terms. See [DejaVu notice](third-party/DEJAVU-LICENSE.txt). |
| Latin Modern | GUST Font License, based on LPPL 1.3c. See [GUST notice](third-party/GUST-FONT-LICENSE.txt), [LPPL](third-party/LPPL-1.3c.txt), and [upstream distribution](https://ctan.org/pkg/lm). |
| AMS fonts | Copyright (c) 1997, 2009 American Mathematical Society, SIL Open Font License 1.1. See [AMS notice and OFL](third-party/AMS-OFL.txt). |

These notices accompany publication archives. No standalone third-party font
files are added, and embedded fonts are not represented as the author's work.

## Dependencies and publication tools

NumPy, Matplotlib, psutil, pytest, setuptools, PyMuPDF, cffconvert, PyYAML,
Tectonic and the TeX packages are independently licensed dependencies/tools.
They are installed separately, not vendored into this source distribution;
their own installed license files and obligations remain applicable. The
project's licenses do not replace their terms or license their source.

The source/snapshot review found project code and research artifacts, rather
than a vendored dependency tree. Preserved snapshots and notices are unchanged.
An installed dependency is not automatically included in the author's grant.

## References, formulas and data

The bibliography cites Glosten–Milgrom, Kyle, Ho–Stoll and
Avellaneda–Stoikov. Their publications and any third-party quoted material are
not licensed by the author. Bibliographic metadata and standard mathematical
facts do not become exclusive property through inclusion here.

The archived experiments use synthetic generated observations. No license for
third-party market data is implied. Numerical evidence and database-rights
scope are addressed in [LICENSE-RESEARCH.md](LICENSE-RESEARCH.md).

## Notice sources

- DejaVu: notice shipped with the Matplotlib font distribution used for figures.
- Latin Modern: https://mirrors.ctan.org/fonts/lm/doc/fonts/lm/GUST-FONT-LICENSE.TXT
- LPPL: https://www.latex-project.org/lppl/lppl-1-3c.txt
- AMS: https://mirrors.ctan.org/fonts/amsfonts/doc/OFL.txt

The notice texts in `third-party/` retain their upstream wording and copyright
statements. They are excluded from the author's licensing grants.
