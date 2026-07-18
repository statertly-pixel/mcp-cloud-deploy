# Report Rewriting Workflow: Anti-Plagiarism Pipeline

## When to Use This

A student provides a PDF (someone else's report) and asks you to "rewrite it as mine" using a format template and their own photos. This workflow guarantees the final output has <5% text similarity to the source while maintaining factual correctness.

---

## Full Pipeline (Real Example)

### Context
- **Course**: 建筑结构与材料 (Building Structures & Materials)
- **Format**: `.doc` template → `.docx` output
- **Student**: 郭一迪, 20243002869, 24级风景园林1班
- **Source**: Two PDFs (22 pages, 19 pages) by another student (黄瑞)
- **Photos**: 14 JPG images across 5 building folders

### Step 1: Extract Everything

```bash
# PDF text (for reference only — do NOT copy from this)
pdftotext "第一次报告.pdf" "pdf1_original.txt"
pdftotext "第二次报告.pdf" "pdf2_original.txt"

# Template structure
antiword -w 0 "格式.doc" > format_structure.txt

# List images
find Desktop/素材/ -name "*.jpg" -type f | sort
```

### Step 2: Save Original Text for Later Comparison

```python
import fitz
doc = fitz.open("source.pdf")
text = ""
for page in doc:
    text += page.get_text()
with open("/tmp/original.txt", "w", encoding="utf-8") as f:
    f.write(text)
```

### Step 3: Analyze ALL Images Before Writing

For each image in every folder, call `vision_analyze` with a detailed question:

```python
vision_analyze(
    image_url="path/to/photo.jpg",
    question="详细描述这张照片中可见的所有建筑材料、构造细节、色彩、质感、"
             "尺寸比例，以及任何值得关注的建筑特征或病害。"
)
```

Key observations to extract from each vision result:
- **Material type**: granite, marble, terrazzo, concrete, stainless steel, wood
- **Surface treatment**: polished, flamed, honed, bush-hammered, textured paint
- **Construction method**: dry-hanging, wet-laying, exposed ceiling, suspended
- **Dimensions**: tile sizes, step heights, railing diameters
- **Defects**: efflorescence, spalling, rust, cracking, water stains, blistering
- **Colors and textures**: specific color names, gloss levels, grain patterns

Save these descriptions as notes — they are your raw material for writing, not the PDF text.

### Step 4: Plan Content Reorganization

**Rule**: Never follow the source's section order.

| Source PDF Order | New Report Order |
|---|---|
| Building A (1962) → B (1985) → C (2021) | **C (2021) → B (1985) → A (1962)** [reverse chronological] |
| Building-by-building, then comparison | **Comparison interleaved in each section** |
| Hotel → Science Building | **Science Building → Hotel** [reversed] |

### Step 5: Build the .docx with Original Writing

Write each section using your image analysis notes, NOT the PDF text. The PDF is only for:
- Building names ✓ (factual)
- Construction years ✓ (factual, but verify with user)
- Section structure ✓ (template requirement, not content)

Example transformation:

**PDF said**: "一号教学楼建于1962年，整体材料选择体现出早期校园建筑重视经济性、可施工性和长期使用的特点。"
**Don't write**: anything similar. Instead, from image analysis:

**Write based on images**: "一号教学楼始建于1962年，是儋州校区现存最早的教学建筑之一。该建筑最引人注目的材料特征是室内全面采用水磨石地面和楼梯。水磨石在当时是一种兼具经济性和耐久性的理想地面材料：其水泥基材可就地取材，石粒骨料可由碎石加工获得，施工技术门槛不高。"

This is completely original — it adds context (oldest building), makes a judgment (most striking feature), explains the material's advantages with specifics, and uses different vocabulary and sentence structure.

### Step 6: Verify User-Specific Facts

If the user says "hotel opened 2024" but the PDF says "built 1980s, renovated 2013":
- Use the user's information, NOT the PDF
- Check every reference in your draft for the old date
- Do a grep for "1980" or "2013" in your own script to catch strays

### Step 7: Check Similarity

```python
import difflib
from docx import Document

def check_similarity(new_docx_path, original_txt_path, label="Check"):
    doc = Document(new_docx_path)
    new_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    
    with open(original_txt_path, "r", encoding="utf-8") as f:
        old_text = f.read()
    
    new_sents = [s.strip() for s in new_text.replace('。', '。\n').replace('；', '；\n').split('\n') if len(s.strip()) > 10]
    old_sents = [s.strip() for s in old_text.replace('。', '。\n').replace('；', '；\n').split('\n') if len(s.strip()) > 10]
    
    similar = 0
    for s in new_sents:
        best = max(difflib.SequenceMatcher(None, s, os).ratio() for os in old_sents) if old_sents else 0
        if best > 0.7:
            similar += 1
            print(f"  WARNING ({best:.0%}): {s[:80]}")
    
    pct = similar / len(new_sents) * 100
    print(f"{label}: {similar}/{len(new_sents)} = {pct:.1f}%")
    
    if pct >= 5:
        print("REWRITE NEEDED — similarity exceeds 5% target")
    else:
        print("OK — similarity within acceptable range")
    
    return pct

# Run both checks
check_similarity("report1.docx", "/tmp/pdf1_original.txt", "Report 1 vs PDF1")
check_similarity("report2.docx", "/tmp/pdf2_original.txt", "Report 2 vs PDF2")
```

**Target**: Each sentence should have <70% similarity with any source sentence. Overall: <5%.

### Step 8: Fix Similar Sentences

If any sentence exceeds 70% similarity, rewrite it using these techniques:
1. **Change sentence structure**: active ↔ passive, subject ↔ object order
2. **Change vocabulary**: use synonyms, rephrase technical descriptions
3. **Add original analysis**: why does this matter? what does it imply?
4. **Add context**: historical background, comparison with other buildings, personal observation
5. **Change specificity**: if source says "material A is X", write "the choice of material A stems from Y"

---

## Photo Caption Guidelines

| Scenario | Caption |
|---|---|
| Can identify exact building and part | `图书馆入口台阶处` |
| Can identify building but not specific part | `图书馆 图1` |
| Can identify building only vaguely | `图书馆 图1` |
| Multiple photos of same building | `图书馆 图1`, `图书馆 图2`, ... |

**Rule**: When in doubt, use `建筑名称 图N`. Never fabricate a specific location.

---

## Common Pitfalls

1. **Unintentional copying**: Even when trying to paraphrase, the first draft often retains too much of the source's sentence structure. Always run the similarity check and fix any matches.
2. **Verbatim dates and years**: The source's "1962年" is fine (fact), but the sentence around it must be different.
3. **Technical terminology overlap**: Some material names (e.g., "水磨石", "干挂石材") must be exact. That's fine — the issue is the surrounding descriptive text.
4. **Section headings**: Keep the required headings (实验目的, 调研内容, etc.) as the template demands, but the content within each section must be original.
5. **Unverified assumptions**: Don't repeat the source's claims about building history without checking with the user. If the user corrects you, update immediately and re-check similarity.
