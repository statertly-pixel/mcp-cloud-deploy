---
name: color-palette-aesthetics
description: "Extract color palettes from images, generate harmonious color schemes, analyze aesthetics, and apply architectural color theory — 色彩提取、调色板生成、审美分析"
version: 1.0.0
author: Vivica
tags: [color, palette, aesthetics, design, color-theory, architectural-color, harmony]
category: creative
---

# Color Palette & Aesthetics (色彩搭配与审美)

Extract dominant colors from reference images, generate harmonious palettes, analyze architectural color schemes, and apply aesthetic principles to improve renderings and presentation boards.

## Python Dependencies

All installed:
- `colorthief` — Extract dominant/palette colors from images
- `colorgram.py` — Extract rich color palettes
- `haishoku` — Chinese aesthetic color extraction (ancient art-style)
- `webcolors` — Map RGB to color names
- `Pillow` — Image processing
- `opencv-python` — Advanced image analysis

## Basic Usage

```python
from colorthief import ColorThief
from PIL import Image
import json

# Extract dominant color from rendering
ct = ColorThief("rendering.png")
dominant = ct.get_color(quality=1)  # (R, G, B)
palette = ct.get_palette(color_count=6, quality=1)
print(f"Dominant: {dominant}")
print(f"Palette: {palette}")
```

## Core Functions

### 1. Extract Dominant Color Palette

```python
from colorthief import ColorThief
import webcolors

def extract_palette(image_path, n_colors=6):
    """Extract dominant palette from an image."""
    ct = ColorThief(image_path)
    dominant = ct.get_color(quality=1)
    palette = ct.get_palette(color_count=n_colors, quality=1)
    return {
        "dominant": dominant,
        "palette": palette,
        "names": [closest_color(rgb) for rgb in palette]
    }

def closest_color(rgb):
    """Find the closest named color."""
    try:
        return webcolors.rgb_to_name(rgb)
    except ValueError:
        min_d = float('inf')
        closest = None
        for name in webcolors.names:
            cr, cg, cb = webcolors.name_to_rgb(name)
            d = (rgb[0]-cr)**2 + (rgb[1]-cg)**2 + (rgb[2]-cb)**2
            if d < min_d:
                min_d = d
                closest = name
        return closest
```

### 2. Color Harmonies (Generate Complementary Schemes)

```python
import colorsys

def rgb_to_hsv(r, g, b):
    return colorsys.rgb_to_hsv(r/255, g/255, b/255)

def hsv_to_rgb(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return (int(r*255), int(g*255), int(b*255))

def complementary(color_rgb):
    """Generate complementary color scheme."""
    h, s, v = rgb_to_hsv(*color_rgb)
    comp_h = (h + 0.5) % 1.0
    return {
        "original": color_rgb,
        "complementary": hsv_to_rgb(comp_h, s, v),
        "triadic_1": hsv_to_rgb((h + 1/3) % 1.0, s, v),
        "triadic_2": hsv_to_rgb((h + 2/3) % 1.0, s, v),
        "analogous_1": hsv_to_rgb((h - 0.083) % 1.0, s*0.8, v),
        "analogous_2": hsv_to_rgb((h + 0.083) % 1.0, s*0.8, v),
        "monochromatic_1": hsv_to_rgb(h, s*0.6, v),
        "monochromatic_2": hsv_to_rgb(h, s, v*0.7),
    }
```

### 3. Architectural Color Analysis

```python
import cv2
import numpy as np
from collections import Counter

def analyze_architectural_colors(image_path):
    """Analyze image for architectural color distribution."""
    img = cv2.imread(image_path)
    if img is None:
        # Try PIL for Unicode paths
        pil_img = Image.open(image_path)
        img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    
    h, w, _ = img.shape
    
    # Split image into regions
    sky_region = img[:int(h*0.3), :, :]         # top 30%
    ground_region = img[int(h*0.85):, :, :]     # bottom 15%
    building_region = img[int(h*0.2):int(h*0.85), :, :]  # middle
    
    def avg_color(region):
        if region.size == 0:
            return (0, 0, 0)
        avg = np.mean(region, axis=(0, 1))
        return tuple(int(c) for c in avg)
    
    return {
        "sky_color": avg_color(sky_region),
        "building_color": avg_color(building_region),
        "ground_color": avg_color(ground_region),
        "overall_brightness": np.mean(img),
        "overall_contrast": np.std(img)
    }
```

### 4. Generate CSS Palette for Presentation Boards

```python
def palette_to_css(palette_rgb, prefix="arch"):
    """Generate CSS custom properties from a palette."""
    css_vars = []
    for i, (r, g, b) in enumerate(palette_rgb):
        hex_color = f"#{r:02x}{g:02x}{b:02x}"
        css_vars.append(f"  --{prefix}-color-{i+1}: {hex_color};")
    return ":root {\n" + "\n".join(css_vars) + "\n}"
```

## Architectural Color Theory

### Western Classical Palette
| Element | Color | Hex |
|---------|-------|-----|
| Stone/Marble | Warm white | #F5F0E8 |
| Brick | Terracotta | #C4734F |
| Slate Roof | Dark gray | #4A4A4A |
| Copper Patina | Verdigris | #5F9EA0 |
| Wood | Natural oak | #C4A882 |

### Chinese Classical Palette (via Haishoku)
The `haishoku` library extracts palettes from Chinese painting aesthetics:
```python
from haishoku.haishoku import Haishoku
palette = Haishoku.getPalette("landscape_painting.jpg")
# Returns [(ratio, (R,G,B)), ...] sorted by dominance
```

### Modern Architectural Palette
| Style | Primary | Accent | Accent 2 |
|-------|---------|--------|----------|
| Minimalist | #F5F5F0 | #2C2C2C | #9E9E9E |
| Industrial | #8D8D8D | #D4A373 | #2B2B2B |
| Tropical | #FFFFFF | #6B8E5A | #D4A373 |
| Brutalist | #7A7A7A | #B83A3A | #3A3A3A |

## Image Aesthetic Analysis

```python
def aesthetic_score(image_path):
    """Score an image on basic aesthetic metrics."""
    img = cv2.imread(image_path)
    if img is None:
        pil_img = Image.open(image_path)
        img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    
    # Rule of thirds energy
    h, w = gray.shape
    thirds = {
        "top_left": gray[:int(h/3), :int(w/3)].mean(),
        "top_right": gray[:int(h/3), int(2*w/3):].mean(),
        "bottom_left": gray[int(2*h/3):, :int(w/3)].mean(),
        "bottom_right": gray[int(2*h/3):, int(2*w/3):].mean(),
        "center": gray[int(h/3):int(2*h/3), int(w/3):int(2*w/3)].mean(),
    }
    
    # Colorfulness
    a_channel = lab[:, :, 1].std()
    b_channel = lab[:, :, 2].std()
    colorfulness = np.sqrt(a_channel**2 + b_channel**2)
    
    # Contrast
    contrast = gray.std()
    
    # Brightness distribution
    brightness = gray.mean()
    
    return {
        "colorfulness": float(colorfulness),
        "contrast": float(contrast),
        "brightness": float(brightness),
        "rule_of_thirds": thirds
    }
```

## When to Use This Skill

- **Color matching**: "Extract the color palette from this reference rendering"
- **Harmony generation**: "Generate a complementary palette for this facade"
- **Aesthetic analysis**: "Analyze the color balance of this board"
- **CSS palette output**: "Generate CSS variables for the board template colors"
- **Temperature adjustment**: "Is this rendering too warm/cool? Adjust accordingly"
- **Style matching**: "Match the color scheme of this reference image"

## Integration with Board Workflow

After extracting a palette from a reference image:
1. Use the generated CSS variables in `architectural-board` templates
2. Apply consistent color grading to all board images via OpenCV
3. Use complementary colors for accent elements (titles, borders, annotations)
4. Adjust rendering white balance to match the palette
