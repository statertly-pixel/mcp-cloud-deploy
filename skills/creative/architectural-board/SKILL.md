---
name: architectural-board
description: "Create A3/A4 vertical architectural presentation boards (展板) in HTML with ink-wash backgrounds, CAD image extraction, and gallery layouts."
version: 1.2.0
dependencies: []
platforms: [windows, macos, linux]
metadata:
  hermes:
    tags: [architecture, board, presentation, CAD, HTML, layout]
    related_skills: []
category: creative
---

# Architectural Presentation Board (展板) Creation

Create A3 (297x420mm) or A4 (210x297mm) vertical presentation boards in HTML for architectural projects. Covers layout, fonts, background decoration, image processing, and CAD content extraction.

## Layout Principles

### Three-Column Gallery (Bottom Section)

**Mode A: Separate plans + bubble diagrams (4 items in 2×2 grid)** — default for first pass
- Plans column (35-42%): 2×2 grid of floor plans + bubble diagrams
- Elevations column (22-30%): three stacked rendered views
- Site plan column (28-30%): single prominent rendered image

**Mode B: With bubble diagram having floor plan background** — bubble gets its OWN background (faint plan at 35% opacity), NOT composited onto the plan
- Each floor plan: left = CAD linework, right = bubble diagram with desaturated plan underneath
- 2×2 grid within plans column: 一层平面 | 泡泡图一层_底 / 二层平面 | 泡泡图二层_底

**Mode D: Single-column plan stacking (for A1 boards where plans are critical)**
- When the 2×2 plan grid makes floor plans too small to read, stack plans **vertically** instead
- This gives each plan more horizontal space and larger rendering
- Use flex column layout instead of CSS grid:

```css
.plan-grid {
  display: flex;
  flex-direction: column;
  gap: 3mm;
  flex: 1;
}
.plan-grid .cd { padding: 1.5mm; }
.plan-grid .cd img { object-fit: contain; }
```

**A1 board proven flex ratios** (validated in real session):
- Plans column: `flex: 2.2` (largest — plans are the core deliverable)
- Elevations column: `flex: 1.5`
- Site plan / rendering column: `flex: 1.3`
- Total min-height for the gallery row: `300mm` on A1

**Mode C: With interior renders (4 rows in gallery)**
- Row 1 (3-col): Plans(42%) | Elevations(22%) | Site Plan(28%)
- Row 2 (full): Interior renders section header + two images side by side (max-height: 45mm A4, 60mm A3)
- Row 3 (full): 功能布局 + 立面设计 notes

**Staggered elevation sizing:** Make elevations different heights using flex ratios:
- 正面立面: elev-tall (flex: 1.3)
- 背面立面: elev-mid (flex: 1.0)
- 侧面立面: elev-short (flex: 0.7)
- **CRITICAL**: Use `object-fit: contain` NOT `cover` to prevent cropping. User will notice and complain about clipped elevation bottoms.

### Staggered 2×2 Plan Grid

Instead of equal-sized grid cells, use staggered heights for visual rhythm:
- **plan-tall**: spans 2 rows → larger image (e.g. 一层平面图, 二层功能泡泡图)
- **bubble-short**: single row → smaller (e.g. 一层功能泡泡图, 二层平面图)

```html
<div class="plan-grid">
  <div class="cd plan-tall"><img src="作业_一层平面.png"></div>
  <div class="cd bubble-short"><img src="泡泡图一层_底.png"></div>
  <div class="cd bubble-short"><img src="作业_二层平面.png"></div>
  <div class="cd plan-tall"><img src="泡泡图二层_底.png"></div>
</div>
```

```css
.plan-grid { display: grid; grid-template-columns: 1fr 1fr; }
.plan-grid .cd img { object-fit: contain; }  /* NEVER use object-fit:cover - user will complain about cropping */
.plan-grid .plan-tall { grid-row: span 2; }
.plan-grid .bubble-short { align-self: start; }
```

### Top Section: Title + Render
- Title block ~36-38% width: project name + design description
- Render image: remaining width, 3D perspective view
- Use `object-fit: contain` for the rendering image too — `cover` crops content

### Font Size Guidelines

**Pre-emptive sizing** — the hallway pattern shows users will ask "字体太小" 2-3 times. Starting at the FINAL acceptable size avoids the whole iteration:
- **A4**: main title 34pt (not 26-28pt), section headers 9pt, description notes 9pt, image labels 6.5pt, inner notes 7pt, footer 7pt
- **A3**: main title 36-38pt, section headers 10.5-11pt, description notes 10-11pt, image labels 7-8pt, inner notes 8.5pt, footer 8pt
- **Chinese text needs minimum 9pt on A4, 11pt on A3** to be readable at print scale
- Rendering labels (`.rl`): 6.5pt on A4, 7.5pt on A3 — small but legible over images

## Text Contrast & Card Visual Hierarchy

When the user says "对比度需要增加" or any contrast/legibility complaint, do a systematic pass across ALL text and card elements:

### Text Contrast Scale (darker = more legible)

| Element | Default (soft) | User-push (more contrast) | CSS property |
|---------|---------------|--------------------------|-------------|
| Main title | `#2c2c2c` / 700 | `#1a1a1a` / 800 | `color` / `font-weight` |
| Project subtitle | `#666` / 400 | `#444` / 500 | `color` / `font-weight` |
| Section headers | `#555` | `#333` | `color` |
| Design concept text | `#666` | `#4a4a4a` | `color` |
| Image labels | `#555` | `#333` | `color` |
| Notes / body text | `#666` | `#444` | `color` |
| Section divider lines | `1px solid #ccc` | `2px solid #999` | `border-bottom` |

### Card Visual Enhancement (for contrast/definition)

| Element | Default (soft) | User-push (more definition) |
|---------|---------------|------------------------------|
| Card background | `rgba(255,255,255,0.85)` | `rgba(255,255,255,0.92)` |
| Card border | `1px solid rgba(0,0,0,0.06)` | `1px solid rgba(0,0,0,0.10)` |
| Card shadow | none | `0 1px 3px rgba(0,0,0,0.06)` |
| Note/inner-note bg | `rgba(255,255,255,0.60)` | `rgba(255,255,255,0.75)` |
| Note border-left | `2px solid #999` | `3px solid #777` |
| Label background | `rgba(255,255,255,0.90)` | `rgba(255,255,255,0.95)` |
| Frame borders | `1px solid rgba(80,70,60,0.08)` | `1.5px solid rgba(80,70,60,0.15)` |

Apply these as a unified batch — the effect comes from the sum of small changes across all elements.

## Background Decoration (Ink-Wash Style)

**CRITICAL: CSS radial-gradient with opacity <6% on white background is INVISIBLE.** Use SVG paths at **15-35% opacity**. The user will say "背景依旧太淡" until you reach this threshold.

When the user says "对比度和背景元素需要增加" (increase contrast and background elements), bump opacities toward the TOP of every range and add MORE landscape layers — do not just bump values on what's already there.

| Layer | Starting range | User-push (when asked for more) | Method |
|-------|---------------|--------------------------------|--------|
| Far mountains (layer 1) | 0.15-0.18 | 0.28 | Bezier path fill |
| Far mountains (layer 2) | — | 0.22 | Bezier path fill, different peaks |
| Mid mountains left | 0.15-0.20 | 0.30 | Bezier path fill |
| Mid mountains right | 0.15-0.20 | 0.28 | Bezier path fill |
| Closer mountains left | 0.20-0.25 | 0.32 | Bezier path fill |
| Closer mountains right | 0.20-0.25 | 0.30 | Bezier path fill |
| Foreground hills | 0.25 | 0.35 | Bezier path fill |
| Water/river | — | 0.15 | Wide undulating fill at Y=1450-1600 |
| Pine trees | 0.20 | 0.28 | Stroke path, 3 per side |
| Flying birds | 0.15-0.28 | 0.35 (lead) / 0.20-0.30 (followers) | Dual-arc stroke, 6 birds |
| Cloud wisps | 0.08 | 0.15 | Thick stroke (14-16px) at Y=550-700 |
| Mist bands | 0.12-0.25 | 0.20 / 0.15 | LinearGradient rect, 3 bands |
| Double-frame borders | 0.08 | 0.15 | 1.5px border |
| Corner accents | 0.08 | 0.18 | SVG L-bracket at 5mm |

**Key pattern for "more background":** instead of just raising opacity on 4-5 mountain paths, add MORE paths — split each mountain layer into left+right halves with different peak profiles, add a water/river band at the bottom, add a boat, add more birds and bigger cloud wisps. More layers = richer landscape depth.

**Verification trick**: Temporarily set opacity to 100% to confirm the SVG element exists and is positioned correctly, then dial down to the target range. Never assume CSS is rendering just because the syntax is correct.

## Image Handling for Chinese Paths

`cv2.imread()` FAILS on paths with Chinese characters. Use PIL wrapper:
```python
def imread_cv2(path):
    from PIL import Image; import cv2, numpy as np
    pil = Image.open(path).convert('RGB')
    return cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)

def imwrite_cv2(path, img):
    from PIL import Image; import cv2
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    pil.save(path)
```

## CAD Content Extraction
- Render DWG/DXF as PDF, extract pages with PyMuPDF
- `page.get_pixmap(matrix=fitz.Matrix(3,3))` for high resolution, `Matrix(4,4)` for very sharp output
- Verify crop boundaries with vision_analyze

### Materials Directory Scanning (CAD Repository)

When searching a large BaiduNetdiskDownload folder with 50+ villa plans for a suitable project:

1. **Inventory first**: Recursively scan all subdirectories counting DWG/PDF/JPG/PSD files per folder to find complete sets
2. **Filter by criteria**: Keywords like "带车库" (has garage), "新中式" (New Chinese style), minimum file count
3. **Preview images**: Check `vision_analyze` on JPG previews to gauge style and quality
4. **Check room layout**: Render PDF first pages → extract text blocks → look for room names (客厅、卧室、厨房、车库) to match task requirements
5. **Score candidates**: Count how many required rooms each plan contains via `fitz` text extraction

```python
import os
for root, dirs, files in os.walk(base):
    dwg = [f for f in files if f.endswith('.dwg')]
    pdf = [f for f in files if f.endswith('.pdf')]
    if dwg or pdf:
        print(f"{os.path.relpath(root, base):<50} DWG:{len(dwg)} PDF:{len(pdf)}")
```

For identifying room names from PDF text:
```python
for page_num in range(len(doc)):
    page = doc[page_num]
    blocks = page.get_text("blocks")
    for b in blocks:
        text = b[4][:100].replace('\n', ' ')
        if any(room in text for room in target_rooms):
            print(f"Page {page_num+1}: {text.strip()}")
```

## Inline SVG Schematic Diagrams (Fallback for Missing CAD Images)

When real CAD images or photos are unavailable for a case study (e.g., training report exercises), create **inline SVG schematics** as clean visual replacements. These are self-contained, load fast, and look professional in HTML.

### Technique
- Use `<svg>` tags with `viewBox` matching target aspect ratio
- Draw rooms as `<rect>` elements with different fill colors
- Add room name `<text>` elements inside each rectangle
- Use `<path>` for organic shapes (curved walls, site boundaries)

```html
<svg width="400" height="280" viewBox="0 0 400 280">
  <!-- Room blocks -->
  <rect x="70" y="120" width="60" height="40" fill="#ccd"/>
  <text x="80" y="145" font-size="8" fill="#666">展厅</text>
  <!-- Circulation -->
  <rect x="150" y="100" width="80" height="50" fill="#ccd"/>
  <text x="165" y="130" font-size="8" fill="#666">多媒体</text>
  <!-- Title -->
  <text x="105" y="235" font-size="10" fill="#555">展览馆平面功能布局</text>
</svg>
```

### Common schematic types
- **Floor plan**: Rectangular room blocks with labels, door gaps, furniture outlines
- **Elevation**: Building outline with window/door rects, roof profile, ground line
- **Section**: Cut-through with floor slabs, roof slope, room labels at different levels
- **Site plan**: Irregular site boundary (path), building footprint, road access, trees
- **Bubble diagram**: Circles/ellipses for functional zones with connecting arrows

See `references/svg-schematic-patterns.md` for reusable SVG templates for each type.

**Verify**: Open the HTML in a browser — SVG renders natively, no external assets needed.

## PDF Source Image Extraction (Embedded Renders)

When the user provides a PDF that already contains embedded images (renderings, CAD screenshots, interior photos), **do not rasterise the whole page** — extract the embedded images directly:

```python
import fitz
doc = fitz.open("source.pdf")
page = doc[0]
images = page.get_images(full=True)
for i, img in enumerate(images):
    xref = img[0]
    base_img = doc.extract_image(xref)
    ext = base_img['ext']  # 'png' or 'jpeg'
    w, h = base_img['width'], base_img['height']
    with open(f"img_{i:02d}.{ext}", 'wb') as f:
        f.write(base_img['image'])
```

**Why this matters:**
- Embedded images are full resolution (often 1000-7000px), much sharper than screen-grabbing
- The PDF's own layout may not suit your design — re-embedding extracted images gives full layout freedom
- Interior renders (客厅, 餐厅) are typically 1200×900 PNG at 1-1.5MB; the main perspective render can be 3600×2250 JPEG at 7MB

**Identify extracted images** by viewing each with `vision_analyze` — ask "这是什么图纸？平面图、立面图还是室内效果图？" to map each image to a label.

**Caution**: Chinese filenames in `<img src="一层平面图.png">` work in HTML if saved as UTF-8, but will fail in OpenCV. Use PIL for Chinese-path image ops.

## Site Plan Cropping
- Check row-by-row pixel darkness (<200 threshold finds real content)
- Often bottom 10-15% of image is blank
- Target aspect ratio close to 1:1
- After cropping, verify ALL edge content with vision_analyze. Common misses: left-side dimension labels, right-side parking areas, partial drawing titles

## HTML Template Architecture (Ink-Wash Board)

The complete A4 board HTML uses a **z-index sandwich**:

| Layer | Element | z-index / Role |
|-------|---------|---------------|
| 0 (base) | `.page` background | White/cream base (`#faf8f5`) |
| 0.5 | `.page::before`, `.page::after` | Double border frame at 6mm/7mm, opacity 6-8% |
| 1 | `.ink-bg` (SVG) | Mountain landscape paths, `pointer-events: none` |
| 1.5 | `.corner` (SVG) | Four corner accents at 8% opacity |
| 2 | `.content` | All text, images, cards with `position: relative; z-index: 1` |

**SVG viewBox** must match A4 aspect ratio (210:297 → 2100:2970):
```html
<svg class="ink-bg" viewBox="0 0 2100 2970" preserveAspectRatio="xMidYMid meet">
```

**Border frame technique** (double frame at ~6-7mm from edge):
```css
.page::before {
  content: ''; position: absolute;
  top: 6mm; left: 6mm; right: 6mm; bottom: 6mm;
  border: 1px solid rgba(80, 70, 60, 0.08);
  pointer-events: none; z-index: 0;
}
.page::after {
  /* same but at 7mm with 0.06 opacity */
}
```

**Corner accents** (four SVG paths at cardinal positions):
```html
<svg class="corner corner-tl" width="20" height="20" viewBox="0 0 20 20">
  <path d="M1 19 L1 1 L19 1" stroke="#666" stroke-width="0.8" fill="none"/>
</svg>
```
Positioned at tl/tr/bl/br with `transform: scaleX(-1)` etc.

**Ink-wash SVG patterns reference**: See `references/svg-inkwash-patterns.md` for the full mountain path sequence, bird strokes, mist gradients, and pine tree shapes that were verified working in a real session.

Split long design descriptions into smaller themed notes placed near related drawings:
- 设计理念: near title block
- 功能布局: under floor plans
- 立面设计: near elevation drawings (moved to bottom row when space is tight)
- 选址说明: inside site plan card (use `.inner-note` class)

Use `.note` class with left border accent and subtle background. For tight layouts, inline notes directly inside image cards with `.inner-note`.

## Interior Renders Integration

When user provides interior rendering images (客厅, 餐厅, etc.):
- Add as a new full-width row within the gallery section, below the main 3-column row
- Use `object-fit: contain; max-height: 45mm (A4) / 60mm (A3)` to keep them compact
- NEVER use `object-fit: cover` — user will complain about cropping
- Images are typically 1000×~1400px at 1-1.3MB, labeled as "XX室内效果图"

## Layout Iteration Process

Common user request sequence (hallway pattern):
1. "字体太小" → enlarge fonts one step
2. "还是太小" → enlarge again
3. "比例失调" → rebalance column flex values. For A1: try plans=2.2 / elev=1.5 / site=1.3
4. "平面图太小" or image details unreadable → switch from 2-column plan grid to single-column vertical stacking
5. "背景太淡" → increase SVG opacity to 15-35%
6. "对比度和背景元素需要增加" → bump opacities to 0.28-0.35 range, add MORE landscape layers (split mountains L/R, add water/river, more birds, thicker cloud wisps, stronger mist)
7. "不要裁切" → change `object-fit: cover` to `contain` on ALL images
8. "功能泡泡图与平面图完全错位" → stop compositing; make bubble diagram a separate image with floor plan background
9. "缩小立面图" → reduce elevation column width, consider staggered heights
10. "图片错落有致" → use staggered grid (plan-tall/bubble-short pattern)
11. "字体颜色太浅" or any contrast complaint → darken text colors (title #1a1a1a, section headers #333, body #444, labels #333), increase card background opacity to 0.92, add box-shadow to cards, darken borders to 0.10

Key responses to each:
- Fonts → increase by 1-2pt, verify both A4 and A3 CSS
- Proportions → adjust flex values, typical final: plans 42%, elev 22%, site 28%
- Background → SVG path at 15-35%, NOT CSS gradients <6%
- Cropping → `object-fit: contain` globally, check with vision_analyze
- Bubble alignment → create bubble_at the same scale as plan, add floor plan background

## Bubble Diagram with Floor Plan Background

When user says "功能泡泡图与平面图完全错位" or "单独为泡泡图增加底层的平面图":

```python
from PIL import Image
import numpy as np

plan = Image.open("floor_plan.png").convert('RGB')
w, h = plan.size

# Desaturated, lightened floor plan as background
plan_gray = plan.convert('L')
plan_bg = np.array(plan_gray).astype(np.float32)
plan_bg = plan_bg * 0.35 + 255 * 0.65  # 35% original, 65% white
plan_bg = np.clip(plan_bg, 200, 255).astype(np.uint8)
bg_img = Image.fromarray(plan_bg).convert('RGB')

# Bubble overlay at 85% opacity
bubble = Image.open("bubble_diagram.png").convert('RGBA')
bubble = bubble.resize((w, h), Image.LANCZOS)
r, g, b, a = bubble.split()
a = a.point(lambda x: int(x * 0.85))
bubble_overlay = Image.merge('RGBA', (r, g, b, a))
result = Image.alpha_composite(bg_img.convert('RGBA'), result)
result.convert('RGB').save("bubble_with_bg.png")
```

Key: The bubble MUST be resized to match the EXACT plan dimensions so room positions align correctly.

## Training Report (实习报告 / 实训报告) — Special Format

The training report (实习报告 / 实训报告) follows a **different structure** from a design presentation board. When the user provides a format template (格式.doc), match it exactly.

### Required Sections (from format.doc)
```
一、实验目的              — purpose + overview table of all training exercises
二、调研内容              — individual case studies (实训一~六), each with location + description + drawings
三、调研结果分析          — analysis across all cases
四、结论与建议            — overall conclusions and recommendations
五、指导老师评语          — blank for instructor (with signature line)
六、实验成绩              — blank for grade (with signature line)
```

### Case Study Card Format
Each training exercise (实训) follows this template:

```
<h3>实训X：名称</h3>
<div class="loc">📍 调研地点：儋州市/海口市 XX地点</div>
<p>调研描述文字......</p>
<div class="img-box">
  <img src="CAD图纸/照片.jpg">
  <div class="cap">图X-X 标题</div>
</div>
```

### Image Figure Numbering
Use dual numbering: `图[实训号]-[序号]`, e.g.:
- 图1-1, 图1-2 (实训一)
- 图3-1, 图3-2 (实训三)
- 图6-1, 图6-2 (实训六)

Verify with `grep -c '图' output.html` — each image block must have a numbered caption.

### Location Rules (Critical)
- **NEVER** use "校内" (campus), "校园" (school), or any location that implies the调研 was done on campus
- Use **real cities and districts**: 儋州市 (中兴公园, 兰洋镇, 那大镇公园) or 海口市 (国兴大道, 万绿园, 骑楼老街)
- Match the location column in the overview table with the正文 text exactly
- If the content implies a specific type of location (e.g. 公园厕所 at 那大镇公园), ensure the location name makes sense for that building type

### Real CAD > SVG Placeholders
When the素材 directory contains real CAD preview images or building photos:
- **PREFER real CAD JPG/PNG extracted from the素材 folder** over inline SVG schematics
- Only fall back to inline SVG schematics when absolutely no image素材 exists for that building type
- The material scanning step should identify usable content for each case study before deciding on SVG fallback
- Common sources of real素材:
  - Garden landscape CAD previews (1.jpg, 2.jpg, etc.) → use cropped quadrants for landscape architecture cases
  - Villa preview images + rendered CAD pages → use for villa/vacation house cases
  - Coffee shop TIF renderings → use for commercial building cases

### Image Sourcing for 6-Case Reports
| Case Type | Best素材 Source | Fallback |
|-----------|---------------|----------|
| 景观建筑(亭/廊/花架) | Garden CAD node JPGs (cropped) | SVG schematic |
| 小卖部/书吧 | Coffee shop renderings | SVG schematic |
| 度假别墅 | Villa CAD PDF → extracted plans + preview JPG | SVG schematic |
| 公园厕所 | Garden CAD (park context images) | SVG schematic |
| 展览馆 | Garden CAD (water/landscape context) | SVG schematic |
| 茶室/咖啡厅 | Coffee shop TIF renderings | SVG schematic |

When pairing images to case studies that don't exactly match, use reasonable context images (e.g. park landscape CAD for park厕所, commercial building photo for书吧) and label them as "场地环境" or similar generic titles rather than misrepresenting them as the specific building itself.

### PIL Compatibility Note
The hermes venv may have a broken PIL. Always use **system `python`** (not `python3`) for PIL operations:
```bash
python -c "from PIL import Image; ..."   # system python = working PIL
python3 -c "from PIL import Image; ..."  # hermes venv = often broken
```
To check: `python -c "from PIL import Image; print('PIL ok')"`

## Year Validation

- Current year (as of mid-2026): **2026**
- Check ALL instances in the HTML — there are always at least 2 (A4 footer + A3 footer)
- After changing, verify with `html.count("2025") == 0` — but remember: 0 is falsy in Python, so the check expression itself will evaluate to False unless you use explicit comparison

## Common Pitfalls
1. **Invisible backgrounds**: CSS radial-gradient with opacity <6% on white background is INVISIBLE to the eye. Use SVG `path` elements at **15-35% opacity** instead. Verify by temporarily setting to 100%.
2. **SVG viewBox mismatch**: Must match page aspect ratio. For A4 (210×297mm), use `viewBox="0 0 2100 2970"`. Wrong aspect ratio = distorted or off-screen mountains.
3. **Zero is falsy**: `0` evaluates to `False` in Python. When checking `html.count("2025") == 0`, the `result` in a dict check like `"check": result` will be `False`. Use explicit string comparison or positive logic.
4. **Year validation**: Current year is 2026, not 2025. Check ALL instances (A4 and A3 versions).
5. **Chinese text readability**: Needs minimum 9pt on A4, 11pt on A3 at print scale.
6. **Column ratios need visual testing**: Same flex values look different depending on image aspect ratios. Always open in a browser and adjust.
7. **Print background**: Always set `-webkit-print-color-adjust: exact; print-color-adjust: exact;` on background elements and `@media print` body.
8. **Bubble diagram misalignment**: When resizing bubble to match floor plan, both MUST be at the same coordinate scale. Create bubble at same canvas size as plan.
9. **Cropping verification**: After re-cropping, verify ALL edge content with vision_analyze.
10. **`object-fit: cover` is dangerous**: User will think content is "cropped" or "missing". Default to `contain` on all images unless explicitly asked for cover.
11. **Image filenames with Chinese characters**: They work in HTML `<img src="一层平面图.png">` if the HTML file is UTF-8, but will fail in OpenCV `cv2.imread()`. Always use PIL for Chinese-path image ops.
12. **Interior render max-height**: When using side-by-side interior renders in the gallery, constrain `max-height` to 42mm (A4) / 55mm (A3) with `object-fit: contain`. Without a height limit they dominate the page.
13. **Under-bumping background opacity**: When user says "对比度和背景元素需要增加", do NOT just increment values slightly (e.g. 0.18→0.25). Jump to 0.28-0.35 while also ADDING landscape layers (split mountains L/R, water, more birds). The effect needs to be visually obvious immediately; small increments waste a round.
