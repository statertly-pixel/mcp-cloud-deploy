---
name: ocr-and-documents
description: "Extract text from PDFs/scans (pymupdf, marker-pdf)."
version: 2.4.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [PDF, Documents, Research, Arxiv, Text-Extraction, OCR]
    related_skills: [powerpoint]
category: productivity
---

# PDF & Document Extraction

For DOCX: use `python-docx` (parses actual document structure, far better than OCR).
For PPTX: see the `powerpoint` skill (uses `python-pptx` with full slide/notes support).
This skill covers **PDFs and scanned documents**.

## Step 1: Remote URL Available?

If the document has a URL, **always try `web_extract` first**:

```
web_extract(urls=["https://arxiv.org/pdf/2402.03300"])
web_extract(urls=["https://example.com/report.pdf"])
```

This handles PDF-to-markdown conversion via Firecrawl with no local dependencies.

Only use local extraction when: the file is local, web_extract fails, or you need batch processing.

## Step 2: Choose Local Extractor

| Feature | pymupdf (~25MB) | marker-pdf (~3-5GB) |
|---------|-----------------|---------------------|
| **Text-based PDF** | ✅ | ✅ |
| **Scanned PDF (OCR)** | ❌ | ✅ (90+ languages) |
| **Tables** | ✅ (basic) | ✅ (high accuracy) |
| **Equations / LaTeX** | ❌ | ✅ |
| **Code blocks** | ❌ | ✅ |
| **Forms** | ❌ | ✅ |
| **Headers/footers removal** | ❌ | ✅ |
| **Reading order detection** | ❌ | ✅ |
| **Images extraction** | ✅ (embedded) | ✅ (with context) |
| **Images → text (OCR)** | ❌ | ✅ |
| **EPUB** | ✅ | ✅ |
| **Markdown output** | ✅ (via pymupdf4llm) | ✅ (native, higher quality) |
| **Install size** | ~25MB | ~3-5GB (PyTorch + models) |
| **Speed** | Instant | ~1-14s/page (CPU), ~0.2s/page (GPU) |

**Decision**: Use pymupdf unless you need OCR, equations, forms, or complex layout analysis.

If the user needs marker capabilities but the system lacks ~5GB free disk:
> "This document needs OCR/advanced extraction (marker-pdf), which requires ~5GB for PyTorch and models. Your system has [X]GB free. Options: free up space, provide a URL so I can use web_extract, or I can try pymupdf which works for text-based PDFs but not scanned documents or equations."

---

## pymupdf (lightweight)

```bash
pip install pymupdf pymupdf4llm
```

**Via helper script**:
```bash
python scripts/extract_pymupdf.py document.pdf              # Plain text
python scripts/extract_pymupdf.py document.pdf --markdown    # Markdown
python scripts/extract_pymupdf.py document.pdf --tables      # Tables
python scripts/extract_pymupdf.py document.pdf --images out/ # Extract images
python scripts/extract_pymupdf.py document.pdf --metadata    # Title, author, pages
python scripts/extract_pymupdf.py document.pdf --pages 0-4   # Specific pages
```

**Inline**:
```bash
python3 -c "
import pymupdf
doc = pymupdf.open('document.pdf')
for page in doc:
    print(page.get_text())
"
```

---

## marker-pdf (high-quality OCR)

```bash
# Check disk space first
python scripts/extract_marker.py --check

pip install marker-pdf
```

**Via helper script**:
```bash
python scripts/extract_marker.py document.pdf                # Markdown
python scripts/extract_marker.py document.pdf --json         # JSON with metadata
python scripts/extract_marker.py document.pdf --output_dir out/  # Save images
python scripts/extract_marker.py scanned.pdf                 # Scanned PDF (OCR)
python scripts/extract_marker.py document.pdf --use_llm      # LLM-boosted accuracy
```

**CLI** (installed with marker-pdf):
```bash
marker_single document.pdf --output_dir ./output
marker /path/to/folder --workers 4    # Batch
```

---

## Arxiv Papers

```
# Abstract only (fast)
web_extract(urls=["https://arxiv.org/abs/2402.03300"])

# Full paper
web_extract(urls=["https://arxiv.org/pdf/2402.03300"])

# Search
web_search(query="arxiv GRPO reinforcement learning 2026")
```

## Split, Merge & Search

pymupdf handles these natively — use `execute_code` or inline Python:

```python
# Split: extract pages 1-5 to a new PDF
import pymupdf
doc = pymupdf.open("report.pdf")
new = pymupdf.open()
for i in range(5):
    new.insert_pdf(doc, from_page=i, to_page=i)
new.save("pages_1-5.pdf")
```

```python
# Merge multiple PDFs
import pymupdf
result = pymupdf.open()
for path in ["a.pdf", "b.pdf", "c.pdf"]:
    result.insert_pdf(pymupdf.open(path))
result.save("merged.pdf")
```

```python
# Search for text across all pages
import pymupdf
doc = pymupdf.open("report.pdf")
for i, page in enumerate(doc):
    results = page.search_for("revenue")
    if results:
        print(f"Page {i+1}: {len(results)} match(es)")
        print(page.get_text("text"))
```

No extra dependencies needed — pymupdf covers split, merge, search, and text extraction in one package.

---

## Reading Old .doc Format

The `.doc` format (pre-2007 Word) cannot be read by `python-docx`. Use `antiword` on Linux/Mac/Windows (git-bash):

```bash
antiword -m UTF-8 "document.doc" > document.txt
antiword -w 0 "document.doc"    # No word-wrap, preserves layout better
```

If antiword produces garbled Chinese/Unicode text, try without `-m UTF-8` or use LibreOffice:
```bash
# Convert .doc → .docx via LibreOffice headless
libreoffice --headless --convert-to docx "document.doc"
python -c "
from docx import Document
doc = Document('document.docx')
for p in doc.paragraphs: print(p.text)
"
```

---

## Creating Word Documents (.docx) with python-docx

`python-docx` can create richly formatted `.docx` files from scratch — cover pages, tables, embedded images, headers, and structured body text.

### Installation
```bash
pip install python-docx
```

### Quick Reference

```python
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

doc = Document()
style = doc.styles['Normal']
style.font.name = '宋体'
style.font.size = Pt(12)
```

### Cover Page with Title
```python
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('《报告标题》')
run.bold = True
run.font.size = Pt(22)
```

### Metadata Table
```python
table = doc.add_table(rows=5, cols=2)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
info = [('班    级：', '24风景园林1班'), ('姓    名：', '郭一迪')]
for i, (k, v) in enumerate(info):
    table.cell(i, 0).text = k
    table.cell(i, 1).text = v
```

### Page Break
```python
doc.add_page_break()
```

### Section Headings
```python
p = doc.add_paragraph()
run = p.add_run('一、实验目的')
run.bold = True
run.font.size = Pt(14)
```

### Body Text
```python
doc.add_paragraph('这里是正文内容，会自动换行。')
```

### Embedding Images with Captions
```python
import os

def add_image_with_caption(doc, img_path, caption, width=Inches(4.5)):
    if not os.path.exists(img_path):
        return
    # Image
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(img_path, width=width)
    # Caption
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run2 = p2.add_run(caption)
    run2.font.size = Pt(10)
    run2.italic = True
```

### Save
```python
doc.save('output.docx')
```

### Full Report Pipeline (PDF → .docx)

This pattern is useful when you need to rewrite reports with your own data:

1. **Extract source content** from PDF with `pdftotext` or `pymupdf`
2. **Read template structure** from `.doc` with `antiword`
3. **Collect images** from local folders (e.g., `Desktop/素材/`)
4. **Build new .docx** with `python-docx` — embed images, reformat content, update author name

See `references/python-docx-patterns.md` for complete worked examples including student report creation with embedded photos.

---

## Notes

- `web_extract` is always first choice for URLs
- pymupdf is the safe default — instant, no models, works everywhere
- marker-pdf is for OCR, scanned docs, equations, complex layouts — install only when needed
- Both helper scripts accept `--help` for full usage
- marker-pdf downloads ~2.5GB of models to `~/.cache/huggingface/` on first use
- For Word docs: `pip install python-docx` (better than OCR — parses actual structure)
- For PowerPoint: see the `powerpoint` skill (uses python-pptx)
- For old .doc format: use `antiword` or convert via LibreOffice headless first

---

## Report Rewriting Pipeline (Anti-Plagiarism)

When the user asks to "rewrite" a report from a PDF source file (e.g., copying someone else's report structure), follow this pipeline to produce original content with verifiably low similarity.

### Workflow Steps

1. **Extract source text** from PDF using pymupdf or pdftotext — save to a temp file for later comparison.

2. **Read the template/format file** (old .doc uses `antiword`) to understand the required structure (sections, headings, metadata fields).

3. **Collect and analyze ALL images** from the user's image folders before writing a single word. Use `vision_analyze` on each image to generate rich, original descriptions of materials, construction details, colors, textures, and defects — these become the raw material for your writing.

4. **Plan a DIFFERENT content order** from the source PDF. If the PDF goes Building A → B → C, you go C → B → A, or B → C → A, or interleave comparison throughout. Never reproduce the source's section ordering.

5. **Write the new document** using `python-docx`. Use original sentence structures, different vocabulary, and your own analytical framework. The source PDF is only for factual reference (building names, dates), not for phrasing.

6. **Verify factual claims** independently — don't blindly copy dates or facts from the source. If a source says "built 1980s, renovated 2013" but the user says "opened 2024", use the user's info.

7. **After saving, check similarity** between new text and the original PDF using difflib. Target: **<5% similarity** at the sentence level (70% threshold). If any sentence is >70% similar to a source sentence, rewrite it.

### Image-Based Content Generation (Don't Copy PDF Text)

Instead of describing what the PDF says about an image, actually READ the image with `vision_analyze`:

```
vision_analyze(image_url=..., question="详细描述这张照片中可见的所有建筑材料、构造细节、色彩、质感、尺寸比例，以及任何值得关注的建筑特征或病害。")
```

Use the output to write original descriptions. This guarantees your text differs from any PDF that described the same building.

### Photo Caption Rules

When uncertain about the exact building part shown in a photo:
- **Don't guess** the specific location (e.g., "入口台阶" / "中庭")
- **Simply label** as: `建筑名称 图N` (e.g., "图书馆 图1", "七教 图2")
- Only add detail when the vision analysis is definitive

### Similarity Checking with difflib

```python
import difflib
from docx import Document

# Load both texts
doc = Document("new_report.docx")
new_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())

# Source text from original
with open("original.txt", "r", encoding="utf-8") as f:
    old_text = f.read()

# Split into sentences
new_sents = [s.strip() for s in new_text.replace('。', '。\n').split('\n') if len(s.strip()) > 10]
old_sents = [s.strip() for s in old_text.replace('。', '。\n').split('\n') if len(s.strip()) > 10]

# Check each sentence
similar_count = 0
for s in new_sents:
    best = max(difflib.SequenceMatcher(None, s, os).ratio() for os in old_sents) if old_sents else 0
    if best > 0.7:
        similar_count += 1
        print(f"SIMILAR ({best:.0%}): {s[:80]}")

print(f"Similarity: {similar_count}/{len(new_sents)} = {similar_count/len(new_sents)*100:.1f}%")
# Target: <5%
```

### Content Reorganization Strategies

To break structural similarity with a source document:
- **Reverse chronological order** (newest → oldest building)
- **Feature-based grouping** instead of building-by-building (e.g., group by material type: stone finishes → metal work → flooring)
- **Comparison-first** (start with the contrast, then detail each)
- **Problem-oriented** (start with observed defects, then trace back to materials)
- **Interleave analysis** (don't save all comparison for the end — compare within each section)

See `references/report-rewriting-workflow.md` for a complete worked example of the anti-plagiarism pipeline with similarity targets.

---
