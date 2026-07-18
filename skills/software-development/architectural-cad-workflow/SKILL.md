---
name: architectural-cad-workflow
title: Architectural CAD Workflow
description: Analyze, inspect, and modify DWG/DXF architectural floor plans on Windows — text extraction, PDF conversion, programmatic DXF creation with furniture and doors/windows.
domain: software-development
tags:
  - cad
  - dwg
  - dxf
  - floor-plan
  - ezdxf
  - pymupdf
---

# Architectural CAD Workflow

Workflow for inspecting DWG/DXF architectural drawings, extracting layout data, adjusting floor plans, and generating modified DXF files with furniture, doors, and windows.

### Directory Exploration for素材 Discovery

When the user provides a large archive of CAD files and you need to find usable content, use a recursive directory scan:

```python
import os
base = r"D:\素材目录"
scanned = []
for root, dirs, files in os.walk(base):
    dwg = [f for f in files if f.lower().endswith('.dwg')]
    pdf = [f for f in files if f.lower().endswith('.pdf')]
    jpg = [f for f in files if f.lower().endswith(('.jpg','.jpeg','.png'))]
    if dwg or pdf or jpg:
        scanned.append((root, len(dwg), len(pdf), len(jpg)))
```

Focus on directories that have BOTH DWG + PDF + JPG — these are complete villa/case sets with previews and editable CAD.

### Using CAD Preview JPGs as Reference Images

Many CAD download directories include **preview JPGs** (named `1.jpg`, `2.jpg`, `施工图.jpg`, etc.) showing a rasterized snapshot of the CAD content. These can be:
- Cropped and used directly in reports as "CAD reference images"
- Used to visually select which DWG to open without needing CAD software
- Analyzed with `vision_analyze` to understand room layouts

```python
from PIL import Image
img = Image.open("1.jpg")
w, h = img.size
# Crop quadrants to isolate individual CAD nodes
crops = {
    "亭廊节点": (0, 0, w//2, h//2),
    "水景节点": (w//2, 0, w, h//2),
}
for name, box in crops.items():
    img.crop(box).save(f"{name}.jpg")
```

**Caveat**: These JPGs are often composites of many small CAD blocks, not single coherent drawings. Crop into individual elements rather than using the whole image.

#### Cropping Single Clean Elements from CAD Composites

When using a composite CAD preview JPG as a reference image in a report:

1. **Crop ONE element at a time** — never use the whole composite. A single pavilion/trellis is ~150×130 px in a 2200×1900 px composite.
2. **Check for watermarks** — Chinese CAD素材 sites overlay watermarks like "奥拓要素材" in the center. Crop from corners or edges where watermarks are absent.
3. **Verify with vision_analyze** after each crop. Ask:
   - "只包含一个亭子/花架元素？" (only one element?)
   - "有没有水印？" (any watermark?)
   - "画面干净吗？" (is it clean?)
4. If the first crop has watermarks or multiple elements, try a smaller/tighter crop from a different corner.
5. Use the system `python` (not venv `python3`) for PIL cropping since the venv's PIL is often broken.

### Identifying Complete Villa CAD Sets

When the task requires a specific building type (e.g., vacation villa 500-600m² with garage), filter candidates by:
1. Name contains "带车库" (has garage) or "带院子" (has courtyard)
2. Total area ≈ width × depth × floors — check against requirement
3. Has JPG preview AND DWG AND PDF (complete set)
4. Has separate elevation JPGs (立面图) if drawings are needed
5. Check rendered page content by opening the PDF with PyMuPDF and reading text blocks

Example sizing estimation: `17.7×15.5m × 2 floors ≈ 549m²`

### Pre-CAD: .doc Task Brief Extraction

Architectural projects often start with a task brief (任务书) in old-format .doc — especially WPS Office files from Chinese universities. These fail with antiword/catdoc.

**Extract Chinese text from WPS .doc files** by reading the OLE `WordDocument` stream as UTF-16LE:

```python
import olefile, re
ole = olefile.OleFileIO(path)
wd = ole.openstream('WordDocument').read()
ole.close()
text = wd.decode('utf-16le', errors='ignore')
text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
lines = [l.strip() for l in text.split('\n') if l.strip()]
```

See `references/wps-doc-extraction.md` for the complete technique, format detection guide, and limitations.

## DWG Text Extraction

DWG files store text in proprietary binary format. Use **GBK byte-pattern matching** to extract room names:

```python
room_patterns = {
    '客厅': b'\xbf\xcd\xcc\xfc',
    '餐厅': b'\xb2\xcd\xcc\xfc',
    '主卧': b'\xd6\xf7\xce\xd4',
    '厨房': b'\xb3\xfe\xb7\xbf',
    '卫生间': b'\xce\xc0\xc9\xfa\xbc\xe4',
    '杂物': b'\xd4\xd3\xce\xef',
    '书房': b'\xca\xe9\xb7\xbf',
    '客房': b'\xbf\xcd\xce\xd4',
}
with open(filepath, 'rb') as f:
    data = f.read(2*1024*1024)
for name, pattern in room_patterns.items():
    if pattern in data:
        count = data.count(pattern)
```

## PDF Floor Plan Extraction

Use `PyMuPDF` (fitz) to render PDF floor plans as images:

```bash
pip install pymupdf pdfminer.six
```

```python
import fitz
doc = fitz.open(pdf_path)
for i in range(len(doc)):
    page = doc[i]
    text = page.get_text()
    if '平面图' in text:
        mat = fitz.Matrix(2, 2)
        pix = page.get_pixmap(matrix=mat)
        pix.save(f"floorplan_page{i+1}.png")
```

For extracting drawing titles from PDFs:
```python
from pdfminer.high_level import extract_text
text = extract_text(pdf_path)
```

## Creating DXF Floor Plans with ezdxf

Install:
```bash
pip install ezdxf
```

### Basic structure

```python
import ezdxf
from ezdxf import units
from ezdxf.enums import TextEntityAlignment
import math

doc = ezdxf.new('R2010', units=units.MM)
doc.layers.add('WALL', color=7)
doc.layers.add('DOOR', color=3)
doc.layers.add('WINDOW', color=5)
doc.layers.add('FURNITURE', color=6)
doc.layers.add('TEXT', color=2)
doc.layers.add('STAIR', color=8)
msp = doc.modelspace()
```

### Wall lines (single line)

Fast sketching. But for proper drawings the user will expect **double-line walls** (see next section).

```python
def W(x1, y1, x2, y2):
    msp.add_line((x1, y1), (x2, y2), dxfattribs={'layer': 'WALL', 'lineweight': 70})
```

### Double-line walls (closed polylines with thickness)

For full wall thickness. Exterior = 240mm, interior = 120mm. Lines extend past endpoints by `t*0.6` for clean corner overlaps in CAD.

```python
def wall_2l(x1, y1, x2, y2, t=240):
    """Draw double-line wall from (x1,y1) to (x2,y2) with thickness t.
    Extends past endpoints for corner overlap."""
    import math
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length == 0: return
    ux, uy = dx/length, dy/length
    px, py = -uy, ux
    ext = t * 0.6
    pts = [
        (x1 - ux*ext + px*t/2, y1 - uy*ext + py*t/2),
        (x1 - ux*ext - px*t/2, y1 - uy*ext - py*t/2),
        (x2 + ux*ext - px*t/2, y2 + uy*ext - py*t/2),
        (x2 + ux*ext + px*t/2, y2 + uy*ext + py*t/2),
        (x1 - ux*ext + px*t/2, y1 - uy*ext + py*t/2),
    ]
    msp.add_lwpolyline(pts, close=True, dxfattribs={'layer': 'WALL'})
```

**Usage:**
```python
wall_2l(0, 0, 8300, 0, 240)        # exterior wall (240mm)
wall_2l(2300, 0, 2300, 13300, 120) # interior wall (120mm)
```

### Door symbols (with swing arc)
```python
def DW(x, y, w, angle=0):
    if angle == 0:  # opens up/right
        msp.add_line((x, y), (x+w, y), dxfattribs={'layer': 'DOOR', 'lineweight': 30})
        msp.add_arc((x, y), radius=w, start_angle=0, end_angle=90, dxfattribs={'layer': 'DOOR'})
    elif angle == 90:
        msp.add_line((x, y), (x, y+w), dxfattribs={'layer': 'DOOR', 'lineweight': 30})
        msp.add_arc((x, y), radius=w, start_angle=90, end_angle=180, dxfattribs={'layer': 'DOOR'})
    elif angle == 180:
        msp.add_line((x, y), (x-w, y), dxfattribs={'layer': 'DOOR', 'lineweight': 30})
        msp.add_arc((x, y), radius=w, start_angle=180, end_angle=270, dxfattribs={'layer': 'DOOR'})
    elif angle == 270:
        msp.add_line((x, y), (x, y-w), dxfattribs={'layer': 'DOOR', 'lineweight': 30})
        msp.add_arc((x, y), radius=w, start_angle=270, end_angle=360, dxfattribs={'layer': 'DOOR'})
```

### Window symbols
```python
def WIN(x1, y1, x2, y2):
    if abs(y2-y1) < abs(x2-x1):  # Horizontal
        mid = (y1+y2)/2; g = 80
        msp.add_line((x1, mid-g), (x2, mid-g), dxfattribs={'layer': 'WINDOW', 'lineweight': 40})
        msp.add_line((x1, mid+g), (x2, mid+g), dxfattribs={'layer': 'WINDOW', 'lineweight': 40})
        msp.add_line((x1, mid-g), (x1, mid+g), dxfattribs={'layer': 'WINDOW'})
        msp.add_line((x2, mid-g), (x2, mid+g), dxfattribs={'layer': 'WINDOW'})
    else:  # Vertical
        mid = (x1+x2)/2; g = 80
        msp.add_line((mid-g, y1), (mid-g, y2), dxfattribs={'layer': 'WINDOW', 'lineweight': 40})
        msp.add_line((mid+g, y1), (mid+g, y2), dxfattribs={'layer': 'WINDOW', 'lineweight': 40})
        msp.add_line((mid-g, y1), (mid+g, y1), dxfattribs={'layer': 'WINDOW'})
        msp.add_line((mid-g, y2), (mid+g, y2), dxfattribs={'layer': 'WINDOW'})
```

### Furniture helpers
```python
def rect(x, y, w, h, layer='FURNITURE'):
    pts = [(x,y), (x+w,y), (x+w,y+h), (x,y+h), (x,y)]
    msp.add_lwpolyline(pts, close=True, dxfattribs={'layer': layer})

def BD(x, y, w=1500, h=2000):
    rect(x, y, w, h)
    rect(x+w/2-250, y+h-350, 500, 400)  # Pillow
    TX('床', x+w/2, y+h/2-100, 180)

def SO(x, y, w=2000, h=700):
    rect(x, y, w, h)
    TX('沙发', x+w/2, y+h/2, 180)

def TB(x, y, d=1200):
    msp.add_circle((x, y), d/2, dxfattribs={'layer': 'FURNITURE'})
    for a in range(0, 360, 60):
        cx = x + (d/2+400)*math.cos(a*math.pi/180)
        cy = y + (d/2+400)*math.sin(a*math.pi/180)
        msp.add_circle((cx, cy), 200, dxfattribs={'layer': 'FURNITURE'})

def KTC(x, y):
    """L-shaped kitchen counter"""
    rect(x, y, 3600, 600)
    rect(x, y+600, 600, 1800)
    TX('灶台', x+1800, y+300, 180)
    TX('洗菜池', x+300, y+1500, 180)
```

### Stair symbol
```python
for i in range(10):
    sy = stair_y + 200 + i*300
    msp.add_line((x1, sy), (x2, sy), dxfattribs={'layer': 'STAIR'})
msp.add_line((mx, stair_y+500), (mx, stair_top-500), dxfattribs={'layer': 'STAIR'})
msp.add_line((mx, stair_top-500), (mx-200, stair_top-800), dxfattribs={'layer': 'STAIR'})
msp.add_line((mx, stair_top-500), (mx+200, stair_top-800), dxfattribs={'layer': 'STAIR'})
```

## Aligning Floor Plans with Elevations

When adjusting a floor plan to match elevation drawings:
- **North wall** — living rooms, bedrooms: place large windows
- **South wall** — master bedrooms, studies: place windows for sunlight
- **East wall** — stairwells, entry corridors: place doors/windows as needed
- **West wall** — bathrooms, storage: place narrow windows for ventilation

See `references/dwg-byte-patterns.md` for the elevation-to-plan window mapping table with typical Chinese elevation drawings (南立面, 北立面, 东立面, 西立面) and which windows/doors go on each side.

## Floor Plan + Bubble Diagram (Two Approaches)

### Approach 1: SEPARATE bubble with floor plan background (preferred by user)

The bubble diagram gets its OWN background layer showing a desaturated floor plan. The CAD plan and bubble diagram remain as TWO SEPARATE images in a 2×2 grid, NOT composited together.

```python
from PIL import Image
import numpy as np

plan = Image.open("floor_plan.png").convert('RGB')
w, h = plan.size

# Create desaturated floor plan as bubble background
plan_gray = plan.convert('L')
plan_bg = np.array(plan_gray).astype(np.float32)
plan_bg = plan_bg * 0.35 + 255 * 0.65  # 35% original linework, 65% white
plan_bg = np.clip(plan_bg, 200, 255).astype(np.uint8)
bg_img = Image.fromarray(plan_bg).convert('RGB')

# Load bubble and resize to match plan EXACTLY (same w, h)
bubble = Image.open("bubble_diagram.png").convert('RGBA')
bubble = bubble.resize((w, h), Image.LANCZOS)

# Composite bubble onto plan background (85% opacity)
result = bg_img.copy().convert('RGBA')
r, g, b, a = bubble.split()
a = a.point(lambda x: int(x * 0.85))
bubble_overlay = Image.merge('RGBA', (r, g, b, a))
result = Image.alpha_composite(result, bubble_overlay)
result.convert('RGB').save("bubble_with_bg.png")
```

The 2×2 grid in the HTML: `一层平面图 | 泡泡图一层_底 / 二层平面图 | 泡泡图二层_底`

### Approach 2: COMPOSITED single image (use only when user explicitly asks for merged view)

Three-layer composite where bubble overlays directly onto the CAD plan:

## Extracting Sections from CAD PDF Pages

CAD PDFs often have multiple drawings on one page

CAD PDFs often have multiple drawings on one page (e.g., two floor plans + three elevations). Use the vision tool or PyMuPDF to identify where each drawing lives, then crop with PIL:

```python
from PIL import Image
import fitz, os

# Step 1: Render the PDF page at high resolution
doc = fitz.open("建筑作业.pdf")
page = doc[0]
mat = fitz.Matrix(6, 6)  # ~600 DPI
pix = page.get_pixmap(matrix=mat)
pix.save("full_page.png")

# Step 2: Use vision_analyze to get percentage-based coordinates
# e.g. "一层平面图 at 12%-47% X, 36%-67% Y"

# Step 3: Crop using PIL
img = Image.open("full_page.png")
w, h = img.size
crops = {
    "一层平面": (int(w*0.12), int(h*0.36), int(w*0.47), int(h*0.67)),
    "二层平面": (int(w*0.12), int(h*0.70), int(w*0.47), int(h*0.97)),
}
for name, box in crops.items():
    cropped = img.crop(box)
    cropped.save(f"作业_{name}.png")
```

**Pitfall:** The `fitz.Pixmap.save()` with clip regions can fail with "Invalid bandwriter header" when the clip rectangle is too narrow. Always use PIL `Image.crop()` on the full rendered image instead.

## Creating Architectural Presentation Boards (HTML)

When you need a printable A1/A3 board from floor plans and elevations, build it as a **self-contained HTML**:

### Board layout (referencing CK.jpg style)

```
┌─────────────────┬────────────────────┐
│  Title (serif)  │                    │
│  Design desc     │  3D Render/Effect  │
│  (Noto Sans SC) │  Image (right)     │
│                  │                    │
│  ■ 平面图        │                    │
│  ┌───────────┐  │                    │
│  │ 一层平面   │  │                    │
│  └───────────┘  │                    │
│  ┌───────────┐  │                    │
│  │ 二层平面   │  │                    │
│  └───────────┘  │                    │
├─────────────────┴────────────────────┤
│ ■ 立面图 (3 elevations side-by-side)  │
│ ┌──────┐┌──────┐┌──────┐            │
│ │正面  ││背面  ││侧面  │            │
│ └──────┘└──────┘└──────┘            │
├───────────────────────────────────────┤
│  Project name · Scale · Year        │
└───────────────────────────────────────┘
```

### Key CSS techniques

- **Paper size:** `width: 594mm; min-height: 841mm` (= A1 portrait)
- **Font stack:** `'Noto Serif SC'` for titles, `'Noto Sans SC'` for body
- **Ink-wash decoration:** `radial-gradient` with low-opacity black, positioned at corners
- **Print export:** `Ctrl+P → Save as PDF` works perfectly with `@media print` rules
- **Image references:** Use `<img>` tags pointing to cropped PNGs or the 3D rendering
- **Responsive:** Add `@media` breakpoint for mobile/stacked layout

### Style inspirations from 云阶居 (CK.jpg)

- Vertical A1 layout, left-right split at top
- Large serif title top-left, design description below
- Render/effect image dominates right half
- Technical drawings (plans + elevations) in bottom half
- Clean white/black/gray palette with subtle ink-wash decorative elements
- Section headers prefixed with black square (■)
- All drawings at 1:100 scale

### Ink-Wash Style Elevation Background (Chinese山水)

When the user requests "水墨风格" (ink-wash style) rendering for elevations, create a layered gradient background simulating traditional Chinese painting:

```python
import numpy as np
import math

canvas = np.ones((h, w, 3), dtype=np.uint8) * 248

# Paper texture — warm off-white gradient
for y in range(h):
    t = y / h
    cv2.line(canvas, (0, y), (w, y),
             (int(248-t*5), int(245-t*5), int(240-t*5)), 1)

# Distant mountains — sine-wave silhouettes with low-opacity fills
for m in range(3):  # 3 mountain layers: far, mid, near
    offset_y = int(h * (0.05 + m * 0.08))
    for y in range(offset_y, h):
        for x in range(w):
            mx = x / w
            mt = 0.32 + 0.12 * math.sin(mx*(1.5+m*0.5)+m) + 0.08 * math.sin(mx*3+m*0.7)
            mt_y = int(h * mt) + offset_y
            if y > mt_y:
                alpha = max(0, 1 - (y-mt_y)/60) * (0.07 - m*0.015)
                if alpha > 0:
                    c = canvas[y, x]
                    canvas[y, x] = [max(0, int(c[0]-55*alpha)),
                                    max(0, int(c[1]-55*alpha)),
                                    max(0, int(c[2]-55*alpha))]

# Birds — small V-shapes scattered in upper area
np.random.seed(42)
for _ in range(12):
    bx, by = np.random.randint(0, w), np.random.randint(int(h*0.05), int(h*0.20))
    sz = np.random.randint(4, 10)
    cv2.line(canvas, (bx-sz, by), (bx, by-2), (60, 60, 60), 1)
    cv2.line(canvas, (bx, by-2), (bx+sz, by), (60, 60, 60), 1)

# Sun glow — warm radial gradient in upper-right
for i in range(1, 100):
    alpha = max(0, 1 - i/100) * 0.25
    cv2.circle(canvas, (int(w*0.82), int(h*0.08)), i, (255, 253, 245), -1)
```

**Building colors for the rendered overlay:**

| Element | Color (BGR) | Notes |
|---------|-------------|-------|
| Walls | (232, 238, 245) | Warm white stucco |
| Roof | (60, 64, 70) | Dark charcoal |
| Glass | (155, 192, 225) | Blue-tinted reflection |
| Stone base | (175, 190, 208) | Light gray stone |
| Ground | (140, 155, 165) | Neutral turf |
| Frames/lines | (35, 35, 35) | Dark linework on top |
| Trees | (55, 120, 90) | Green canopy |

**Pitfall:** Algorithm-generated color fills from CAD line drawings will NOT look photorealistic. They produce flat "colorized CAD" output. The user will ultimately provide their own professionally rendered images (立面渲染图). Use those instead when available — embed them directly in the HTML board.

### Multi-Column Presentation Board (Plans + Rendered Elevations + Site Plan)

When adding both rendered elevations and a rendered site plan to the board, use a **3-column bottom layout** with proportional flex:

```
┌─────────────────────┬──────────────────────────────┬──────────────────┐
│  平面图 (flex: 1.2) │  立面图 (flex: 2.2)           │  建筑总平面图      │
│                     │                              │  (flex: 1.6)     │
│  一层平面图          │  正面立面图 (渲染)             │  鸟瞰渲染图        │
│  二层平面图          │  背面立面图 (渲染)             │  1:200           │
│  1:100              │  侧面立面图 (渲染)             │                  │
└─────────────────────┴──────────────────────────────┴──────────────────┘
```

**CSS implementation:**
```css
.bt-row-3 { display: flex; gap: 4mm; }
.col-plans { flex: 1.2; }
.col-elev  { flex: 2.2; }
.col-site  { flex: 1.6; }

/* Elevations stack vertically */
.elev-stack { display: flex; flex-direction: column; gap: 2.5mm; flex: 1; }
.elev-stack .eb { flex: 1; }
.elev-stack .eb img { width: 100%; object-fit: contain; }
```

**Container backgrounds for white CAD drawings:** Use `background: #f5f4f0; border: 1px solid #e0ddd5;` on `.fb` and `.eb` containers so thin black CAD lines are visible against the light gray surround.

### Site Plan Compositing with Contour Preservation

When placing a building roof plan onto a site plan (总平面图):

**DO NOT** try to inpaint/remove site annotations (dimensions, text, dashed boundaries) if doing so risks covering contour lines or terrain features.

**DO** crop to a clean portion of the site that already excludes most annotations, and place the building there.

```python
# Step 1: Crop site plan to a clean area (avoids annotations)
cx1, cy1 = int(w*0.15), int(h*0.18)   # skip top annotations
cx2, cy2 = int(w*0.72), int(h*0.65)   # skip bottom annotations
cropped = site[cy1:cy2, cx1:cx2]

# Step 2: Render roof plan with warm gray + ridge lines
roof_rendered = np.ones((rh, rw, 3), dtype=np.uint8) * 255
roof_rendered[roof_mask > 0] = (175, 165, 155)  # warm gray

# Step 3: Place on cropped site
roof_resized = cv2.resize(roof_rendered, (int(rw*0.3), int(rh*0.3)))
sx, sy = crop_x + int(sw*0.25), crop_y + int(sh*0.08)

# Only place non-white pixels (roof shape)
roof_gray = cv2.cvtColor(roof_resized, cv2.COLOR_BGR2GRAY)
_, roof_fg = cv2.threshold(roof_gray, 240, 255, cv2.THRESH_BINARY_INV)
for y in range(rsh):
    for x in range(rsw):
        if roof_fg[y, x] > 0:
            canvas[ry+y, rx+x] = roof_resized[y, x]
```

**Pitfall:** OpenCV `cv2.imread()` fails on paths with Chinese characters. Always use PIL as the reader bridge:
```python
def imread_cv2(path):
    """Read image with Unicode path support."""
    from PIL import Image
    pil_img = Image.open(path).convert('RGB')
    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
```

### Extending to Landscape Architecture / Planting Design Boards

The same HTML board technique works for planting design (植物配置) presentations. The layout shifts:

```
┌─────────────────────────────────────────────────┐
│    海南大学儋州校区 · 植物景观配置方案 (Title)      │
├──────────────────┬──────────────────────────────┤
│  方案A平面图       │  方案B平面图                   │
│  (from PDF crop)  │  (from PDF crop)             │
├──────────────────┴──────────────────────────────┤
│  ■ 植物配置名录 · Plant Schedule                  │
│  ┌────┬────┬──────┬────────┬───┬─────┬────┐    │
│  │编号│图例│名称  │拉丁学名│规格│数量 │备注│    │
│  ├────┼────┼──────┼────────┼───┼─────┼────┤    │
│  │ 01 │ ●  │浙江樟│C. cheki│12m│ 12  │基调│    │
│  │ 02 │ ●  │香樟  │C. camph│10m│ 18  │列植│    │
│  └────┴────┴──────┴────────┴───┴─────┴────┘    │
├──────────────────────────────────────────────────┤
│  ■ 场景效果 · Scene Renderings (2×2 grid)        │
│  ┌──────────┐ ┌──────────┐                       │
│  │① 列植区  │ │② 中心区  │  ← SVG illustrations  │
│  │  SVG tree │ │  SVG tree │                       │
│  └──────────┘ └──────────┘                       │
│  ┌──────────┐ ┌──────────┐                       │
│  │③ 花境    │ │④ 绿篱    │                       │
│  └──────────┘ └──────────┘                       │
└──────────────────────────────────────────────────┘
```

**Key differences from architecture boards:**
- Plant schedule table replaces room schedule (9+ columns: No., icon, name, Latin name, type, size H×W, quantity, features, notes)
- Scene effects section uses inline SVG for botanical illustrations
- Plant legend grid (2×3 or 3×2) with SVG symbol + Latin name + specs
- Color palette shifts to greens/purples/warm tones (plant-focused)

### SVG Botanical Illustration Patterns

Use inline SVG for plant icons in tables and legends — no external assets needed.

**Tree (large canopy, e.g. camphor):**
```html
<svg width="60" height="70" viewBox="0 0 60 70">
  <rect x="27" y="35" width="6" height="25" fill="#8B6914"/>
  <ellipse cx="30" cy="25" rx="20" ry="22" fill="#2d5a27" opacity="0.9"/>
  <ellipse cx="30" cy="25" rx="12" ry="14" fill="#3a7a32" opacity="0.6"/>
</svg>
```

**Shrub (rounded, star center):**
```html
<svg width="55" height="55" viewBox="0 0 55 55">
  <circle cx="28" cy="28" r="22" fill="#4a8a3e" opacity="0.85"/>
  <polygon points="28,10 32,22 45,22 34,30 38,42 28,34 18,42 22,30 11,22 24,22"
    fill="rgba(255,255,255,0.25)"/>
</svg>
```

**Hedge/groundcover (layered circles):**
```html
<svg width="80" height="50" viewBox="0 0 80 50">
  <rect x="0" y="20" width="80" height="25" rx="8" fill="#5a9a4a" opacity="0.8"/>
  <circle cx="10" cy="15" r="6" fill="#4a8a3e"/>
  <circle cx="25" cy="12" r="7" fill="#4a8a3e"/>
</svg>
```

**Iris (clumping grass + purple flowers):**
```html
<svg width="40" height="50" viewBox="0 0 40 50">
  <path d="M8,45 Q10,30 6,15" stroke="#5a9a4a" stroke-width="2" fill="none"/>
  <path d="M20,45 Q22,28 18,10" stroke="#5a9a4a" stroke-width="2" fill="none"/>
  <ellipse cx="8" cy="12" rx="4" ry="3" fill="#6a5acd"/>
</svg>
```

**Tulip (cup flower):**
```html
<svg width="45" height="55" viewBox="0 0 45 55">
  <path d="M22,50 Q18,35 16,20 Q14,15 18,12 Q22,8 22,5 Q22,8 26,12 Q30,15 28,20 Q26,35 22,50Z"
    fill="#e83030" opacity="0.8"/>
</svg>
```

### Plant Legend Grid (CSS)

```css
.legend-grid {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 5mm;
}
.legend-item {
  border: 1px solid #ccc;
  padding: 4mm;
  text-align: center;
  background: #fafaf8;
}
```

### Workflow: PDF Plan → HTML Board → Screenshot

1. **Render PDF at high DPI** → `Matrix(4,4)` or `Matrix(6,6)` for sharp plans
2. **Crop plan sections** with PIL — `Image.crop()` on full render (not fitz clip)
3. **Build HTML** with `<img>` tags pointing to cropped plan PNGs
4. **Open in browser** and **zoom out** (Ctrl+minus repeatedly) until full A1 board fits viewport
5. **Take screenshot** via MCP `screenshot` tool, or browser `Ctrl+P → Save as PDF`
6. Crop the viewport screenshot if there's surrounding gray margin

See `references/landscape-board-patterns.md` for complete SVG patterns library and a full HTML template reference.

### Alternative: Direct Pre-Rendered Plan Image

If the user provides (or already has) a professionally rendered plan image, skip the SVG overlay. Simply embed it as an `<img>` tag — cleaner, faster, and better quality:

```html
<img src="植物配置.png" alt="彩色总平面" style="width:100%;">
```

The SVG overlay technique below is for when you only have raw CAD linework and need to colorize it yourself.

### CKK2-Style Colored Plan Rendering (SVG Overlay)

For photorealistic colored aerial renderings from CAD linework, use an SVG color overlay positioned absolutely over the CAD image. The SVG viewBox must match the rendered pixel dimensions.

Rendering order (back to front):
1. Lawn base -- soft green wash (#b8d0a0, op 0.55+) covering entire plan
2. Grass zone variation -- lighter green ellipses for meadow areas (op 0.25-0.30)
3. Plazas and paths -- warm beige (#e8d5b0, op 0.55-0.70) -- CKK2 signature color
4. Tree shadows -- directional ellipses offset down-right (op 0.08-0.12, filter)
5. Tree canopies -- dark/medium green circles (op 0.85+) over CAD tree symbols
6. Shrubs and hedges -- smaller mid-green circles (op 0.75+)
7. Flower beds -- small colored dots in red/purple/yellow/orange (op 0.85)
8. CAD linework overlay -- semi-transparent dark lines on top (opacity 0.45)

Key parameters:
- Tree shadows: rx=r*1.1, ry=r*0.6, rotated -20 deg, offset +30x/+40y, gaussian blur stdDev=8
- Large trees (Zhejiang camphor): radius 75-90px at 6x render, #1a5c20, op 0.85
- Medium trees (camphor): radius 55-70px, #2a7530, op 0.85
- Flower dots: radius 8-15px, colors red/purple/yellow/orange

See references/landscape-board-patterns.md for the SVG Overlay Technique section with full details and a complete SVG template.

### Scene Effects Board (新)

For a dedicated scene effects board mimicking CKK(1).jpg's style — 2×2 grid of landscape nodes, each with plan view + perspective rendering + plant palette — see `references/landscape-board-patterns.md` section "Scene Effects Board (CKK(1).jpg Style)".

### Watercolor-Style Rendering (SVG, No Filters)

For artistic watercolor/oil painting rendering without SVG filters (which cause browser timeouts), use the layered-transparency technique documented in `references/landscape-board-patterns.md` section "Watercolor/Artistic Rendering Technique". Key principle: 3 offset circles per tree canopy at decreasing opacity simulates watercolor bleed.

### Pitfalls (Landscape-Specific)

- ONE plan, NOT two schemes: A planting plan PDF is a SINGLE design, not multiple alternatives. Do NOT split it into Scheme A / Scheme B -- the top portion is the plan view, the bottom portion is the legend/plant schedule.
- SVG fill opacities must be 0.55+ to be visible through CAD linework (0.85+ for trees)
- Don't use CSS clip-path on img to crop PDF sections -- the coordinates are fragile and the rendering differs per browser. Use PIL to pre-crop the images.
- Make sure all images are either absolute filesystem paths or in the same folder as the HTML
- For PDF export: set the browser print dialog to Save as PDF with A3 or A1 paper size and Background graphics checked
- Browser screenshot only captures viewport -- for full A1 boards you MUST zoom out until the whole board fits, OR use browser Print/Save as PDF for higher quality
- Vision_analyze for CAD PDFs: when built-in vision fails (connection errors), crop the rendered page into halves/thirds and analyze each separately for more reliable results
- Check plant lists against source boards before reusing species -- the user may explicitly require different plants from a reference board
- **Chinese filenames cause browser timeout**: HTML files with Chinese characters in the filename may fail to load in the Hermes browser (timeout). Always save with an ASCII filename first, verify rendering, then rename if needed.
- **SVG filter overload**: Complex SVG filters (multiple feTurbulence instances) cause severe slowdown or timeout in the browser. For artistic watercolor effects, use layered transparency instead of filters.
- **CKK style key**: The signature CKK style is defined by warm beige paths/plazas (#e8d5b0), directional tree shadows (offset -20° ellipse), vibrant flower accents, and semi-transparent tree canopies over visible CAD linework.

## Pitfalls

- ezdxf has no `add_rect()` — use `add_lwpolyline()` with 5 points (closed polygon)
- AutoCAD may not render the DXF perfectly — use `units=units.MM` and R2010 format for best compatibility
- DWG text extraction via byte patterns only works reliably with short room names; longer text is fragmented in the binary format
- PyMuPDF text extraction may miss text in CAD-generated PDFs — room labels are often vector paths, not text. Use page rendering (images) instead
- Chinese room names in DWG are encoded in GBK, not UTF-8 — must use correct byte patterns for searching
- When rendering PDF pages: `Matrix(2, 2)` = ~144 DPI; use `Matrix(3, 3)` or higher for sharp looking output
- **Small DWG files (under 200KB) may be skeleton/student files** — room labels and detailed geometry may be missing or stored differently than production CAD files
- **User preference: always generate double-line walls** when asked to "adjust" or "fix" a floor plan — single-line walls look like sketches, double-line walls look like real CAD drawings
- **PIL cropping is more reliable than fitz clip regions** — `fitz.Pixmap.save()` with clip can fail with "Invalid bandwriter header" for non-standard rectangles; always render full page then crop with PIL instead
