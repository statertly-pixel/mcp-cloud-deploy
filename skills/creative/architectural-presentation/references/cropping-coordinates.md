# CAD Drawing Crop Coordinates

## Methodology for extracting drawings from a single-page CAD PDF

When a CAD PDF contains multiple drawings (floor plans + elevations) on one page, use this process to crop each one cleanly.

## Step 1: Render at high resolution

```python
import fitz
doc = fitz.open(pdf_path)
page = doc[0]
mat = fitz.Matrix(6, 6)  # 600 DPI — high enough for crisp text
pix = page.get_pixmap(matrix=mat)
pix.save("full_page.png")
w, h = pix.width, pix.height  # save these for percentage calculation
```

## Step 2: Get precise boundaries via vision_analyze

Ask: *"Give me each drawing's precise boundary as (left%, top%, right%, bottom%) percentages, with (0,0) at top-left and (100%,100%) at bottom-right. Ensure boundaries are tight but exclude adjacent drawings."*

The model will return coordinates like:
```
一层平面图: (14%, 40%, 47%, 65%)
二层平面图: (16%, 66%, 47%, 95%)
正面立面图: (58%, 71%, 88%, 86%)
```

## Step 3: Crop with PIL

```python
from PIL import Image
img = Image.open("full_page.png")
w, h = img.size

crops = {
    "一层平面": (14, 40, 47, 65),
    "二层平面": (16, 66, 47, 95),
    "正面立面": (58, 71, 88, 86),
    "背面立面": (59.5, 57, 84.5, 71),
    "侧面立面": (61.5, 41, 81, 55.5),
}

for name, (l, t, r, b) in crops.items():
    box = (int(w*l/100), int(h*t/100), int(w*r/100), int(h*b/100))
    cropped = img.crop(box)
    cropped.save(f"{name}.png")
```

## Step 4: Verify with vision_analyze

Always check the output with `vision_analyze` to confirm:
- No adjacent drawing content mixed in
- Drawing titles are complete (e.g. "一层平面图" not "层平面图")
- Roof top is not cut off in elevations
- Floor plan bottom doesn't include next floor's text

## Common coordinate traps

| Issue | Fix |
|-------|------|
| Title character cut off ("层平面图" missing "一") | Extend left boundary 1-2% leftward |
| Elevation roof missing | Extend top boundary 2-3% upward |
| Adjacent plan text bleeding in | Tighten boundary by 1-2% on the affected side |
| Elevation title missing ("正面立面图") | Extend bottom boundary 1-2% downward |

## Resizing to uniform dimensions

After cropping three elevations (front, back, side), they'll have different pixel sizes. Resize all to the same height:

```python
elev_imgs = {name: Image.open(f"{name}.png") for name in elev_names}
max_h = max(img.height for img in elev_imgs.values())
max_w = max(img.width for img in elev_imgs.values())

for name, img_src in elev_imgs.items():
    ratio = max_h / img_src.height
    new_w = int(img_src.width * ratio)
    resized = img_src.resize((new_w, max_h), Image.LANCZOS)
    canvas = Image.new('RGB', (max_w, max_h), (255, 255, 255))
    x_offset = (max_w - new_w) // 2
    canvas.paste(resized, (x_offset, 0))
    canvas.save(f"{name}_统一.png")
```

## Site Plan Cropping (总平面图)

When creating a site plan from a site map PDF:

### Approach: Crop, Don't Erase

**NEVER** erase contour lines/terrain lines when trying to remove annotations. Instead:
1. **Crop to a clean portion** of the site that naturally avoids most text/dimension annotations
2. Place the rendered roof plan there

### Typical Crop Coordinates

For a site map with annotations around the perimeter:
- Crop to upper/middle area: ~X:15%-72%, Y:18%-65%
- This avoids most dimension numbers while keeping terrain and road
- Adjust based on actual annotation positions

### Placement within the cropped site

```python
# Site cropped and resized
sr = cv2.resize(site_cropped, (int(cw*scale), int(ch*scale)))
ssh, ssw = sr.shape[:2]
sx, sy = int(canvas_w*0.08), int(canvas_h*0.15)
canvas[sy:sy+ssh, sx:sx+ssw] = sr

# Roof scaled and positioned
rrs = cv2.resize(roof_rendered, (int(rw*roof_scale), int(rh*roof_scale)))
rsh, rsw = rrs.shape[:2]
rx = sx + int(ssw * 0.25)  # position within site
ry = sy + int(ssh * 0.08)

# Blend roof onto canvas (only non-white pixels)
rg = cv2.cvtColor(rrs, cv2.COLOR_BGR2GRAY)
_, rf = cv2.threshold(rg, 240, 255, cv2.THRESH_BINARY_INV)
for y in range(rsh):
    for x in range(rsw):
        if rf[y, x] > 0 and ry+y < ch and rx+x < cw:
            canvas[ry+y, rx+x] = rrs[y, x]
```
