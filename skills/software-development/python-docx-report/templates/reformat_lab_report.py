#!/usr/bin/env python3
"""
Boilerplate: Reformatted Chinese academic report .docx
- Title page + TOC → from format reference
- Article title (宋体小二号加粗) + Author (楷体三号)
- Body: 宋体四号1.5倍行距, 首行缩进28pt
- Headings: L1-L3 bold, L4-L5 not bold
- Images preserved, captions centered (小四号)

Usage:
  python3 reformat_lab_report.py input.docx output.docx

Customize:  FONT_SONGTI, FONT_KAITI, sizes, article_title, author_info
"""

import docx
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml
import re
import os
import sys

# ============================================================
# Constants — MODIFY THESE for your report
# ============================================================
FONT_SONGTI = '宋体'
FONT_KAITI  = '楷体'
FONT_HEITI  = '黑体'

SIZE_XIAO_ER = Pt(18)    # 小二号 → article title
SIZE_SAN_HAO = Pt(16)    # 三号 → author name
S_SAN_HAO    = Pt(15)    # 小三号 → 实验报告大纲
SIZE_SI_HAO  = Pt(14)    # 四号 → body text
SIZE_XIAO_SI = Pt(12)    # 小四号 → captions, TOC

LINE_SPACING_15 = 1.5
INDENT_2CHAR = Pt(28)     # 2-char first-line indent for 四号

W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

# ============================================================
# Helpers
# ============================================================
def set_run_font(run, font_name=None, font_size=None, bold=None):
    if font_name:
        run.font.name = font_name
        rPr = run._element.find(qn('w:rPr'))
        if rPr is None:
            rPr = parse_xml(f'<w:rPr {nsdecls("w")}></w:rPr>')
            run._element.insert(0, rPr)
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            rFonts = parse_xml(f'<w:rFonts {nsdecls("w")}></w:rFonts>')
            rPr.insert(0, rFonts)
        rFonts.set(qn('w:eastAsia'), font_name)
        rFonts.set(qn('w:ascii'), font_name)
        rFonts.set(qn('w:hAnsi'), font_name)
    if font_size:
        run.font.size = font_size
    if bold is not None:
        run.font.bold = bold

def set_para_spacing(para, before=0, after=0, line_spacing=None):
    para.paragraph_format.space_before = Pt(before)
    para.paragraph_format.space_after = Pt(after)
    if line_spacing:
        para.paragraph_format.line_spacing = line_spacing

def format_para(para, font_name=FONT_SONGTI, font_size=SIZE_SI_HAO,
                bold=False, alignment=WD_ALIGN_PARAGRAPH.LEFT,
                space_before=0, space_after=4, line_spacing=LINE_SPACING_15,
                first_indent=None):
    para.alignment = alignment
    set_para_spacing(para, space_before, space_after, line_spacing)
    if first_indent is not None:
        para.paragraph_format.first_line_indent = first_indent
    for run in para.runs:
        set_run_font(run, font_name, font_size, bold)

def paragraph_has_drawing(para):
    """Check if paragraph contains an inline image (drawing element).
    Handles both direct <w:drawing> and mc:AlternateContent wrappers.
    Image-only paragraphs have no runs/text — check BEFORE blank-skip.
    """
    W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    for el in para._element.iter(f'{{{W_NS}}}drawing'):
        return True
    MC_NS = 'http://schemas.openxmlformats.org/markup-compatibility/2006'
    for alt in para._element.iter(f'{{{MC_NS}}}AlternateContent'):
        for fb in alt.iter(f'{{{MC_NS}}}Fallback'):
            for dr in fb.iter(f'{{{W_NS}}}drawing'):
                return True
    return False

# ============================================================
# Heading detection
# ============================================================
HEADING_RE = {
    1: re.compile(r'^[一二三四五六七八九十]+[、]'),
    2: re.compile(r'^（[一二三四五六七八九十]+）'),
    3: re.compile(r'^\d+\.'),   # English period, NOT dunhao
    4: re.compile(r'^（\d+）'),
    5: re.compile(r'^[①②③④⑤⑥⑦⑧⑨⑩]'),
}

def detect_heading_level(text):
    if not text:
        return 0
    text = text.strip()
    for level in range(1, 6):
        if HEADING_RE[level].match(text):
            return level
    return 0

# ============================================================
# Insert paragraph before reference
# ============================================================
def insert_para_before(ref_para, text='', font_name=FONT_SONGTI,
                        font_size=SIZE_SI_HAO, bold=False,
                        alignment=WD_ALIGN_PARAGRAPH.CENTER,
                        space_before=0, space_after=0, line_spacing=None):
    from docx.text.paragraph import Paragraph
    new_p = parse_xml(f'<w:p {nsdecls("w")}></w:p>')
    pPr = parse_xml(f'<w:pPr {nsdecls("w")}><w:jc w:val="center"/></w:pPr>')
    targets = {'left': 'left', 'center': 'center', 'right': 'right'}
    al = targets.get(alignment, 'left')
    pPr.find(qn('w:jc')).set(qn('w:val'), al)
    new_p.append(pPr)
    if text:
        r = parse_xml(f'<w:r {nsdecls("w")}><w:t xml:space="preserve">{text}</w:t></w:r>')
        new_p.append(r)
    ref_para._element.addprevious(new_p)
    wrapper = Paragraph(new_p, ref_para._parent)
    for r in wrapper.runs:
        set_run_font(r, font_name, font_size, bold)
    set_para_spacing(wrapper, space_before, space_after, line_spacing)
    wrapper.alignment = alignment
    return wrapper

# ============================================================
# Main reformat
# ============================================================
def reformat_report(input_path, output_path, article_title, author_info):
    print(f"\\nReformatting: {os.path.basename(input_path)}")
    doc = Document(input_path)
    all_paras = doc.paragraphs

    # === Phase 1: Format title page ===
    for i, para in enumerate(all_paras[:5]):
        text = para.text.strip()
        if '建筑结构' in text:
            format_para(para, FONT_SONGTI, SIZE_XIAO_ER, True,
                        WD_ALIGN_PARAGRAPH.CENTER, 0, 0)
        elif '实验报告' in text and len(text) < 10:
            format_para(para, FONT_SONGTI, SIZE_XIAO_ER, True,
                        WD_ALIGN_PARAGRAPH.CENTER, 0, 0)

    # Format student info table (楷体三号)
    for table in doc.tables:
        first = table.cell(0, 0).text.strip()
        if '班' in first or '姓名' in first or '学号' in first:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        para.alignment = WD_ALIGN_PARAGRAPH.LEFT
                        for run in para.runs:
                            set_run_font(run, FONT_KAITI, SIZE_SAN_HAO)
            break

    # === Phase 2: Format TOC section ===
    toc_mode = False
    for para in all_paras:
        text = para.text.strip()
        if text == '实验报告大纲':
            format_para(para, FONT_SONGTI, S_SAN_HAO, True,
                        WD_ALIGN_PARAGRAPH.CENTER, 12, 12)
            toc_mode = True
            continue
        if toc_mode and text and detect_heading_level(text) == 1:
            format_para(para, FONT_SONGTI, SIZE_XIAO_SI, False,
                        WD_ALIGN_PARAGRAPH.LEFT, 2, 2, None)
            para.paragraph_format.first_line_indent = Cm(1.5)

    # === Phase 3: Find body start and insert title + author ===
    first_l1 = -1
    second_l1 = -1
    for i, para in enumerate(all_paras):
        if detect_heading_level(para.text.strip()) == 1:
            if first_l1 == -1:
                first_l1 = i
            else:
                second_l1 = i
                break
    body_start = second_l1 if second_l1 > 0 else first_l1

    if body_start > 0:
        ref = all_paras[body_start]
        insert_para_before(ref, '', Pt(14), False, WD_ALIGN_PARAGRAPH.LEFT)
        insert_para_before(ref, author_info, FONT_KAITI, SIZE_SAN_HAO, False,
                           WD_ALIGN_PARAGRAPH.CENTER, 6, 6)
        insert_para_before(ref, article_title, FONT_SONGTI, SIZE_XIAO_ER, True,
                           WD_ALIGN_PARAGRAPH.CENTER, 12, 0)

    # === Phase 4: Format body paragraphs ===
    all_paras = doc.paragraphs
    title_idx = next((i for i, p in enumerate(all_paras)
                      if p.text.strip() == article_title), -1)
    if title_idx < 0:
        print("ERROR: article title not found")
        return None

    img_count = body_count = 0
    for i in range(title_idx, len(all_paras)):
        para = all_paras[i]
        text = para.text.strip()

        if i == title_idx or text == author_info:
            continue

        # 1. Image detection (BEFORE blank-skip!)
        if paragraph_has_drawing(para):
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_para_spacing(para, 6, 6, LINE_SPACING_15)
            img_count += 1
            continue

        # 2. Skip blanks
        if not text:
            continue

        # 3. Image captions
        if re.match(r'^[\\u4e00-\\u9fff\\s]+\\s*图\\d+', text):
            format_para(para, FONT_SONGTI, SIZE_XIAO_SI, False,
                        WD_ALIGN_PARAGRAPH.CENTER, 0, 6, LINE_SPACING_15)
            continue

        # 4. Heading detection
        level = detect_heading_level(text)
        if level == 1:
            format_para(para, FONT_SONGTI, SIZE_SI_HAO, True,
                        WD_ALIGN_PARAGRAPH.LEFT, 12, 4, LINE_SPACING_15)
            para.paragraph_format.first_line_indent = Pt(0)
        elif level == 2:
            format_para(para, FONT_SONGTI, SIZE_SI_HAO, True,
                        WD_ALIGN_PARAGRAPH.LEFT, 8, 4, LINE_SPACING_15, INDENT_2CHAR)
        elif level == 3:
            format_para(para, FONT_SONGTI, SIZE_SI_HAO, True,
                        WD_ALIGN_PARAGRAPH.LEFT, 6, 4, LINE_SPACING_15, INDENT_2CHAR)
        elif level == 4:
            format_para(para, FONT_SONGTI, SIZE_SI_HAO, False,
                        WD_ALIGN_PARAGRAPH.LEFT, 4, 4, LINE_SPACING_15, INDENT_2CHAR)
        elif level == 5:
            format_para(para, FONT_SONGTI, SIZE_SI_HAO, False,
                        WD_ALIGN_PARAGRAPH.LEFT, 4, 4, LINE_SPACING_15, INDENT_2CHAR)
        elif '指导老师评语' in text or '实验成绩' in text:
            format_para(para, FONT_SONGTI, SIZE_SI_HAO, True,
                        WD_ALIGN_PARAGRAPH.LEFT, 12, 4, LINE_SPACING_15)
        else:
            format_para(para, FONT_SONGTI, SIZE_SI_HAO, False,
                        WD_ALIGN_PARAGRAPH.LEFT, 0, 0, LINE_SPACING_15, INDENT_2CHAR)
            body_count += 1

    doc.save(output_path)
    print(f"  ✓ Saved: {output_path} ({body_count} body paras, {img_count} images)")
    return output_path


# ============================================================
# Command-line entry point
# ============================================================
if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python reformat_lab_report.py <input.docx> <output.docx>")
        sys.exit(1)
    # Edit these for your report:
    ARTICLE_TITLE = '报告题目（请替换）'
    AUTHOR_INFO = '姓名  学号（请替换）'
    reformat_report(sys.argv[1], sys.argv[2], ARTICLE_TITLE, AUTHOR_INFO)
