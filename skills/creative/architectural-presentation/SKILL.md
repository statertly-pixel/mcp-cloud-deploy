---
name: architectural-presentation
title: Architectural Presentation Board Generator
description: Create A3/A4 HTML presentation boards from CAD PDF/DWG exports, crop/extract drawings, colorize elevations, and compose professional layout boards.
---

# Architectural Presentation Board

Generate professional architectural presentation boards (展板) from CAD source files — for architecture/landscape students submitting design projects.

## When to use

- User has a CAD PDF or DWG export with floor plans and elevations on one page
- User wants a presentation board (A3/A4 vertical) with title, description, plans, elevations, renderings
- User provides a reference layout image to follow
- User needs elevation drawings colorized/rendered from line drawings

## Workflow

### 1. Extract source images from PDF

Use PyMuPDF (`fitz`) to render at high resolution, then PIL to crop:

```python
import fitz, os
from PIL import Image

doc = fitz.open(pdf_path)
page = doc[0]
mat = fitz.Matrix(6, 6)  # 600 DPI for crisp output
pix = page.get_pixmap(matrix=mat)
pix.save(full_path)

img = Image.open(full_path)
crops = {
    "plan_1f": (left%, top%, right%, bottom%),  # as percentages
}
```

### 2. Get precise crop coordinates

Use `vision_analyze` on the full page to determine exact percentage-based boundaries for each drawing. Ask for each drawing's boundary as (left%, top%, right%, bottom%) with (0,0) at top-left. Save the coordinates — they're the most critical part.

### 3. Resize elevations to uniform size

```python
for name, img_src in elev_imgs.items():
    ratio = max_h / img_src.height
    new_w = int(img_src.width * ratio)
    resized = img_src.resize((new_w, max_h), Image.LANCZOS)
    canvas = Image.new('RGB', (max_w, max_h), (255, 255, 255))
    x_offset = (max_w - new_w) // 2
    canvas.paste(resized, (x_offset, 0))
```

### 4. Render/colorize elevation drawings

Use OpenCV + PIL to fill regions with architectural colors:

- **Sky**: gradient from light blue to warm
- **Roof**: detect via dense line clusters in upper ~25%; fill dark gray + tile lines
- **Walls**: fill warm white; add eave shadows below roof line
- **Stone base**: fill warm gray at ~78-88% height; add random texture noise
- **Windows**: detect white regions between dark lines; fill light blue; add diagonal reflection streaks
- **Ground**: darken gradient at ~87%+; add grass noise
- **Landscape**: simple tree circles at ground level
- **Original linework**: draw on TOP of all fills to preserve architectural detail

Key color palette (BGR for OpenCV):

| Element | BGR | Description |
|---------|-----|-------------|
| Wall | (232, 238, 245) | warm white stucco |
| Roof | (60, 64, 70) | dark charcoal |
| Stone base | (175, 190, 208) | light stone |
| Glass | (155, 192, 225) | blue glass |
| Ground | (140, 155, 165) | muted ground |

**Important limitation**: This produces a stylized architectural illustration, NOT photorealistic 3D. For photorealism use SketchUp/V-Ray/Lumion.

### 5. Create HTML presentation board

Layout inspired by reference images (e.g. "云阶居"):

```
┌─────────────────┬────────────────┐
│ Title (left)    │ Rendering      │
│ Desc text       │ image (right)  │
├─────────────────┤                │
│ Plans 1:100     │                │
│ 一层 + 二层      │                │
├─────────────────┴────────────────┤
│ Elevations 1:100                 │
│ 正面 │ 背面 │ 侧面 (2+1 grid)   │
├──────────────────────────────────┤
│ Footer                           │
└──────────────────────────────────┘
```

CSS techniques:
- `@page` for print sizing (A3: 297×420mm, A4: 210×297mm)
- `flex`/`grid` layout
- `-webkit-print-color-adjust: exact` for background printing
- Two pages in one HTML: A4 then A3

### 6. Background styling

Ink-wash landscape background via CSS gradients:

```css
.bg-mountains {
  background:
    radial-gradient(ellipse 60% 45% at 20% 100%, rgba(180,195,200,0.12) 0%, transparent 100%),
    radial-gradient(ellipse 50% 50% at 75% 100%, rgba(160,180,190,0.10) 0%, transparent 100%),
    linear-gradient(180deg, rgba(230,225,215,0.3) 0%, transparent 100%);
}
```

## Site Plan (总平面图) Creation

### Approach: Crop, Don't Erase

When creating a site plan from a CAD site map:
- **NEVER** erase contour lines/terrain lines when removing annotations
- Instead, **crop to a clean portion** of the site that avoids most text/dimension annotations
- Place the rendered roof plan on the clean area

### Steps

1. **Crop the site map** to a portion with clean terrain and minimal annotations
2. **Render the roof plan** (from 楼顶平面图 PDF):
   - Extract roof contour via binary threshold + morphological close
   - Fill with warm gray (BGR: 175, 165, 155)
   - Overlay ridge/detail lines from the original
   - Add directional shadow gradient
3. **Composite onto canvas** with ink-wash mountain background
4. **Position the roof** within the site boundary at appropriate scale
5. **Add** north arrow, scale (1:200), and title

### Roof Rendering Code Pattern

```python
roof_gray = cv2.cvtColor(roof, cv2.COLOR_BGR2GRAY)
_, roof_bin = cv2.threshold(roof_gray, 200, 255, cv2.THRESH_BINARY_INV)
roof_filled = cv2.morphologyEx(roof_bin, cv2.MORPH_CLOSE, np.ones((10,10)))
ctrs, _ = cv2.findContours(roof_filled, cv2.RETR_EXTERNAL, ...)
roof_contour = max(ctrs, key=cv2.contourArea)
roof_mask = np.zeros((rh, rw), dtype=np.uint8)
cv2.drawContours(roof_mask, [roof_contour], -1, 255, -1)
roof_colored = np.ones((rh, rw, 3), dtype=np.uint8) * 255
roof_colored[roof_mask > 0] = (175, 165, 155)  # warm gray
_, rd = cv2.threshold(roof_gray, 110, 255, cv2.THRESH_BINARY_INV)
roof_colored[rd > 0] = (50, 50, 50)  # ridge lines
```

### Pitfalls
- **Chinese characters in file paths**: OpenCV's `cv2.imread` FAILS with Unicode/Chinese paths. Always use PIL to read, then convert: `pil_img = Image.open(path); cv_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)`. Save the same way in reverse.
- **cv2.imwrite also fails** with Chinese paths — use `Image.fromarray(cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)).save(path)` instead.
- **Dashed boundary lines** on the site map are hard to fully erase — better to crop around them.

## Board Layout: Three-Column Bottom Row

When adding a site plan to the board, restructure the bottom section to **three equal columns**:

```
┌─────────┬─────────┬─────────┐
│ Plans   │ Elevs   │ Site    │
│ 1:100   │ 1:100   │ 1:200   │
│ 一层     │ 正面渲染 │ 鸟瞰渲染 │
│ 二层     │ 背面渲染 │         │
│         │ 侧面渲染 │         │
└─────────┴─────────┴─────────┘
```

CSS: Use `.bt-row-3 { display: flex; gap: 4mm; }` with `.bt-col { flex: 1; }` for equal columns.

## DWG Room Name Extraction (Binary Search)

When you need to identify which CAD file matches a target layout and only DWG files are available:

```python
# Search for GBK-encoded Chinese room names in DWG binary
room_patterns = {
    '客厅': b'\xbf\xcd\xcc\xfc',
    '卧室': b'\xce\xd4\xca\xd2',
    '厨房': b'\xb3\xfe\xb7\xbf',
    # ... etc
}
with open(dwg_path, 'rb') as f:
    data = f.read(2*1024*1024)
for name, pattern in room_patterns.items():
    if pattern in data:
        count = data.count(pattern)
```

This lets you score each DWG file by how many target room names it contains.

## Pitfalls

- **Crop precision**: Use `vision_analyze` on the FULL page to get exact drawing boundaries. Adjust percentages until each drawing is cleanly isolated with no adjacent content. Verify each crop with vision_analyze separately.
- **Elevation size mismatch**: Always resize elevations to a uniform target size after cropping for balanced layout. Use max_w/max_h approach with white padding.
- **Color sampling**: Auto-sampling from perspective renderings often picks wrong areas (shadows). Hardcode architectural colors instead. Never trust sampled colors from 3D perspective renderings.
- **Building detection**: OpenCV contour detection can fail on sparse CAD linework. Use position-based heuristics (roof=top25%, base=bottom10%) as fallback.
- **Title cropping**: When "一层平面图" shows as "层平面图" (missing 一), extend the LEFT boundary of the crop by 1-2%.
- **Elevation roof cut off**: When the roof peak is missing, extend the TOP boundary by 2-3%.
- **HTML print scaling**: Test print preview before finalizing. Use `mm` units and fixed paper sizes.
- **Chinese font fallback**: Add `'Microsoft YaHei'` to font-family for systems without Google Fonts. Use `cv2.FONT_HERSHEY_SIMPLEX` only for ASCII — for Chinese text in rendered images, use PIL's `ImageDraw.text()` instead.
- **DWG is not directly editable**: Convert to DXF for code edits, or extract PDF for image-based processing.
- **Elevation rendering ≠ photorealistic**: 2D image processing creates stylized architectural illustrations, not 3D renderings. Set expectations: "For true photorealism, use SketchUp/V-Ray/Lumion."
- **Saving images with Chinese filenames**: Always use PIL's `.save()` for paths with Chinese characters. `cv2.imwrite()` does not handle Unicode paths on Windows.
