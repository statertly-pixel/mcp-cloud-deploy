---
name: python-docx-report
description: Format and reformat Word documents (.docx) using python-docx — Chinese academic reports, lab reports, theses. Covers font handling (宋体/楷体/黑体), heading hierarchy, image preservation, line spacing, and page setup.
tags:
  - python-docx
  - docx
  - word
  - chinese
  - academic-formatting
  - report
---

# python-docx-report

Use python-docx to create or reformat Word documents programmatically. This skill focuses on **Chinese academic document formatting** — the conventions, font handling, and pitfalls are specific to .docx files with CJK text.

---

## When to Use

- User asks to reformat a .docx lab report / thesis / paper with specific Chinese formatting rules
- User provides a format reference file (格式.doc or .docx) and wants all content reformatted to match
- User asks to CREATE a .docx training report / 实习报告 / 劳动实践报告 from scratch (esp. architecture/landscape students)
- Need to batch-process multiple .docx files with consistent formatting
- Need to extract images from .docx and re-insert them in a reformatted document
- Need to preserve inline images while modifying paragraph formatting

## Prerequisites: reading Chinese reference materials

Before generating a report, you may need to extract content from Chinese reference files:

- **.doc files** (legacy): Use `antiword` (available in git-bash/MSYS2)
- **.docx files**: Use `python-docx`
- **Scanned PDFs** (image-based): Use `vision_analyze` on rendered pages — see `references/scanned-chinese-pdf-ocr.md`
- **Files with Chinese names**: Copy to temp with ASCII names to avoid path issues — see Pitfall 10

## CRITICAL: Deliver .docx NOT HTML

**Chinese architecture/landscape students want .docx Word documents, NOT HTML.** If the user asks for a report/实习报告, generate .docx with python-docx directly. Never offer HTML as a final delivery — HTML-to-Word conversion creates cascading formatting problems and the user will reject it.

When the user has provided CAD素材 in directories, use PyMuPDF (`python3`) to render PDFs to PNG, PIL (`python`) to crop, and python-docx (`python`) to assemble the final document.

---

## Key Techniques

### 1. Opening and modifying in-place (preserves images)

```python
from docx import Document
doc = Document(input_path)
# Modify paragraphs, then save as a new file
doc.save(output_path)
```

This approach preserves all images, tables, and inline shapes from the original document.

### 2. Setting Chinese fonts (eastAsia)

python-docx's `run.font.name` sets the western font only. For CJK text, you MUST set the `eastAsia` attribute on `w:rFonts`:

```python
from docx.oxml.ns import qn
from docx.oxml import parse_xml

NSM = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

def set_run_font(run, font_name, font_size=None, bold=None):
    run.font.name = font_name
    if font_size:
        run.font.size = font_size
    if bold is not None:
        run.bold = bold
    rPr = run._element.find(qn('w:rPr'))
    if rPr is None:
        rPr = parse_xml('<w:rPr xmlns:w="' + NSM + '"></w:rPr>')
        run._element.insert(0, rPr)
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = parse_xml('<w:rFonts xmlns:w="' + NSM + '"/>')
        rPr.insert(0, rFonts)
    rFonts.set(qn('w:eastAsia'), font_name)
    rFonts.set(qn('w:ascii'), font_name)
    rFonts.set(qn('w:hAnsi'), font_name)
```
```

### 3. Chinese font-size map

| Chinese size | English | Points |
|-------------|---------|--------|
| 小二号 | Small 2 | 18pt |
| 三号 | 3 | 16pt |
| 小三号 | Small 3 | 15pt |
| 四号 | 4 | 14pt |
| 小四号 | Small 4 | 12pt |
| 五号 | 5 | 10.5pt |

### 3b. Formatting rules by report type

Different Chinese report types have different formatting standards. Set these at the top of your script:

| Report type | Heading | Body | Line spacing (heading) | Line spacing (body) |
|-------------|---------|------|:----------------------:|:-------------------:|
| 实验报告 (lab report) | 四号(14pt) Bold 宋体 | 四号(14pt) 宋体 | 1.5 | 1.5 |
| 劳动实践报告 (labor practice) | 四号(14pt) Bold 宋体 | 小四号(12pt) 宋体 | 1.5 | 1.25 |
| 毕业论文 (thesis) | 三号(16pt) Bold 宋体 | 小四号(12pt) 宋体 | 1.5 | 1.5 |

Access via constants at script start:

```python
# For 劳动实践报告:
HEADING_SIZE = Pt(14); HEADING_BOLD = True
BODY_SIZE = Pt(12); BODY_LINE_SPACING = 1.25
HEADING_LINE_SPACING = 1.5
```

This avoids hardcoding magic numbers and makes switching between report types trivial.

### 4. First-line indent for CJK text

Standard 首行缩进 = 2 characters of the body font size:

```python
from docx.shared import Pt
# For 四号 (14pt) body text:
para.paragraph_format.first_line_indent = Pt(28)   # 2 × 14pt
```

Alternatively use `Cm(0.74)` for 四号 or `Pt(28)`.

### 5. Heading hierarchy in Chinese academic documents

| Level | Format | Chinese | Bold? |
|-------|--------|---------|:-----:|
| 1 | Number + Chinese dunhao | 一、二、三、 | ✅ Bold |
| 2 | Parenthesized Chinese | （一）（二）（三） | ✅ Bold |
| 3 | Arabic + period (NOT dunhao) | 1. 2. 3. | ✅ Bold |
| 4 | Parenthesized Arabic | （1）（2）（3） | ❌ Not bold |
| 5 | Circled digits | ①②③ | ❌ Not bold |

**Critical detail**: Level 3 uses an **English period (`.`)** not a Chinese dunhao (`、`). The regex to detect it:

```python
import re
re.match(r'^\d+\.', text)   # correct
# NOT r'^\d+、'             # wrong - that's Chinese dunhao
```

### 6. Detecting inline images (drawings)

Images in .docx are stored as `<w:drawing>` elements inside runs. **Always check for drawings BEFORE skipping blank paragraphs**, because image-only paragraphs have no run text:

\`\`\`python
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

def paragraph_has_drawing(para):
    """Check if paragraph contains an inline image (drawing element).
    Handles both direct <w:drawing> and mc:AlternateContent wrappers.
    """
    # Direct w:drawing
    for el in para._element.iter(f'{{{W_NS}}}drawing'):
        return True
    # mc:AlternateContent → w:drawing (some docx generators)
    MC_NS = 'http://schemas.openxmlformats.org/markup-compatibility/2006'
    for alt in para._element.iter(f'{{{MC_NS}}}AlternateContent'):
        for fb in alt.iter(f'{{{MC_NS}}}Fallback'):
            for dr in fb.iter(f'{{{W_NS}}}drawing'):
                return True
    return False

# In your loop:
for para in all_paras:
    # CHECK FIRST:
    if paragraph_has_drawing(para):
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # Remove any bullet/numbering from image paragraphs
        pPr = para._element.find(qn('w:pPr'))
        if pPr is not None:
            for child in list(pPr):
                if child.tag in [qn('w:numPr'), qn('w:buFont'), qn('w:buChar')]:
                    pPr.remove(child)
        continue

    # THEN skip blanks:
    if not para.text.strip():
        continue
\`\`\`

Some docx generators (especially older Word versions or WPS) use `<mc:AlternateContent>` wrappers around `<w:drawing>` instead of placing them directly. The `mc:AlternateContent` fallback check handles this case. The bullet/numbering removal prevents auto-numbered lists from attaching to image paragraphs.

### 7. Inserting paragraphs at specific positions

Use XML `addprevious()` to insert before a reference paragraph:

```python
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

def insert_para_before(ref_para, text='', font_name='宋体',
                        font_size=Pt(14), bold=False,
                        alignment=WD_ALIGN_PARAGRAPH.CENTER):
    new_p = parse_xml('<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"></w:p>')
    # Add properties...
    ref_para._element.addprevious(new_p)
    # Wrap and format...
    from docx.text.paragraph import Paragraph
    wrapper = Paragraph(new_p, ref_para._parent)
    return wrapper
```

### 8. Formatting table cells (student info tables)

Tables with student info (班级、姓名、学号) are common in Chinese lab reports. Detect them by checking the first cell's text, then apply formatting to all cells:

```python
for table in doc.tables:
    first = table.cell(0, 0).text.strip()
    if '班' in first or '姓名' in first or '学号' in first:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for run in para.runs:
                        set_run_font(run, '楷体', Pt(16))   # 楷体三号
```

The label cells (左列) and value cells (右列) are in the same table — apply uniform formatting to both. Use `楷体三号` for typical lab report info tables.

### 9. Image Deduplication for Multi-Case Reports (AVOID REUSE)

When a report contains multiple case studies (e.g. 6 x 实训 in 实习报告), **each image file must be unique**. The user WILL notice reuse across cases. Verify with MD5 checksums before finalizing:

```python
from hashlib import md5
import os

image_hashes = {}
for case_name, img_path in image_assignments.items():
    if not os.path.exists(img_path):
        continue
    with open(img_path, 'rb') as f:
        h = md5(f.read()).hexdigest()
    if h in image_hashes:
        print(f"DUPLICATE: {case_name} = {image_hashes[h]}")
    image_hashes[h] = case_name
```

**Common reuse trap** (user-corrected pattern): using the same coffee shop exterior rendering for both 实训二 (书吧) and 实训六 (咖啡厅). Assign each case images from DIFFERENT source directories. The 咖啡厅 has 2 images (exterior + interior) — use exterior for one case, interior for another, NEVER both in the same case if you need images for two different cases.

Also: when cropping CAD preview images, crop to a SINGLE element (e.g. one pavilion), not a multi-element composite. The user will complain if you insert the whole composite with watermarks.

### 10. Location Simplification

Chinese architecture students want locations simplified to city-only. Apply uniformly to ALL case locations in实习报告:

```python
fixes = ['儋州市中兴公园','儋州市兰洋镇','儋州市那大镇公园',
         '海口市国兴大道商业区','海口市万绿园','海口市骑楼老街']
for para in doc.paragraphs:
    for run in para.runs:
        for old in fixes:
            if old in run.text:
                run.text = run.text.replace(old, old[:3])
```

Always apply this as a post-processing pass after generating the .docx, so the generation code stays clean and location changes are centralized.

### 11. PDF-Rendered CAD Workflow (fitz → PIL → docx)

When inserting CAD drawings from PDF files into a .docx report:

```bash
# Step 1: Render PDF to PNG (use python3 for fitz)
python3 -c "
import fitz
doc = fitz.open('施工图.pdf')
page = doc[0]
pix = page.get_pixmap(matrix=fitz.Matrix(4, 4))
pix.save('full_page.png')"

# Step 2: Crop with PIL (use python for PIL, not python3)
python -c "
from PIL import Image
img = Image.open('full_page.png')
cropped = img.crop((left_px, top_px, right_px, bottom_px))
cropped.save('cropped.png')"
```

Crop coordinates: use vision_analyze on the full-page render to determine percentage-based boundaries, then convert to pixels.

**Pitfall**: `cv2.imread()` fails on paths with Chinese characters. Use PIL as the reader bridge. The `python3` Hermes venv often has broken PIL/_imaging — always use system `python` for PIL operations. Use `python3` for PyMuPDF (fitz) since that works in the venv.

---

## Common Pitfalls

## Common Pitfalls

1. **Drawing detection before blank-skip**: The #1 bug. Image-only paragraphs have no text. If you `if not text: continue` first, you skip all images. Check for drawings first.

2. **eastAsia font must be set explicitly**: `run.font.name = '宋体'` alone does NOT work for CJK characters. Without setting `w:eastAsia`, the text renders in the default font (often Calibri or Times New Roman) in Word.

3. **Line spacing units**: `1.5倍行距` = `paragraph_format.line_spacing = 1.5` (float, not Pt). Setting `Pt(1.5)` would be wrong.

4. **Page size defaults**: python-docx defaults to US Letter. For Chinese academic reports, set A4:
   ```python
   section.page_width = Cm(21)
   section.page_height = Cm(29.7)
   section.left_margin = Cm(3.17)
   section.right_margin = Cm(3.17)
   section.top_margin = Cm(2.54)
   section.bottom_margin = Cm(2.54)
   ```

5. **Modifying in-place vs creating from scratch**: If the original has images, tables, or complex formatting, ALWAYS open the original and modify in-place rather than creating a new Document() — the latter loses all embedded images.

6. **TOC entries that look like headings**: In Chinese reports, both the Table of Contents and the body start with lines like "一、实验目的". The TOC entries appear before the body. Use occurrence counting (first = TOC, second = body) to distinguish them.

7. **Image reuse in multi-case reports** (#1 user-corrected issue): It is very easy to accidentally use the same image file for two different case studies. Figure captions may differ but the images are identical. Always run the MD5 deduplication check (section 9) before finalizing. When the user has素材 in multiple directories, assign each case from a different directory.

8. **Chinese curly quotes (U+201C/U+201D) in Python source strings**: If your .py script contains Chinese curly double quotes inside Python string literals, Python's parser will misinterpret them as string delimiters. **Always use escaped unicode** or avoid curly quotes entirely:

   ```python
   # WRONG -- SyntaxError:
   text = "他说"你好"然后走了"
   
   # RIGHT -- use \u escaped:
   text = "他说\u201c你好\u201d然后走了"
   
   # OR -- use corners/guillemets instead:
   text = "他说【你好】然后走了"
   ```

   Same applies to em-dashes (U+2014 -> \u2014). The safest approach: write the full script using direct Chinese text, then run a post-processing step that replaces these characters with their unicode escapes before running.

9. **`nsdecls` may not exist in older python-docx**: python-docx 1.2.0 (system python on Windows) does not export `nsdecls` from `docx.oxml`. Use a direct namespace constant instead:
   ```python
   NSM = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
   rPr = parse_xml('<w:rPr xmlns:w="' + NSM + '"></w:rPr>')
   # Instead of:
   # from docx.oxml import nsdecls
   # rPr = parse_xml(f'<w:rPr {nsdecls("w")}></w:rPr>')  # fails on 1.2.0
   ```
   When writing a self-contained script, ALWAYS define `NSM` at the top and use string concatenation rather than `nsdecls()`. This ensures the script works on any python-docx version.

10. **Chinese filenames in paths**: Windows paths with Chinese characters (e.g. `劳动实践报告模版2026(1).doc`) can fail in both bash and python-docx. Copy files to a temp directory with ASCII-only names before processing:
    ```python
    import shutil, os
    src = r"C:\Users\user\Desktop\劳动实践报告模版2026(1).doc"
    dst = r"C:\Users\user\AppData\Local\Temp\template.doc"
    shutil.copy2(src, dst)
    ```
    Then open `dst` instead. This avoids MSYS path encoding issues and utf-8 BOM problems in python-docx.

---

## Workflow

### Document sections (top to bottom)

A typical Chinese lab report .docx has three sections that all need formatting:

| Section | Content | Key formatting |
|---------|---------|---------------|
| **Title page** | 《建筑结构与材料》+ 实验报告 + student info table | Title: 宋体小二号加粗 centered; Table: 楷体三号 |
| **Table of Contents** | 实验报告大纲 heading + L1 entries | Heading: 宋体小三号加粗; Entries: 宋体小四号 |
| **Body** | Article title → Author → Body content | Title: 宋体小二号加粗; Author: 楷体三号; Body: 宋体四号1.5倍行距 |

### Step-by-step

1. **Analyze original** → Open the docx and print paragraph texts + styles to understand the flow.
2. **Format title page** → Apply font/size/bold to the first few paragraphs. Find and format the student info table using cell text detection (look for `班级`, `姓名`, `学号`).
3. **Format 实验报告大纲** → Apply 宋体小三号加粗 to the heading, 宋体小四号 to TOC entries.
4. **Find body start** → Scan for the **second** occurrence of a Level-1 heading (first = TOC, second = body):
   ```python
   first_l1 = second_l1 = -1
   for i, p in enumerate(paras):
       if detect_heading_level(p.text.strip()) == 1:
           if first_l1 == -1: first_l1 = i
           else: second_l1 = i; break
   body_start = second_l1 if second_l1 > 0 else first_l1
   ```
5. **Insert article title + author** → Before the body start paragraph, add (in this order):
   - 文章题目: 宋体小二号(18pt) 加粗 居中
   - 作者信息: 楷体 三号(16pt) 居中
   - (one blank line)
6. **Format each body paragraph** → Classify as heading (L1-L5), body text, image, or caption. Apply correct font/size/bold/indent/line-spacing using `format_para()`.
7. **Save as copy** → Never overwrite the original. Use `_已排版.docx` suffix.

---

---

## Generating a Training Report From Scratch (实习报告)

When the user asks you to **create** (not reformat) a Chinese training report / 实习报告 as a .docx, follow this pattern. The report contains a cover page, multiple case studies with CAD images, analysis, and signature sections.

### User Preference: .docx NOT HTML

If the user asks for a Word document, **do not generate HTML**. Generate .docx directly with python-docx. HTML-to-Word conversion always introduces formatting and image problems. Use the system `python` (not `python3` from a venv) if the venv's PIL/numpy is broken.

### Image with caption helper (italic grey centered)

```python
def add_image_with_caption(doc, img_path, caption, width=Cm(14)):
    \"\"\"Insert image centered with styled caption below.\"\"\"
    if not os.path.exists(img_path):
        add_para(doc, f\"[图片未找到: {img_path}]\", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_img.add_run()
    r.add_picture(img_path, width=width)
    p_img.paragraph_format.line_spacing = 1.0
    if caption:
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = p_cap.add_run(caption)
        set_font(rc, "宋体", 9)  # 小五号
        rc.font.color.rgb = RGBColor(0x55, 0x55, 0x55)  # grey
        rc.italic = True
        p_cap.paragraph_format.line_spacing = 1.0
```

### Full generation script pattern

```python
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import parse_xml

NSM = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

OUTPUT = r"C:\Users\user\Desktop\报告.docx"

def set_font(run, name_cn="宋体", size=12, bold=False):
    """Set BOTH western and CJK fonts on a run."""
    run.font.name = name_cn
    run.font.size = Pt(size)
    run.bold = bold
    rPr = run._element.find(qn('w:rPr'))
    if rPr is None:
        rPr = parse_xml('<w:rPr xmlns:w="' + NSM + '"></w:rPr>')
        run._element.insert(0, rPr)
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = parse_xml('<w:rFonts xmlns:w="' + NSM + '"/>')
        rPr.insert(0, rFonts)
    rFonts.set(qn('w:eastAsia'), name_cn)

def add_para(doc, text, size=12, bold=False, align=None, indent=None):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(2)
    if indent:
        pf.first_line_indent = indent
    run = p.add_run(text)
    set_font(run, "宋体", size, bold)
    return p

def add_image(doc, path, caption="", width_cm=14):
    """Insert an image centered with optional caption."""
    if not os.path.exists(path):
        add_para(doc, f"[Image not found: {path}]", size=9, align=WD_ALIGN_PARAGRAPH.CENTER)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    r.add_picture(path, Cm(width_cm))
    if caption:
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = pc.add_run(caption)
        set_font(rc, "宋体", 9)
```

### Cover page pattern (实习报告 / 实验报告)

```python
# Page setup
sec = doc.sections[0]
sec.page_width = Cm(21); sec.page_height = Cm(29.7)
for m in ["left_margin","right_margin","top_margin","bottom_margin"]:
    setattr(sec, m, Cm(2.5))

# Spacer lines + title
for _ in range(7):
    add_para(doc, "", size=12)
add_para(doc, "《课程名称》", size=22, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
add_para(doc, "实 习 报 告", size=20, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)

# Student info table (5 rows: 班级/姓名/学号/指导老师/实验时间)
table = doc.add_table(rows=5, cols=2)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, (label, val) in enumerate([
    ("班级：", "_____________________"),
    ("姓名：", "_____________________"),
    ("学号：", "_____________________"),
    ("指导老师：", "_____________________"),
    ("实验时间：", "_____________________"),
]):
    for j, (txt, al) in enumerate([
        (label, WD_ALIGN_PARAGRAPH.RIGHT),
        (val, WD_ALIGN_PARAGRAPH.LEFT)
    ]):
        cell = table.cell(i, j)
        p = cell.paragraphs[0]; p.alignment = al
        r = p.add_run(txt); set_font(r, "宋体", 14)
    # Bottom border only on value column
    tc = table.cell(i, 1)._element
    tcPr = tc.find(qn('w:tcPr'))
    if tcPr is None:
        tcPr = parse_xml('<w:tcPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"></w:tcPr>')
        tc.insert(0, tcPr)
    tcPr.append(parse_xml(
        '<w:tcBorders xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '</w:tcBorders>'))
```

### Cover page pattern (劳动实践报告 — alternative)

劳动实践报告 cover pages often differ from 实习报告. Use **underline** on value text (not bottom-border on cells) and a **two-column table with right-aligned labels**:

```python
from docx.enum.table import WD_TABLE_ALIGNMENT

# Blank spacer
for _ in range(3):
    add_para(doc, "", size=12)

# Main title
add_para(doc, "本  科  生  劳  动  实  践  报  告", size=22, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)

for _ in range(6):
    add_para(doc, "", size=12)

# Info table with underline values
cover_items = [
    ("学    院：", "海南大学热带农林学院"),
    ("学生姓名：", "郭一迪"),
    ("专    业：", "风景园林"),
    ("学    号：", "20243002869"),
    ("年    级：", "2024级"),
    ("指导教师：", ""),
]

table = doc.add_table(rows=len(cover_items), cols=2)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.columns[0].width = Cm(4)
table.columns[1].width = Cm(8)

for i, (label, value) in enumerate(cover_items):
    # Label cell -- right aligned
    c0 = table.cell(i, 0)
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r0 = p0.add_run(label)
    set_font(r0, "宋体", 14)
    p0.paragraph_format.line_spacing = 2.0

    # Value cell -- left aligned with underline
    c1 = table.cell(i, 1)
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r1 = p1.add_run(value)
    set_font(r1, "宋体", 14)
    r1.underline = True  # underline the value text
    p1.paragraph_format.line_spacing = 2.0

# Date centered below
for _ in range(3):
    add_para(doc, "", size=12)
add_para(doc, "2026年7月", size=14, align=WD_ALIGN_PARAGRAPH.CENTER)
```

### Inserting CAD images from downloaded素材

When the user has a素材 directory with CAD exports, crop drawings from PDFs using PyMuPDF (fitz), then insert them:

```python
import fitz, os
pdf = r"D:\素材\施工图.pdf"
doc = fitz.open(pdf)
page = doc[0]
mat = fitz.Matrix(4, 4)  # 4x = ~400 DPI
pix = page.get_pixmap(matrix=mat)
pix.save("temp_full_page.png")

# Crop with PIL if needed (use system python not venv python3)
from PIL import Image
img = Image.open("temp_full_page.png")
cropped = img.crop((left, top, right, bottom))
cropped.save("cropped_plan.png")
```

### Important: system `python` vs `python3`

The Hermes venv (`python3`) often has broken `PIL`/_imaging. The system `python` (not `python3`) typically has working PIL. Use:

```bash
# Check first
python -c "from PIL import Image; print('ok')"
python3 -c "from PIL import Image; print('ok')"  # may fail

# Use working one for image ops
python -c "from PIL import Image; ..."  # system python
# But use python3 for fitz (PyMuPDF) if PIL not needed
python3 -c "import fitz; ..."
```

---

## Supporting Files

- `references/font-size-conversion.md` — Chinese font size reference
- `references/image-detection.md` — Drawing detection in docx paragraphs
- `references/scanned-chinese-pdf-ocr.md` — Using vision_analyze to OCR scanned Chinese PDFs
- `templates/reformat_lab_report.py` — boilerplate reformatting script
- `templates/training_report_structure.py` — full 实习报告 generation skeleton (cover + 6 cases + summary + grade section)

---

## Generating a Labor Practice Report From Scratch (劳动实践报告)

劳动实践报告 is a distinct report type with its own structure and formatting rules. Use this pattern:

### Structure

A 劳动实践报告 has three sections after the cover page:

| Section | Content | Photo placement |
|---------|---------|----------------|
| **一、实践目的、要求** | Objectives (industry background, skill goals, labor spirit) + Requirements (attitude, safety, documentation) | None |
| **二、实习主要内容** | Detailed field trip account organized by theme — insert photos inline with captions | 6-8 photos throughout |
| **三、实习总结** | 800+ word reflection connecting practice to theory | None (at end) |

### Formatting rules specific to 劳动实践报告

| Element | Font | Size | Bold | Line spacing | First indent |
|---------|------|:----:|:----:|:------------:|:------------:|
| 一级标题 (一、) | 宋体 | 四号(14pt) | ✅ | 1.5 | None |
| 二级标题 (（一）) | 宋体 | 四号(14pt) | ✅ | 1.5 | None |
| 正文 body | 宋体 | 小四号(12pt) | ❌ | 1.25 | 24pt (2字符) |
| 图片居中 | — | — | — | 1.0 | None |
| 图注 caption | 宋体 | 小五号(9pt) italic grey | ❌ | 1.0 | None |

### Content depth per theme

For field trips like 云舍松涛 (agricultural tourism complex), organize 实习主要内容 as three themes:

1. **农文旅融合** (Agriculture-Culture-Tourism): Industry integration model, crop landscapes, spatial design connecting production to tourism
2. **康养景观** (Health & Wellness Landscape): Water features for microclimate, healing gardens, zen design, sensory plant palette
3. **园艺疗法** (Horticultural Therapy): Multi-sensory planting (visual/olfactory/tactile), labor-as-therapy, community garden maintenance

Each theme should reference:
- On-site observations (describe specific elements from photos)
- Industry trends from the "十五五" report (link to macro context)
- Personal reflection (connect to professional growth)

---
