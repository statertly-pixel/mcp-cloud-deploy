# python-docx Patterns: Report Creation with Embedded Images

## Common Workflow: PDF Source → New .docx Report

### When to Use
- You need to rewrite/reformat a report from an existing PDF or template
- The report needs embedded photos, formatted headings, author metadata
- You're working in a Chinese academic context (宋体 font, 风景园林 major, experimental reports)

### Step-by-Step

#### 1. Extract Source Text
```bash
# From PDF (text-based)
pdftotext "source.pdf" "source.txt"

# From PDF (via Python if pdftotext not available)
python -c "
import pymupdf
doc = pymupdf.open('source.pdf')
for page in doc:
    text = page.get_text()
    if text.strip():
        print(text)
"

# From old .doc format
antiword -m UTF-8 "template.doc" > template.txt
```

#### 2. Build the New .docx

```python
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
import os

doc = Document()
style = doc.styles['Normal']
style.font.name = '宋体'
style.font.size = Pt(12)

# --- Cover Page ---
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('《报告标题》')
run.bold = True
run.font.size = Pt(22)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('实验报告')
run.bold = True
run.font.size = Pt(22)

doc.add_paragraph()  # spacer

# Metadata table
table = doc.add_table(rows=5, cols=2)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
info = [
    ('班    级：', '24级风景园林1班'),
    ('姓    名：', '填写姓名'),
    ('学    号：', '填写学号'),
    ('指导老师：', '填写老师'),
    ('实验时间：', '2026年X月X日'),
]
for i, (k, v) in enumerate(info):
    table.cell(i, 0).text = k
    table.cell(i, 1).text = v
    for cell in table.rows[i].cells:
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for run in paragraph.runs:
                run.font.size = Pt(14)

doc.add_page_break()

# --- Body Sections ---
p = doc.add_paragraph()
run = p.add_run('一、实验目的')
run.bold = True
run.font.size = Pt(14)

doc.add_paragraph('正文内容从这里开始……')

# --- Embed Image ---
def add_image_with_caption(doc, img_path, caption, width=Inches(4.5)):
    """Add a centered image with italic caption below it."""
    if not os.path.exists(img_path):
        print(f"WARNING: Image not found: {img_path}")
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(img_path, width=width)
    
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run2 = p2.add_run(caption)
    run2.font.size = Pt(10)
    run2.italic = True

# Example: embed all jpg images from a folder
img_dir = "C:/Users/state/Desktop/素材文件夹"
images = sorted([os.path.join(img_dir, f) for f in os.listdir(img_dir) if f.endswith('.jpg')])
for idx, img_path in enumerate(images):
    add_image_with_caption(doc, img_path, f'图{idx+1} 建筑外观及材料构造', Inches(5))

# --- Save ---
output = "C:/Users/state/Desktop/报告_姓名学号.docx"
doc.save(output)
print(f"Saved: {output}")
```

### Key Patterns

| Task | Code |
|------|------|
| Set Chinese font | `style.font.name = '宋体'` |
| Bold heading | `run.bold = True` |
| Font size | `run.font.size = Pt(14)` |
| Center align | `p.alignment = WD_ALIGN_PARAGRAPH.CENTER` |
| Page break | `doc.add_page_break()` |
| Embed image at width | `run.add_picture(path, width=Inches(4.5))` |
| Metadata table | `doc.add_table(rows=N, cols=2)` |
| Spacer paragraph | `doc.add_paragraph()` |

### Pitfalls

1. **python != python3**: On Windows (git-bash), `python` may be 3.11 (with docx) while `python3` is 3.14 (without). Check with `python -c "import docx"` before running.
2. **Image paths**: Use forward slashes or raw strings on Windows: `"C:/Users/.../image.jpg"` or `r"C:\Users\...\image.jpg"`
3. **Large images resize**: Always specify `width=` for images to avoid multi-MB docx files from high-res phone photos. `Inches(4.5)` is good for A4 reports.
4. **.doc vs .docx**: `python-docx` only handles `.docx`. Use `antiword` or LibreOffice conversion for old `.doc` files.
5. **Chinese encoding**: When reading text from PDFs, ensure the extracted text retains Chinese characters. `pymupdf.get_text()` handles this; `pdftotext` with default options also works.

### Real Example: Building Materials Report

This pattern was used to create two "建筑结构与材料实验报告" (Building Structure & Materials Lab Reports):

- **Report 1**: Campus buildings comparison (Teaching Bldg 1 / Library / New Teaching Bldg 7) — 22 pages of content, 5 embedded photos
- **Report 2**: Off-campus buildings (Hotel / Science Education Bldg) — 19 pages of content, 6 embedded photos

Both followed the same template structure: cover page → outline → 目的 → 调研内容 → 结果分析 → 结论与建议 → 课程总结 → 评语 → 成绩
