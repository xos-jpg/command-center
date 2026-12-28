---
name: revtex-article-typesetter
description: >-
  Typeset research manuscripts (Markdown or structured IMRaD text) into publication-grade
  APS REVTeX / Physical Review Letters / arXiv two-column research articles—producing both
  an Overleaf-ready `revtex4-2` `.tex` file and an immediately readable Playwright Chromium
  PDF with `STIX Two Text` serif typography, double-ruled tables, vector SVG figures, and
  automated page-by-page visual QA. Use when Vince asks for a "LaTeX article", "arXiv style",
  "REVTeX", or "readable actual research article" PDF/.tex from a manuscript.
---

# REVTeX / arXiv Two-Column Research Article Typesetter

Produce both an Overleaf-ready `revtex4-2` `.tex` source and a visually verified local `.pdf` matching the classic APS *Physical Review Letters* / arXiv two-column aesthetic.

## Signature Visual Spec
- **Page & Margins**: Letter (`8.5in × 11in`), top `0.68in`, right `0.68in`, bottom `0.72in`, left `0.42in` with `body { padding-left: 0.30in; }` so the Page-1 rotated margin stamp sits cleanly inside Chromium's printable viewport without clipping.
- **Page-1 Rotated Margin Stamp**: `position: absolute; left: 0.02in; top: 5.55in; transform: rotate(-90deg); transform-origin: left top;` in muted gray (`#7A7F87`, `10.5pt`) — e.g., `<INSTITUTION> · <CODE> [<TRACK>] <DATE>`.
- **Title Block (Full Width, Centered)**:
  - Bold serif title (`13.5pt`, `line-height: 1.24`, `max-width: 92%`), centered authors with teal superscripts (`1, *`), centered italic affiliation (`9pt`), centered narrower justified abstract (`85%` width, `8.8pt`, **no shaded box**), and concise italic `Keywords:`.
- **Two-Column Body (`column-count: 2; column-gap: 0.28in`)**:
  - Font: `'STIX Two Text', 'Cambria', 'Georgia', 'Times New Roman', serif`, `9.4pt`, `line-height: 1.30`, justified with `hyphens: auto`, `1.25em` first-line indents on continuing paragraphs.
  - Major sections: centered bold uppercase (`9pt`, `letter-spacing: 0.05em`, `break-after: avoid`).
  - Subsections: italic run-in headings with em-dash (`<span class="runin">Subsection—</span> `).
  - Verbatim quotes: indented left-accented block (`border-left: 1.4pt solid #9E1B32`, `8.7pt`).
  - Hyperref accents: subtle emerald/teal (`#0D7A5F`) parenthetical citations and warm amber (`#B45309`) DOIs/URLs.
  - Author/correspondence footnote block: always `text-align: left` (never justified) with thin top rule (`0.6pt solid #444444`).
- **Full-Width Tables & Figures (`column-span: all; break-inside: avoid`)**:
  - `TABLE I.`, `TABLE II.`: REVTeX double top/bottom rules (`1.8pt double #111111`), single `0.7pt` header rule, `8.2pt` text, italic `*Note.*` below.
  - `FIG. 1.`: Crisp inline vector SVG (`viewBox` with `>= 20px` clearance between x-axis tick numbers and x-axis title) + PRL-style justified caption.
- **Acknowledgments & References**:
  - Centered `ACKNOWLEDGMENTS & DISCLOSURES` section, centered horizontal divider (`width: 36%`, `break-after: avoid`), and two-column numbered/APA bibliography (`8.0pt`, `break-inside: avoid` per item).
- **Pagination**: Top-right serif page numbers via Playwright `display_header_footer=True` (`header_template`).

## Build & Visual QA Workflow
1. Run Python via `C:\Users\vince\.gemini\antigravity\scratch\lcup-med-studio\.venv\Scripts\python.exe` (has `playwright` + `pymupdf` + `PIL`).
2. Emit both `<name>.tex` (`\documentclass[aps,prl,reprint,twocolumn,superscriptaddress,nofootinbib,floatfix]{revtex4-2}`) and `<name>.pdf` via Playwright `chromium.launch(channel="chrome", headless=True)` with `wait_until="networkidle"` so `STIX Two Text` loads cleanly.
3. Run an automated text/guardrail audit on both `.tex` and `.pdf` (verify exact counts, citation-reference parity, and zero PII).
4. Render all PDF pages to PNGs via `pymupdf` (`dpi=140`) into the conversation scratch folder and delegate page-by-page visual QA to a `flash` `research` subagent checking: Page-1 rotated stamp clearance, SVG axis-label separation, double-ruled tables, left-aligned footnotes, and zero clipping/overlap. Fix any defects and re-verify before delivery.
