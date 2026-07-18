# Landscape Architecture Presentation Board Patterns

Reference for creating planting design (植物配置) presentation boards as self-contained HTML, emulating professional Chinese landscape architecture board styles (CKK.jpg, CKK2.jpg).

## Board Layout Reference (仿CKK风格)

### Board 1 — 总览 + 植物表 + 场景效果 (CKK.jpg style)

| Zone | Content | CSS Technique |
|------|---------|--------------|
| **Header** | Chinese title + English subtitle | `border-bottom: 2px solid #000`, serif/sans-serif mix |
| **Master Plans** | 2 colored plans side by side | `display: flex; gap: 10mm`, `<img>` from PDF crops |
| **Plant Schedule** | 9-column table with SVG icons | `<table>` with alternating row colors, `nth-child(even)` |
| **Scene Effects** | 2×2 grid of planting scenes | `display: grid; grid-template-columns: 1fr 1fr` |
| **Footer** | Project info + scale + date | `border-top: 1px solid #ccc; justify-content: space-between` |

### Board 2 — 方案对比 + 植物图例 (CKK2.jpg style)

| Zone | Content | CSS Technique |
|------|---------|--------------|
| **Header** | Campus name + comparison subtitle | Same as Board 1 |
| **Scheme Cards** | Two side-by-side with plan image + tags + description | `.scheme-card` with border, `.tag` inline spans |
| **Compass + Scale** | SVG compass rose + graphic scale bar | SVG for compass, alternating divs for scale |
| **Plant Legend** | 2×3 grid of species with SVG icons | `grid-template-columns: 1fr 1fr 1fr` |
| **Strategy** | 3-column canopy/shrub/groundcover | `display: flex; gap: 5mm` with colored backgrounds |

## SVG Botanical Illustration Library

All SVGs are self-contained inline — no external assets. Use the `viewBox` attribute for consistent sizing.

### SCALE: Canopy Trees

**Large deciduous/canopy (浙江樟 style):**
```html
<svg viewBox="0 0 70 70" width="70" height="70">
  <circle cx="35" cy="35" r="30" fill="#1d4a17" opacity="0.85"/>
  <circle cx="35" cy="35" r="20" fill="#2d5a27" opacity="0.7"/>
  <circle cx="35" cy="35" r="10" fill="#3a7a32" opacity="0.5"/>
  <!-- Leaf veins -->
  <line x1="35" y1="8" x2="25" y2="18" stroke="rgba(255,255,255,0.3)" stroke-width="0.8"/>
  <line x1="35" y1="8" x2="45" y2="18" stroke="rgba(255,255,255,0.3)" stroke-width="0.8"/>
  <line x1="35" y1="12" x2="18" y2="28" stroke="rgba(255,255,255,0.3)" stroke-width="0.8"/>
  <line x1="35" y1="12" x2="52" y2="28" stroke="rgba(255,255,255,0.3)" stroke-width="0.8"/>
  <!-- Trunk -->
  <rect x="32" y="55" width="6" height="10" fill="#5a3a1a"/>
</svg>
```

**Medium canopy (香樟 style):**
```html
<svg viewBox="0 0 65 65" width="65" height="65">
  <circle cx="33" cy="33" r="28" fill="#2d5a27" opacity="0.85"/>
  <circle cx="33" cy="33" r="18" fill="#3a7a32" opacity="0.65"/>
  <circle cx="33" cy="33" r="8" fill="#4a8a3e" opacity="0.5"/>
  <line x1="33" y1="8" x2="20" y2="20" stroke="rgba(255,255,255,0.25)" stroke-width="0.7"/>
  <line x1="33" y1="8" x2="46" y2="20" stroke="rgba(255,255,255,0.25)" stroke-width="0.7"/>
  <rect x="30" y="50" width="6" height="10" fill="#5a3a1a"/>
</svg>
```

**Full tree with trunk (for scene renderings):**
```html
<svg viewBox="0 0 60 70" width="60" height="70">
  <!-- Trunk -->
  <path d="M28,60 Q27,45 30,35" stroke="#8B6914" stroke-width="6" fill="none"/>
  <path d="M32,60 Q33,45 30,35" stroke="#8B6914" stroke-width="6" fill="none"/>
  <!-- Canopy -->
  <ellipse cx="30" cy="22" rx="22" ry="24" fill="#2d5a27" opacity="0.9"/>
  <ellipse cx="30" cy="22" rx="13" ry="15" fill="#3a7a32" opacity="0.6"/>
  <ellipse cx="30" cy="22" rx="6" ry="8" fill="#4a8a3e" opacity="0.4"/>
</svg>
```

### SHRUB: Rounded / Star-Pattern

**Photinia-style shrub:**
```html
<svg viewBox="0 0 55 55" width="55" height="55">
  <circle cx="28" cy="28" r="22" fill="#4a8a3e" opacity="0.85"/>
  <!-- Star pattern -->
  <polygon points="28,10 32,22 45,22 34,30 38,42 28,34 18,42 22,30 11,22 24,22"
    fill="rgba(255,255,255,0.25)"/>
</svg>
```

**Rounded shrub ball (修剪球):**
```html
<svg viewBox="0 0 45 45" width="45" height="45">
  <circle cx="23" cy="23" r="20" fill="#5a9a4a" opacity="0.85"/>
  <circle cx="23" cy="23" r="14" fill="#6aab5a" opacity="0.5"/>
  <circle cx="23" cy="23" r="7" fill="none" stroke="rgba(255,255,255,0.3)" stroke-width="0.8"/>
</svg>
```

### HEDGE: Continuous / Dashed-ring

**French Holly hedge:**
```html
<svg viewBox="0 0 55 55" width="55" height="55">
  <circle cx="28" cy="28" r="22" fill="#6aab5a" opacity="0.8"/>
  <circle cx="28" cy="28" r="16" fill="none" stroke="rgba(255,255,255,0.4)" stroke-width="1" stroke-dasharray="3,2"/>
  <circle cx="28" cy="28" r="10" fill="none" stroke="rgba(255,255,255,0.3)" stroke-width="1" stroke-dasharray="2,3"/>
</svg>
```

**Hedge wall (linear):**
```html
<svg viewBox="0 0 80 50" width="80" height="50">
  <rect x="0" y="20" width="80" height="25" rx="8" fill="#5a9a4a" opacity="0.8"/>
  <rect x="0" y="15" width="80" height="18" rx="8" fill="#6aab5a" opacity="0.7"/>
  <circle cx="10" cy="15" r="6" fill="#4a8a3e"/>
  <circle cx="25" cy="12" r="7" fill="#4a8a3e"/>
  <circle cx="40" cy="15" r="6" fill="#4a8a3e"/>
  <circle cx="55" cy="12" r="7" fill="#4a8a3e"/>
  <circle cx="70" cy="15" r="6" fill="#4a8a3e"/>
</svg>
```

### GROUNDCOVER: Clumping

**Iris (leaf blades + purple flower):**
```html
<svg viewBox="0 0 50 60" width="50" height="60">
  <path d="M10,55 Q15,35 12,15 Q14,12 16,15 Q15,35 22,55" fill="#5a9a4a" opacity="0.8"/>
  <path d="M22,55 Q27,32 26,10 Q28,7 30,10 Q28,32 34,55" fill="#5a9a4a" opacity="0.8"/>
  <path d="M34,55 Q38,38 36,18 Q38,15 40,18 Q39,38 42,55" fill="#5a9a4a" opacity="0.8"/>
  <ellipse cx="14" cy="12" rx="5" ry="3" fill="#6a5acd"/>
  <ellipse cx="28" cy="8" rx="5" ry="3" fill="#6a5acd"/>
  <ellipse cx="38" cy="16" rx="5" ry="3" fill="#6a5acd"/>
</svg>
```

**Tulip (cup flower):**
```html
<svg viewBox="0 0 45 55" width="45" height="55">
  <path d="M22,50 Q18,35 16,20 Q14,15 18,12 Q22,8 22,5 Q22,8 26,12 Q30,15 28,20 Q26,35 22,50Z"
    fill="#e83030" opacity="0.8"/>
  <path d="M16,20 Q22,18 28,20" stroke="#c81010" stroke-width="0.8" fill="none"/>
  <ellipse cx="22" cy="14" rx="3" ry="1.5" fill="#ffcc00" opacity="0.6"/>
  <!-- Stems -->
  <path d="M12,50 Q10,54 8,52" stroke="#5a9a4a" stroke-width="1.5" fill="none"/>
  <path d="M22,50 Q22,55 22,53" stroke="#5a9a4a" stroke-width="1.5" fill="none"/>
  <path d="M32,50 Q34,54 36,52" stroke="#5a9a4a" stroke-width="1.5" fill="none"/>
</svg>
```

**General grass / sedge:**
```html
<svg viewBox="0 0 40 40" width="40" height="40">
  <path d="M8,35 Q10,25 6,18" stroke="#5a9a4a" stroke-width="2" fill="none"/>
  <path d="M20,35 Q22,22 18,14" stroke="#5a9a4a" stroke-width="2" fill="none"/>
  <path d="M32,35 Q34,25 30,18" stroke="#5a9a4a" stroke-width="2" fill="none"/>
</svg>
```

## Color Palette for Landscape Boards

| Role | Hex | Usage |
|------|-----|-------|
| Dark canopy | `#1d4a17` | Large trees (浙江樟) |
| Medium canopy | `#2d5a27` | Standard trees (香樟) |
| Light canopy | `#3a7a32` | Small trees |
| Shrub green | `#4a8a3e` | Shrubs (石楠) |
| Hedge green | `#6aab5a` | Hedges (法国冬青) |
| Grass green | `#5a9a4a` | Groundcover |
| Trunk brown | `#8B6914` | Tree trunks |
| Purple flower | `#6a5acd` | Iris flowers |
| Red flower | `#e83030` | Tulips |
| Yellow accent | `#e8a030` / `#ffcc00` | Flower centers |
| Black | `#111` | Headers, table text |
| White | `#fff` | Background |
| Light gray | `#fafaf8` | Card backgrounds |
| Border | `#ccc` / `#ddd` | Card borders |

## Plant Schedule Table Template

```html
<table class="plant-table">
  <thead>
    <tr>
      <th>编号</th><th>图例</th><th>植物名称</th>
      <th>拉丁学名</th><th>类型</th><th>规格（H×W）</th>
      <th>数量</th><th>观赏特性</th><th>备注</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>01</td>
      <td><!-- SVG icon --></td>
      <td><strong>浙江樟</strong></td>
      <td class="latin-name">Cinnamomum chekiangense</td>
      <td>常绿大乔木</td>
      <td>H=12~18m<br>W=6~10m</td>
      <td>12</td>
      <td>树冠浓密，叶色深绿有光泽</td>
      <td>基调树种，中心区遮荫</td>
    </tr>
  </tbody>
</table>
```

```css
.plant-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 9.5pt;
}
.plant-table th {
  background: #000;
  color: #fff;
  padding: 2.5mm 3mm;
  border: 1px solid #000;
}
.plant-table td {
  padding: 2mm 3mm;
  border: 1px solid #999;
  text-align: center;
  vertical-align: middle;
}
.plant-table tr:nth-child(even) {
  background: #f8f8f6;
}
.plant-table .latin-name {
  font-style: italic;
  font-size: 8pt;
  color: #555;
}
```

## SVG Overlay Technique: Rendering CAD to Colored Master Plan

The most reliable approach for turning CAD linework into a CKK-style colored aerial plan is placing an **SVG color overlay on top of the CAD image** using absolute positioning.

### HTML Structure

```html
<div class="plan-wrapper" style="position: relative;">
  <!-- CAD base plan as an image -->
  <img class="cad-base" src="full_page.png" alt="CAD Plan"
    style="width:100%; display: block; position: relative; z-index: 1;">
  
  <!-- SVG color overlay positioned absolutely on top -->
  <div class="plan-overlay" style="position: absolute; top: 0; left: 0;
        width: 100%; height: 100%; z-index: 2; pointer-events: none;">
    <svg viewBox="0 0 W H" preserveAspectRatio="xMidYMid meet"
      style="width:100%;height:100%;">
      ... colored elements ...
    </svg>
  </div>
</div>
```

The SVG `viewBox` must match the rendered image pixel dimensions (e.g., `0 0 3572 5613` for a 6x render). SVG elements at pixel coordinates then align perfectly with the CAD beneath.

### Color Elements to Add

**Lawn base** (soft green wash over whole plan area):
```html
<rect x="0" y="0" width="3572" height="5613" fill="#b8d0a0" opacity="0.55"/>
```

**Plazas and paved areas** (warm beige, key CKK style element):
```html
<circle cx="1550" cy="750" r="200" fill="#e8d5b0" opacity="0.55"/>
<rect x="2100" y="780" width="55" height="55" rx="3" fill="#e8d5b0" opacity="0.55"/>
```

**Paths** (warm beige stroke, wider than CAD lines):
```html
<path d="M 350,250 L 650,450 L 950,570 L 1250,670 ..."
  stroke="#e0cea8" stroke-width="40" fill="none" opacity="0.45"/>
```

**Tree canopies** (dark/medium green circles positioned over CAD tree symbols):
```html
<!-- Large trees: darker, bigger radius -->
<circle cx="1480" cy="750" r="85" fill="#1a5c20" opacity="0.85"/>
<!-- Medium trees: slightly lighter -->
<circle cx="1560" cy="300" r="65" fill="#2a7530" opacity="0.85"/>
```

**Hedges/shrubs** (medium green, smaller):
```html
<circle cx="370" cy="220" r="18" fill="#307830" opacity="0.75"/>
```

**Flower accents** (small colorful dots for seasonal color):
```html
<circle cx="1320" cy="650" r="15" fill="#d05050" opacity="0.85"/>
<circle cx="1450" cy="620" r="12" fill="#a060c0" opacity="0.85"/>
```

### Color Formula for CKK-style Rendering

| Element | Color | Hex | Opacity | Notes |
|---------|-------|-----|---------|-------|
| Lawn | Soft green | `#b8d0a0` | 0.55 | Background wash |
| Plaza/paving | Warm beige | `#e8d5b0` | 0.55 | Key CKK signature color |
| Paths | Tan beige | `#e0cea8` | 0.45 | Stroke, wider than CAD |
| Large tree canopy | Deep forest green | `#1a5c20` | 0.85 | Opaque, covers CAD symbol |
| Medium tree canopy | Mature green | `#2a7530` | 0.85 | Medium-dark |
| Shrub/hedge | Mid green | `#307830` / `#4a9040` | 0.75 | Smaller radius |
| Flower accents | Red/purple/yellow | varies | 0.85 | Small radius 10-15px |

**Key principle**: overlay opacities must be high enough (0.55+) to be visible through the CAD linework. The CAD lines are kept at `z-index: 1` and the SVG colors at `z-index: 2` with `pointer-events: none` so they layer visually on top of the white background but the black lines remain partially visible through semi-transparent fills.

### Determining Element Coordinates

Use `vision_analyze` to locate features on the full-page render, then convert to SVG coordinates:
1. Render at known resolution (e.g., 3572x5613)
2. Ask vision for percentage-based positions of key features
3. Convert: SVG_x = percentage_x * render_width / 100, SVG_y = percentage_y * render_height / 100
4. Crop the plan area from the full render and use the same crop box for SVG viewBox alignment

When vision is unavailable, crop the rendered page into halves/thirds and analyze each separately -- smaller images are more likely to succeed.

### Pitfall: One Plan, Not Two Schemes

A PDF planting plan that fills a tall portrait page with a plan on top and legend on bottom is a SINGLE design -- do not split it into "Scheme A" / "Scheme B". The top portion is the plan view; the bottom portion is the legend and plant schedule. If you crop the page into two and the bottom portion shows the same layout with a legend below, it is one continuous design layout, not two alternatives.

### CKK2-Style Enhanced Rendering Details

For the more photorealistic CKK2 rendering style, add these enhancements to the basic SVG overlay:

**Directional Tree Shadows (key for CKK2 look):**
Add semi-transparent ellipses offset to the lower-right before drawing the canopy fills. Use a Gaussian blur for softness.

```html
<defs>
  <filter id="shadow"><feGaussianBlur stdDeviation="8"/></filter>
</defs>

<!-- Tree shadows -- offset elliptical, rotated ~-20 degrees -->
<g fill="rgba(0,0,0,0.10)" filter="url(#shadow)">
  <ellipse cx="1030" cy="540" rx="55" ry="40" transform="rotate(-20 1030 540)"/>
  <ellipse cx="1130" cy="590" rx="58" ry="42" transform="rotate(-20 1130 590)"/>
  <!-- ... one per tree -->
</g>
```

Shadow formula: for a tree at (cx, cy) with canopy radius r:
- Shadow center: (cx + r*0.35, cy + r*0.45)
- Shadow rx = r * 1.15, ry = r * 0.65
- Rotate ~ -20 degrees around shadow center
- Fill opacity: 0.08-0.12 (lighter for medium trees, darker for large)

**Flower Bed Color Zones:**
Use small-diameter colored circles grouped by hue zone. CKK2 uses four flower color families:

```html
<g filter="url(#fBlur)">
  <!-- Red zone (郁金香 red) -->
  <circle cx="890" cy="440" r="10" fill="#d05050" opacity="0.85"/>
  <circle cx="880" cy="435" r="8" fill="#e06060" opacity="0.85"/>
  
  <!-- Purple zone (鸢尾) -->
  <circle cx="980" cy="418" r="9" fill="#8050c0" opacity="0.80"/>
  <circle cx="990" cy="412" r="7" fill="#9060d0" opacity="0.80"/>
  
  <!-- Yellow zone -->
  <circle cx="1070" cy="400" r="9" fill="#e0b030" opacity="0.85"/>
  <circle cx="1060" cy="393" r="8" fill="#f0c040" opacity="0.85"/>
  
  <!-- Orange zone -->
  <circle cx="475" cy="540" r="8" fill="#d08030" opacity="0.80"/>
</g>
```

**Different Grass Zones:**
Add soft elliptical overlays in slightly different green tones to indicate meadow vs maintained lawn:

```html
<!-- Light meadow zone -->
<ellipse cx="1050" cy="500" rx="350" ry="280" fill="#c0d8a8" opacity="0.30"/>
<!-- Another zone -->
<ellipse cx="550" cy="670" rx="200" ry="170" fill="#c0d8a8" opacity="0.25"/>
```

**Complete Rendering Layer Stack (CKK2 style, back to front):**
1. Lawn base (`<rect>` with green fill, op 0.55-0.60)
2. Grass zone variation (light green ellipses, op 0.20-0.30)
3. Plazas and paved areas (warm beige, op 0.55-0.70)
4. Paths (warm beige stroke, op 0.45-0.55)
5. Tree shadows (directional ellipses, op 0.08-0.12, blurred)
6. Tree canopies - large (dark green circles, op 0.85-0.90)
7. Tree canopies - medium (medium green circles, op 0.85-0.88)
8. Tree highlights (lighter green overlay circles, op 0.40-0.60)
9. Shrubs (mid-green circles, op 0.75-0.80)
10. Hedges (continuous green rects, op 0.60-0.75)
11. Flower accents (small colored circles, op 0.80-0.85, blurred)
12. CAD linework overlay (original image at z-index 3, opacity 0.45, no mix-blend-mode)

The CAD overlay must NOT use `mix-blend-mode: multiply` -- it washes out all the color work underneath. Use plain `opacity: 0.45` instead.

## Alternative Approach: Direct Pre-Rendered Image

When the user already has a professionally rendered master plan image (e.g., `植物配置.png`), skip the SVG overlay entirely. Use the rendered image directly as the colored plan:

```html
<div class="sec-title">■ 彩色总平面 · Colored Master Plan</div>
<img class="plan-img" src="植物配置.png" alt="彩色总平面图">
```

Benefits:
- Much simpler (no SVG coordinate matching)
- Higher quality (professional rendering software beats SVG circles)
- Faster to produce

When to use SVG overlay vs. direct image:
- **SVG overlay**: When only CAD linework is available and you need to colorize it
- **Direct image**: When user provides a pre-rendered plan, or when professional rendering software (Photoshop, Lumion, Twinmotion) was used

Even with a direct image, you still need the plant schedule table and scene effects below it — the rendered image only replaces the plan section.

## Alternative Board 2: Plant Guide + Strategy + Section

When there is only ONE plan (not two comparison schemes), Board 2 can be a **plant guide board** instead of a scheme comparison:

| Zone | Content | Notes |
|------|---------|-------|
| **Header** | 植物图鉴 · Plant Guide | Same style as Board 1 |
| **Botanical Grid** | 3×2 cards with plant illustrations | Each card: SVG illustration + Chinese/Latin name + type tag + description + specs |
| **Strategy** | 3-column canopy/shrub/groundcover | Description of each layer's design intent |
| **Planting Section** | A-A' cross-section SVG + legend | Shows vertical layering with color-coded legend |

### Plant Card Template

Each card in the botanical grid:

```html
<div class="pcard">
  <div class="icon-bot"><!-- SVG botanical illustration --></div>
  <div class="cn">浙江樟</div>
  <div class="la">Cinnamomum chekiangense</div>
  <div class="type">常绿大乔木</div>
  <div class="desc">Short description with growing notes.</div>
  <div class="specs">
    <span><strong>高度</strong>12~18m</span>
    <span><strong>冠幅</strong>6~10m</span>
    <span><strong>数量</strong>12株</span>
  </div>
</div>
```

### Planting Section SVG

Inline SVG showing tree/shrub/groundcover vertical profile. Elements are drawn at pixel coordinates in the SVG viewBox, arranged left-to-right by height:

```html
<svg viewBox="0 0 700 190">
  <!-- Ground -->
  <rect x="0" y="115" width="700" height="75" fill="#c8dbb5" rx="5"/>
  <!-- Large tree -->
  <rect x="185" y="80" width="5" height="35" fill="#5a3a10"/>
  <ellipse cx="188" cy="50" rx="42" ry="46" fill="#1a5c20" opacity="0.85"/>
  <ellipse cx="188" cy="50" rx="28" ry="30" fill="#2a7a35" opacity="0.6"/>
  <text x="188" y="150" text-anchor="middle">浙江樟</text>
  <!-- Medium tree -->
  <rect x="433" y="80" width="5" height="35" fill="#5a3a10"/>
  <ellipse cx="435" cy="55" rx="36" ry="38" fill="#287030" opacity="0.85"/>
  <!-- Hedge -->
  <rect x="555" y="100" width="3" height="15" fill="#5a3a10"/>
  <ellipse cx="565" cy="92" rx="22" ry="18" fill="#3a8030" opacity="0.8"/>
  <!-- Shrub -->
  <ellipse cx="300" cy="102" rx="16" ry="13" fill="#307830" opacity="0.8"/>
  <!-- Groundcover flowers -->
  <ellipse cx="300" cy="122" rx="6" ry="3.5" fill="#6a5acd" opacity="0.7"/>
  <circle cx="500" cy="118" r="3" fill="#d05050"/>
</svg>
```

Labels and legends go beside the section SVG, not inside it.

## Full Workflow: PDF Planting Plan to Board

```bash
# Step 1: Render PDF at high resolution
python3 -c "
import fitz
doc = fitz.open('plan.pdf')
page = doc[0]
mat = fitz.Matrix(6, 6)  # ~600 DPI
pix = page.get_pixmap(matrix=mat)
pix.save('full_page.png')
"

# Step 2: Crop plan sections using PIL, identify plan vs legend
python3 -c "
from PIL import Image
img = Image.open('full_page.png')
w, h = img.size
# Use brightness scan to find content vs white space
# The plan occupies roughly top 75%, legend takes bottom 25%
plan_area = img.crop((0, 0, w, int(h*0.75)))
plan_area.save('plan_main.png')
"

# Step 3: Build HTML board with SVG color overlay (see SVG Overlay Technique)
# Step 4: Open in browser, zoom out (Ctrl+-) to fit
# Step 5: Take screenshot or Print > Save as PDF
```

## Scene Effects Board (CKK(1).jpg Style)

A dedicated **场景效果** (Scene Effects) board shows 4 landscape nodes in a 2×2 grid. Each scene card contains a plan view (left) and perspective rendering (right) with a plant palette below.

### Layout

```html
<div class="sec-title">■ 场景效果 · Scene Renderings</div>
<div class="scene-grid" style="display: grid; grid-template-columns: 1fr 1fr; gap: 5mm;">
  <!-- Scene cards, each with: -->
  <div class="scene-card">
    <div class="zone-header">
      <span class="num-circle">①</span>
      <span class="zone-name">规则列植区</span>
      <span class="zone-en">Avenue Planting</span>
    </div>
    <div class="scene-body" style="display: flex; gap: 3mm;">
      <div class="left-col"><!-- Plan view SVG --></div>
      <div class="right-col"><!-- Perspective SVG + plant palette --></div>
    </div>
  </div>
</div>
```

Each scene card is approx 50% of board width, with left/right split inside.

### Scene Content Structure

| Component | Format | Purpose |
|-----------|--------|---------|
| **Plan view** (left) | SVG, 0.55 scale | Site plan showing tree positions, paths, layout |
| **Perspective** (right) | SVG | 3D-like view showing vertical layering, tree canopies |
| **Plant palette** (bottom-right) | SVG icons + labels | 3-4 plant species used in this scene |

### Plan View SVG (within each scene)

Scale to fit: `transform="translate(X,Y) scale(0.55)"` inside the scene SVG. Elements:
- Lawn base rect (light green, op 0.23-0.25)
- Paved/path areas (warm beige, op 0.4-0.55)
- Trees as circles (green, op 0.5-0.6, r=28-44 for big trees, r=25-34 for medium)
- Shrubs as smaller circles (darker green, op 0.4-0.5)
- Flower accents as tiny colored circles (red/purple/yellow, r=4-5)
- Hedge as rounded rect (green, op 0.4-0.5)
- Path as stroke (warm beige, op 0.3-0.4)

### Perspective View SVG (within each scene)

Artistic side view showing:
- Sky/ground background washes (op 0.25-0.35)
- Tree canopy layers (overlapping ellipses, op 0.25-0.35 combined)
- Tree trunks as stroke paths (brown, op 0.3-0.4, stroke-linecap="round")
- Shrubs as ellipses (green, op 0.35-0.45)
- Hedge as rect (green, op 0.28-0.35)
- Dappled sunlight spots (yellow, op 0.06-0.12)
- Flower clusters as circles (various colors, op 0.55-0.65)
- Scene label at bottom

### Plant Palette (per scene)

3-4 plant species shown as small SVG icons + text label, horizontally aligned:
```html
<g transform="translate(12,370)">
  <circle cx="12" cy="6" r="7" fill="#1a5c20" opacity="0.7"/>
  <text x="12" y="16" text-anchor="middle" font-size="5.5" fill="#444">浙江樟</text>
  <circle cx="62" cy="6" r="6.5" fill="#287030" opacity="0.7"/>
  <text x="62" y="16" text-anchor="middle" font-size="5.5" fill="#444">香樟</text>
  ...
  <text x="230" y="12" font-size="5" fill="#999" font-style="italic">Scene description</text>
</g>
```

The palette font size is 5.5-6px (small but legible on an A1 board).

### Typical Scene Assignments (from a campus planting plan)

| # | Scene Name | Key Plants | Design Feature |
|---|-----------|------------|----------------|
| ① | 规则列植区 / Avenue Planting | 浙江樟, 香樟, 石楠, 法国冬青 | Linear garden rooms with tree-lined paths |
| ② | 中心广场绿荫 / Central Plaza | 浙江樟, 香樟, 法国冬青 + flowers | Circular plaza surrounded by large canopy trees |
| ③ | 林下花境 / Understory Garden | 鸢尾, 郁金香, 香樟 | Flowering groundcover under tree canopy |
| ④ | 边界生态带 / Eco Boundary | 法国冬青, 石楠, 浙江樟, 香樟 | Continuous hedge with background trees |

## Watercolor/Artistic Rendering Technique (SVG, No Filters)

When the user requests 水彩/油画风 (watercolor/oil painting style), achieve the artistic effect WITHOUT SVG filters (feTurbulence/feDisplacementMap cause browser timeout on large SVGs). Use **layered transparency** instead:

### Core Technique: Multi-Layer Offsetting

Each tree canopy is rendered as 3 circles at slightly different positions and decreasing opacity:

```html
<circle cx="65" cy="70" r="28" fill="#1a5c20" opacity="0.6"/>     <!-- base layer -->
<circle cx="62" cy="68" r="26" fill="#1a5c20" opacity="0.35"/>    <!-- offset, lighter -->
<circle cx="68" cy="72" r="24" fill="#2a7a35" opacity="0.25"/>    <!-- offset, brighter -->
```

This creates a soft "watercolor bleed" edge effect — the color appears to spread into the paper like wet pigment.

### Watercolor Wash for Ground/Background

Background areas (lawn/meadow) use 2-3 offset rects at low opacity:

```html
<rect x="0" y="0" width="460" height="350" fill="#c8d8a8" opacity="0.23"/>
<rect x="2" y="2" width="456" height="346" fill="#c5d5a5" opacity="0.12"/>
<rect x="-1" y="-1" width="462" height="352" fill="#d0e0b0" opacity="0.08"/>
```

### Paper Texture Background

Use a warm off-white background to simulate watercolor paper:
```html
<rect width="580" height="400" fill="#f2ece0"/>              <!-- base -->
<rect width="580" height="400" fill="#efe9dd" opacity="0.5"/> <!-- depth -->
```

### "Brush Stroke" Effect for Flowers

Use multiple small circles clustered within a zone, each at slightly different opacity:
```html
<g opacity="0.55">
  <circle cx="85" cy="130" r="9" fill="#d05050"/>  <!-- main cluster -->
  <circle cx="100" cy="120" r="8" fill="#e0b040"/>  <!-- varied hue -->
  <circle cx="140" cy="100" r="9" fill="#8050c0"/>  <!-- second color -->
  <circle cx="75" cy="145" r="6" fill="#d05050"/>   <!-- scattered -->
</g>
```

### Oil Painting Impasto

For dense vegetation (hedges, shrub clusters), stack more layers (4-5 instead of 3) with less offset (1-2px) at higher opacity (0.45-0.55):

```html
<g opacity="0.45">
  <rect x="0" y="230" width="310" height="55" rx="27" fill="#3a8030"/>
  <rect x="2" y="234" width="306" height="47" rx="23" fill="#307030" opacity="0.3"/>
  <circle cx="40" cy="250" r="18" fill="#387038" opacity="0.25"/>
  <circle cx="95" cy="245" r="20" fill="#387038" opacity="0.25"/>
  <circle cx="155" cy="252" r="18" fill="#387038" opacity="0.25"/>
  <circle cx="210" cy="245" r="20" fill="#387038" opacity="0.25"/>
  <circle cx="265" cy="250" r="18" fill="#387038" opacity="0.25"/>
</g>
```

### Tree Trunks as Ink Brush Strokes

Instead of rectangles, use stroke paths with `stroke-linecap="round"` for an ink-brush feel:
```html
<path d="M 75,65 Q 70,105 65,150" stroke="#5a3a10" stroke-width="4" 
      fill="none" opacity="0.4" stroke-linecap="round"/>
```

### Dappled Sunlight Effect

Add soft yellow circles in the understory areas to simulate light filtering through canopy:
```html
<g opacity="0.08">
  <circle cx="120" cy="160" r="12" fill="#ffee88"/>
  <circle cx="170" cy="180" r="10" fill="#ffee88"/>
  <circle cx="200" cy="155" r="14" fill="#ffee88"/>
</g>
```

### Layer Stack (Watercolor Style)

1. Paper background (#f2ece0)
2. Sky wash (layered rects, op 0.12-0.25)
3. Ground wash (layered rects, op 0.12-0.23)
4. Plan elements: paths → garden rooms → trees → shrubs → hedges → flowers
5. Perspective elements: sky → background trees → trunks → shrubs → flowers → hedge → dappled light
6. Plant palette (at bottom, with text)

### Pitfall: Avoid feTurbulence/SVG Filters

SVG filters (especially `feTurbulence` + `feDisplacementMap`) cause browser timeouts in the Hermes browser environment. Achieve all watercolor effects purely through:
- Multi-layer overlapping (3 layers per element)
- Low opacities (0.08-0.6 range)
- Slight position offsets (2-5px)
- Gradient-free solid fills for predictable compositing

## Pitfalls (Landscape-Specific)

- **Vision_analyze flakiness**: If the vision tool gets connection errors on large PDF renders, crop the image into halves/thirds and analyze each separately.
- **Browser screenshot clipping**: The MCP screenshot captures only the viewport. For A1 boards (594×841mm), zoom out (Ctrl+minus 2-3 times) so the whole board fits, or use `Ctrl+P → Save as PDF` with A1 paper size.
- **Chinese filenames cause browser timeout**: HTML files with Chinese characters in the filename may fail to load in the Hermes browser (timeout). Always save with an ASCII filename first (`board4_scenes.html`), verify rendering, then rename. Or reference the file with its ASCII name only.
- **Google Fonts offline**: The boards reference Google Fonts (Noto Serif/Sans SC). If the system has no internet, fall back to local fonts: `font-family: 'Noto Serif SC', 'SimSun', 'SimHei', serif`.
- **Latin names**: Always include italicized Latin binomials in the plant table — it's a professional expectation for landscape architecture boards.
- **SVG filter overload**: Complex SVG filters (multiple feTurbulence instances) cause severe slowdown or timeout in the browser. For artistic effects, use layered transparency instead of filters.
- **One plan, not two schemes**: A single-page PDF planting plan is one design. The "top" portion is the plan view; the "bottom" is the legend/plant schedule. Do NOT split into Scheme A / Scheme B unless explicitly told the PDF contains alternatives.
