#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Template: 风景园林建筑设计实训报告生成脚本
Usage:
  1. Adjust OUTPUT path and IMAGE paths
  2. python training_report_structure.py
  3. Open the .docx on Desktop
"""

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import parse_xml
import os

# ===== CONFIG =====
OUTPUT = r"C:\Users\state\Desktop\风景园林建筑设计实训报告.docx"
NSM = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

# ===== IMAGE PATHS (update these) =====
IMGS = {
    "garden": r"D:\path\to\景观亭_单体.png",
    "bookbar": r"D:\path\to\效果图 (2).jpg",
    "villa_plan": r"D:\path\to\一层平面图.png",
    "villa_render": r"D:\path\to\外观效果图.jpg",
    "toilet_plan": r"D:\path\to\公厕平面图.jpg",
    "toilet_elev": r"D:\path\to\公厕立面图.jpg",
    "toilet_render": r"D:\path\to\公厕效果图.jpg",
    "exhibition": r"D:\path\to\景观水景节点.jpg",
    "cafe_ext": r"D:\path\to\效果图 (1).jpg",
    "cafe_int": r"D:\path\to\效果图 (2).jpg",
}


# ===== HELPERS =====
def set_font(run, name="宋体", size=12, bold=False):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    e = run._element
    rPr = e.find(qn('w:rPr'))
    if rPr is None:
        rPr = parse_xml('<w:rPr xmlns:w="' + NSM + '"></w:rPr>')
        e.insert(0, rPr)
    rf = rPr.find(qn('w:rFonts'))
    if rf is None:
        rf = parse_xml('<w:rFonts xmlns:w="' + NSM + '"/>')
        rPr.insert(0, rf)
    rf.set(qn('w:eastAsia'), name)


def add_p(doc, text, size=12, bold=False, align=None, indent=None,
          spacing=None):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = spacing or 1.5
    pf.space_after = Pt(2)
    if indent:
        pf.first_line_indent = indent
    if text:
        r = p.add_run(text)
        set_font(r, "宋体", size, bold)
    return p


def add_img(doc, path, caption="", w=14):
    if not os.path.exists(path):
        add_p(doc, "[缺少图片]", size=9, align=WD_ALIGN_PARAGRAPH.CENTER)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    r.add_picture(path, Cm(w))
    if caption:
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = pc.add_run(caption)
        set_font(rc, "宋体", 9)


def pair_img(doc, p1, p2, cap1="", cap2=""):
    """Two images side by side"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run(); r1.add_picture(p1, Cm(7))
    r2 = p.add_run("    ")
    r3 = p.add_run(); r3.add_picture(p2, Cm(7))
    if cap1 or cap2:
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = pc.add_run(cap1 + "              " + cap2)
        set_font(rc, "宋体", 9)


# ===== MAIN =====
def main():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(3.17)
    sec.right_margin = Cm(3.17)

    # --- COVER ---
    for _ in range(6):
        add_p(doc, "", size=12)
    add_p(doc, "本  科  生  实  习  报  告", size=22, bold=True,
          align=WD_ALIGN_PARAGRAPH.CENTER)
    for _ in range(5):
        add_p(doc, "", size=12)

    # Student info table (5 rows, bottom-border only)
    table = doc.add_table(rows=5, cols=2)
    table.alignment = 1  # WD_TABLE_ALIGNMENT.CENTER
    for i, (label, val) in enumerate([
        ("学　　院", "风景园林学院"),
        ("学生姓名", "________________"),
        ("专　　业", "风景园林"),
        ("学　　号", "________________"),
        ("年　　级", "2024级"),
    ]):
        for j, (txt, al) in enumerate([
            (label, 2), (val, 0)  # 2=RIGHT, 0=LEFT
        ]):
            cell = table.cell(i, j)
            p = cell.paragraphs[0]
            p.alignment = al
            r = p.add_run(txt)
            set_font(r, "宋体", 14)
            if j == 1:
                r.underline = True

    add_p(doc, "指导教师：________________", size=14,
          align=WD_ALIGN_PARAGRAPH.CENTER)
    for _ in range(3):
        add_p(doc, "", size=12)
    add_p(doc, "2026年7月", size=14, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_page_break()

    # --- COURSE INFO ---
    add_p(doc, "课程名称：风景园林建筑设计课程实训　　实习周数：　1周", size=12)
    add_p(doc, "实习地点：　儋州市公园、海口市公园等　　实习时间：　17周", size=12)
    add_p(doc, "", size=6)

    # --- SECTION 1 ---
    add_p(doc, "一、实习目的、要求（按任务书填写）", size=14, bold=True)
    add_p(doc, "", size=6)
    add_p(doc, "（此处填写实习目的...）", size=12, indent=Cm(0.74), spacing=1.25)
    doc.add_page_break()

    # --- SECTION 2: 6 CASES ---
    add_p(doc, "二、实习主要内容（插图）", size=14, bold=True)

    cases = [
        ("实训一：景观建筑与环境空间设计调研", "儋州市",
         "（此处填写调研描述...）",
         [("garden", "图1-1 景观亭·花架CAD平面图")]),
        ("实训二：校园小卖部·书吧建筑调研", "海口市",
         "（此处填写调研描述...）",
         [("bookbar", "图2-1 书吧阅读区室内")]),
        ("实训三：度假别墅设计调研", "儋州市",
         "（此处填写调研描述...）",
         [("villa_plan", "图3-1 一层平面图 1:100"),
          ("villa_render", "图3-2 建筑外观效果")]),
        ("实训四：公园厕所建筑调研", "儋州市",
         "（此处填写调研描述...）",
         [("toilet_plan", "图4-1 公共卫生间一层平面图"),
          ("toilet_elev", "图4-2 公共卫生间立面图"),
          ("toilet_render", "图4-3 公共卫生间效果图")]),
        ("实训五：小型展览馆建筑调研", "海口市",
         "（此处填写调研描述...）",
         [("exhibition", "图5-1 展览馆周边景观环境")]),
        ("实训六：茶室·咖啡厅·餐厅建筑调研", "海口市",
         "（此处填写调研描述...）",
         [("cafe_ext", "图6-1 咖啡厅建筑外观"),
          ("cafe_int", "图6-2 咖啡厅室内效果")]),
    ]

    for title, loc, text, images in cases:
        add_p(doc, title, size=12, bold=True)
        add_p(doc, "调研地点：" + loc, size=10.5)
        add_p(doc, text, size=12, indent=Cm(0.74), spacing=1.25)
        for name, caption in images:
            if name in IMGS:
                add_img(doc, IMGS[name], caption)
        add_p(doc, "", size=4)
        if images and cases.index((title, loc, text, images)) == 2:
            doc.add_page_break()

    doc.add_page_break()

    # --- SECTION 3: SUMMARY ---
    add_p(doc, "三、实习总结", size=14, bold=True)
    add_p(doc, "", size=6)
    add_p(doc, "（800字以上实习总结...）", size=12, indent=Cm(0.74), spacing=1.25)

    # --- GRADE ---
    add_p(doc, "", size=12)
    add_p(doc, "实习成绩评定：", size=12, bold=True)
    for _ in range(4):
        add_p(doc, "", size=12)
    ps = doc.add_paragraph()
    ps.alignment = 2  # RIGHT
    r = ps.add_run("指导教师签名：　　　　　　　　年　　月　　日")
    set_font(r, "宋体", 12)

    # --- SAVE ---
    doc.save(OUTPUT)
    print("OK: " + OUTPUT)


if __name__ == "__main__":
    main()
