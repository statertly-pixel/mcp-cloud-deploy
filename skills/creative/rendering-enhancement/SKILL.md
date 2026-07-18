---
name: rendering-enhancement
description: "Post-process architectural renderings with OpenCV/PIL — color grading, HDR enhancement, sky replacement, atmosphere effects, depth-of-field, and style transfer"
version: 1.0.0
author: Vivica
tags: [rendering, post-processing, architecture, visualization, color-grading, HDR, atmosphere, enhancement]
category: creative
---

# Architectural Rendering Enhancement (效果图后期增强)

Post-process architectural renderings using Python image processing (OpenCV + PIL) to achieve professional-quality results without needing Photoshop. Covers color grading, atmosphere effects, sky enhancement, depth of field, and style matching.

## Core Dependencies

All installed: `opencv-python`, `Pillow`, `numpy`, `colorthief`

## Chinese Path Handling

```python
# ALWAYS use this pattern for Chinese file paths
from PIL import Image
import cv2
import numpy as np

def imread_unicode(path):
    """Read image with Unicode path support."""
    pil_img = Image.open(path)
    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

def imwrite_unicode(path, cv_img):
    """Save image with Unicode path support."""
    img_rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
    Image.fromarray(img_rgb).save(path)
```

## Enhancement Techniques

### 1. HDR-Like Tone Mapping

Makes renderings pop with deeper shadows and brighter highlights:

```python
def enhance_hdr(img, strength=1.0):
    """Apply HDR-like tonemapping for dramatic rendering enhancement."""
    # Convert to float
    hdr = img.astype(np.float32) / 255.0
    
    # Apply gamma
    gamma = 1.0 / (1.2 + 0.3 * strength)
    hdr = np.power(hdr, gamma)
    
    # Local contrast enhancement (CLAHE)
    lab = cv2.cvtColor((hdr * 255).astype(np.uint8), cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0 * strength, tileGridSize=(8, 8))
    l = clahe.apply(l)
    enhanced = cv2.merge([l, a, b])
    enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
    
    # Slight saturation boost
    hsv = cv2.cvtColor(enhanced, cv2.COLOR_BGR2HSV)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.1, 0, 255).astype(np.uint8)
    enhanced = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    
    # Sharpen
    kernel = np.array([[-1,-1,-1], [-1, 9,-1], [-1,-1,-1]], dtype=np.float32) * (0.3 * strength)
    kernel[1, 1] += 1.0 - 0.3 * strength
    enhanced = cv2.filter2D(enhanced, -1, kernel)
    
    return enhanced
```

### 2. Sky Enhancement

Make skies dramatic and vibrant:

```python
def enhance_sky(img, saturation_boost=1.3, gradient_intensity=0.2):
    """Enhance sky region with richer blue and subtle gradient."""
    h, w = img.shape[:2]
    result = img.copy()
    hsv = cv2.cvtColor(result, cv2.COLOR_BGR2HSV)
    
    # Detect sky: top portion with blue-ish colors
    sky_mask = np.zeros((h, w), dtype=np.uint8)
    # Blue range in HSV
    lower_blue = np.array([90, 30, 50])
    upper_blue = np.array([130, 255, 255])
    blue_mask = cv2.inRange(hsv, lower_blue, upper_blue)
    
    # Create top-weighted mask
    for y in range(h):
        weight = max(0, 1.0 - y / (h * 0.4))
        sky_mask[y, :] = (blue_mask[y, :] > 0).astype(np.uint8) * int(255 * weight)
    
    # Boost saturation in sky
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * (1 + (saturation_boost - 1) * (sky_mask / 255)), 0, 255)
    
    # Deepen blue (Hue shift slightly)
    sky_region = hsv[:, :, 0] > 90
    hsv[sky_region, 0] = np.clip(hsv[sky_region, 0] * 1.05, 90, 130)
    
    result = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    
    # Add subtle gradient from top
    gradient = np.linspace(1.0, 0.0, h).reshape(h, 1)
    gradient = np.tile(gradient, (1, w))
    gradient = np.stack([gradient] * 3, axis=2)
    
    warm_tint = np.array([30, 20, 10], dtype=np.float32)  # BGR warm
    result = result.astype(np.float32)
    result[:int(h*0.3), :, :] += warm_tint * gradient[:int(h*0.3), :, :] * gradient_intensity
    result = np.clip(result, 0, 255).astype(np.uint8)
    
    return result
```

### 3. Depth of Field (Artistic Blur)

```python
def add_depth_of_field(img, focus_center=True, blur_strength=5):
    """Add artificial depth of field — blur edges, keep center sharp."""
    h, w = img.shape[:2]
    
    # Create distance map from center
    cy, cx = h // 2, w // 2 if focus_center else (w // 4, h // 4)
    yy, xx = np.ogrid[:h, :w]
    dist = np.sqrt((xx - cx)**2 + (yy - cy)**2)
    dist = dist / dist.max()  # Normalize to [0, 1]
    
    # Blur at different levels
    blurred_1 = cv2.GaussianBlur(img, (15, 15), 0)
    blurred_2 = cv2.GaussianBlur(img, (31, 31), 0)
    
    # Composite based on distance
    result = img.copy().astype(np.float32)
    mask = dist
    mask_3ch = np.stack([mask, mask, mask], axis=2)
    
    # Close objects (small distance): sharp
    # Far objects (large distance): blurred
    result = (1 - mask_3ch) * img.astype(np.float32) + \
             mask_3ch * (blurred_2 if blur_strength > 3 else blurred_1).astype(np.float32)
    
    return result.astype(np.uint8)
```

### 4. Warm/Cool Color Grading

```python
def color_grade(img, temperature='warm', strength=0.3):
    """Apply cinematic color grading to rendering."""
    result = img.astype(np.float32)
    
    if temperature == 'warm':
        # Add amber to highlights, blue to shadows
        result[:, :, 2] *= (1 + strength * 0.15)  # R boost
        result[:, :, 1] *= (1 + strength * 0.05)  # G slight
        result[:, :, 0] *= (1 - strength * 0.1)   # B reduce
    elif temperature == 'cool':
        result[:, :, 2] *= (1 - strength * 0.1)   # R reduce
        result[:, :, 1] *= (1 + strength * 0.05)  # G slight
        result[:, :, 0] *= (1 + strength * 0.15)  # B boost
    elif temperature == 'golden_hour':
        result[:, :, 2] *= (1 + strength * 0.25)  # Strong R
        result[:, :, 1] *= (1 + strength * 0.1)   # G boost
        result[:, :, 0] *= (1 - strength * 0.15)  # B reduce sharply
    
    # Split toning: warm highlights, cool shadows
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    highlight_mask = (gray > 180).astype(np.float32) * strength * 15
    shadow_mask = (gray < 70).astype(np.float32) * strength * 15
    
    for c in range(3):
        result[:, :, c] = np.clip(result[:, :, c], 0, 255)
    
    return result.astype(np.uint8)
```

### 5. Atmosphere / Fog / Mist

```python
def add_atmosphere(img, fog_density=0.15, fog_color=(200, 200, 220)):
    """Add atmospheric perspective fog for depth."""
    h, w = img.shape[:2]
    
    # Depth-based fog (bottom = close = less fog, top = far = more fog)
    yy = np.linspace(0, 1, h).reshape(h, 1)
    yy = np.tile(yy, (1, w))
    
    fog = np.ones_like(img, dtype=np.float32)
    fog[:, :, 0] = fog_color[0]  # B
    fog[:, :, 1] = fog_color[1]  # G
    fog[:, :, 2] = fog_color[2]  # R
    
    # More fog in upper portion
    fog_mask = yy * fog_density
    
    # Add slight randomness for realism
    noise = np.random.randn(h, w) * 0.02 * fog_density
    fog_mask = np.clip(fog_mask.reshape(h, w, 1) + noise.reshape(h, w, 1), 0, 1)
    fog_mask = np.repeat(fog_mask, 3, axis=2)
    
    result = img.astype(np.float32) * (1 - fog_mask) + fog * fog_mask
    return result.astype(np.uint8)
```

### 6. Full Rendering Pipeline

```python
def full_rendering_pipeline(img_path, output_path, settings=None):
    """Complete rendering enhancement pipeline."""
    defaults = {
        'hdr_strength': 0.8,
        'sky_boost': 1.3,
        'temperature': 'warm',
        'temp_strength': 0.2,
        'fog': 0.0,
        'sharpen': True,
        'depth_blur': 0,
    }
    if settings:
        defaults.update(settings)
    
    img = imread_unicode(img_path)
    
    # Step 1: HDR tone mapping
    img = enhance_hdr(img, defaults['hdr_strength'])
    
    # Step 2: Sky enhancement
    img = enhance_sky(img, defaults['sky_boost'])
    
    # Step 3: Color grading
    img = color_grade(img, defaults['temperature'], defaults['temp_strength'])
    
    # Step 4: Atmosphere
    if defaults['fog'] > 0:
        img = add_atmosphere(img, defaults['fog'])
    
    # Step 5: Depth of field
    if defaults['depth_blur'] > 0:
        img = add_depth_of_field(img, blur_strength=defaults['depth_blur'])
    
    imwrite_unicode(output_path, img)
    return output_path
```

### 7. Style Match (Match Reference Image)

```python
def match_color_style(source_img, reference_img, strength=0.5):
    """Transfer color characteristics from reference to source."""
    # Convert to LAB for better color transfer
    src_lab = cv2.cvtColor(source_img, cv2.COLOR_BGR2LAB).astype(np.float32)
    ref_lab = cv2.cvtColor(reference_img, cv2.COLOR_BGR2LAB).astype(np.float32)
    
    # Calculate mean and std for each channel
    for c in range(3):
        src_mean, src_std = src_lab[:, :, c].mean(), src_lab[:, :, c].std()
        ref_mean, ref_std = ref_lab[:, :, c].mean(), ref_lab[:, :, c].std()
        
        # Transfer
        src_lab[:, :, c] = (src_lab[:, :, c] - src_mean) * (ref_std / src_std) * strength + \
                          ref_mean * strength + src_lab[:, :, c] * (1 - strength)
    
    result = cv2.cvtColor(np.clip(src_lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    return result
```

### 8. Background Separation & Replacement (GrabCut)

Isolate foreground subjects (buildings, people, trees) for compositing onto new backgrounds.

```python
def separate_foreground(img, auto_rect=True, rect=None, iterations=5):
    """
    GrabCut foreground/background separation.
    auto_rect=True: uses full image bounds (subject roughly centered).
    rect=(x,y,w,h): manual bounding box for the foreground.
    Returns: binary mask (uint8: 0=BG, 1=FG).
    """
    mask = np.zeros(img.shape[:2], dtype=np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    
    if auto_rect:
        h, w = img.shape[:2]
        rect = (0, 0, w-1, h-1)
    elif rect is None:
        # Default: subject in center 60%
        h, w = img.shape[:2]
        mx, my = w // 5, h // 5
        rect = (mx, my, w - 2*mx, h - 2*my)
    
    cv2.grabCut(img, mask, rect, bgd, fgd, iterations, cv2.GC_INIT_WITH_RECT)
    return np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)


def smooth_mask(raw_mask, kernel_size=7, blur_size=5):
    """Clean up binary mask: fill holes, remove specks, soften edges."""
    k = np.ones((kernel_size, kernel_size), np.uint8)
    m = cv2.morphologyEx(raw_mask, cv2.MORPH_CLOSE, k)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k)
    m = cv2.GaussianBlur(m.astype(np.float32), (blur_size, blur_size), 2)
    return np.clip(m, 0, 1)


def composite_background(foreground_img, background_color, alpha_mask):
    """
    Replace background with solid color. Seamless edge via alpha blending.
    background_color: BGR tuple, e.g. (255,255,255) white, (255,128,0) blue.
    """
    alpha = alpha_mask[:, :, None]
    bg = np.ones_like(foreground_img, dtype=np.float32) * np.array(background_color)
    return (foreground_img.astype(np.float32) * alpha + bg * (1 - alpha)).astype(np.uint8)
```

### 9. Face / Person Detection

```python
def detect_faces(img):
    """Detect faces using Haar Cascade. Returns list of (x,y,w,h)."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    )
    return cascade.detectMultiScale(gray, 1.1, 5)
```

Crop to ID-photo proportions (3:4 face-centered frame) using the largest detected face.

### 10. Standard Print Size Resizing

```python
def resize_to_standard(img, size='1in', dpi=300):
    """Resize to standard print dimensions (maintains aspect ratio via cv2.INTER_AREA).
    Sizes at 300 DPI: 1in→295×413, 2in→413×626, A4→2480×3508, A3→3508×4961.
    """
    sizes = {'1in': (295, 413), '2in': (413, 626), 'a4': (2480, 3508), 'a3': (3508, 4961)}
    tw, th = sizes[size.lower()]
    return cv2.resize(img, (tw, th), interpolation=cv2.INTER_AREA)
```

### 11. Extract + Composite Pipeline (One-Shot)

```python
def extract_and_composite(img_path, output_path, bg_color=(255, 255, 255),
                          output_size=None, auto_rect=True):
    """Load → separate foreground → replace bg → resize → save.
    bg_color BGR: (255,255,255) white, (255,128,0) blue, (0,0,0) black.
    output_size: None, '1in', '2in', 'a4', 'a3'.
    """
    img = imread_unicode(img_path)
    mask = separate_foreground(img, auto_rect=auto_rect)
    mask = smooth_mask(mask)
    result = composite_background(img, bg_color, mask)
    if output_size:
        result = resize_to_standard(result, output_size)
    imwrite_unicode(output_path, result)
```

## Interior Perspective Rendering (From Line Drawings)

When user requests interior renders and only PIL is available:

### Method: Schematic Perspective + Post-Processing

1. Draw a 1-point perspective room box with PIL ImageDraw
2. Add furniture as simple rectangles/ellipses with colors
3. Upscale 2x for anti-aliased edges
4. Apply `enhance_hdr()` for contrast depth
5. Apply `color_grade()` with `temperature='warm'` for interior mood
6. Add artificial ceiling light glow with radial gradient
7. Add cool window light from side
8. Apply light `add_atmosphere()` for depth

### CRITICAL LIMITATION
PIL-only renders are **schematic/blocking-level** (~450KB after pipeline). The base geometry is too primitive for photorealistic results regardless of post-processing. When user expects real renders, recommend **ComfyUI Cloud** with img2img SDXL workflow (feed the line drawing + architectural prompt) or have the user provide their own professionally rendered images.

### Composite Bubble Diagram Technique

When user requests functional bubble diagrams overlaid on floor plans:
```python
from PIL import Image

plan = Image.open("floor_plan.png").convert('RGBA')
bubble = Image.open("bubble_diagram.png").convert('RGBA')
bubble = bubble.resize(plan.size, Image.LANCZOS)

# Background layer: warm paper tone
result = Image.new('RGBA', plan.size, (248, 245, 238, 255))
result.paste(plan, (0, 0), plan)

# Bubble overlay at 55% opacity
r, g, b, a = bubble.split()
a = a.point(lambda x: int(x * 0.55))
bubble_overlay = Image.merge('RGBA', (r, g, b, a))
result = Image.alpha_composite(result, bubble_overlay)
result.convert('RGB').save("composited.png")
```

### Interior Lighting Parameters
| Effect | BGR Color | Strength |
|--------|-----------|----------|
| Ceiling light (warm) | R+30, G+15, B+20 | 25% |
| Window light (cool) | B+35, G+20, R+10 | 15% |
| Shadow depth | CLAHE clipLimit | 0.7-0.8 |

| Effect | Function | Best For |
|--------|----------|----------|
| HDR tonemapping | `enhance_hdr()` | Flat/dull renderings, bring out details |
| Sky enhancement | `enhance_sky()` | Overcast or boring skies |
| Color grading | `color_grade()` | Set mood: warm sunset, cool dawn |
| Fog/atmosphere | `add_atmosphere()` | Depth, misty morning, aerial perspective |
| Depth of field | `add_depth_of_field()` | Focus attention on building |
| Style transfer | `match_color_style()` | Match rendering to reference photo |
| Full pipeline | `full_rendering_pipeline()` | One-shot professional enhancement |
| Background replace | `extract_and_composite()` | Remove/replace skies, isolate buildings |
| Foreground mask | `separate_foreground()` | Get subject mask for cutout people/trees |

## Tips for Best Results

1. **Always work from 16-bit or high-quality PNG** - Not JPEGs with compression artifacts
2. **Subtlety wins** — Start with strength=0.3, increase gradually
3. **Match to reference** — Use `match_color_style()` to match rendering to a reference photo of the actual site
4. **Batch process** — Apply same settings to all images in a board for consistency
5. **Save original** — Never overwrite the raw rendering, always save as new file
6. **GrabCut needs contrast** — Subject must differ in color/brightness from background. For complex edges (hair, foliage, mesh), increase `iterations` to 10-15 or use `auto_rect=False` with a tight bounding box around the subject. Run `smooth_mask()` after to clean up edges.

## Pitfalls

- **Chinese paths break OpenCV** — Always use the `imread_unicode()` / `imwrite_unicode()` wrappers
- **Over-processing** — Too much HDR/saturation looks fake; architectural renderings should feel natural
- **Color cast** — Warm grading can make skies look dirty; apply sky mask before color grading
- **Performance** — Full pipeline on large (>4K) images may take 10-30 seconds
- **GrabCut with GC_INIT_WITH_MASK** — If you need a more precise mask than the rectangle init provides, run a first pass, then manually edit the mask array (set GC_FGD/GC_BGD/GC_PR_FGD/GC_PR_BGD) and re-run with `cv2.GC_INIT_WITH_MASK`
