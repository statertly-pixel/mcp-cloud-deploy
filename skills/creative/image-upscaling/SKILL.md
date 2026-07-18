---
name: image-upscaling
description: "Upscale and enhance rendering images using Real-ESRGAN, OpenCV super-resolution, and traditional upscaling — 图像超分辨率放大, 效果图高清化"
version: 1.0.0
author: Vivica
tags: [upscale, super-resolution, real-esrgan, image-enhancement, rendering, 4K]
category: creative
---

# Image Upscaling (图像超分辨率放大)

Upscale architectural renderings, elevation drawings, and board images using AI-powered super-resolution and traditional techniques. Essential for preparing print-ready (300 DPI) images from low-resolution sources.

## Dependencies

```bash
pip install realesrgan opencv-python Pillow numpy
```

All installed and ready.

## Methods

### 1. Real-ESRGAN (Best Quality)

```python
from basicsr.archs.rrdbnet_arch import RRDBNet
from realesrgan import RealESRGANer
import cv2
from PIL import Image
import numpy as np

def upscale_realesrgan(img_path, output_path, scale=4):
    """Upscale using Real-ESRGAN for best quality."""
    # Read image
    pil_img = Image.open(img_path)
    img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    
    # Initialize model
    model = RealESRGANer(
        scale=scale,
        model_path=None,  # auto-downloads
        tile=0,           # 0 = no tiling, set >0 for large images
        tile_pad=10,
        pre_pad=0,
    )
    
    output, _ = model.enhance(img, outscale=scale)
    
    # Save
    output_rgb = cv2.cvtColor(output, cv2.COLOR_BGR2RGB)
    Image.fromarray(output_rgb).save(output_path)
    return output_path
```

### 2. OpenCV Traditional Upscaling (Fast)

```python
def upscale_opencv(img_path, output_path, scale=2, method='lanczos'):
    """Upscale using OpenCV interpolation methods."""
    pil_img = Image.open(img_path)
    img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    
    methods = {
        'nearest': cv2.INTER_NEAREST,
        'linear': cv2.INTER_LINEAR,
        'cubic': cv2.INTER_CUBIC,
        'lanczos': cv2.INTER_LANCZOS4,
    }
    
    h, w = img.shape[:2]
    new_size = (w * scale, h * scale)
    upscaled = cv2.resize(img, new_size, interpolation=methods.get(method, cv2.INTER_LANCZOS4))
    
    # Apply sharpening after upscale
    kernel = np.array([[-0.5, -0.5, -0.5],
                       [-0.5,  5.0, -0.5],
                       [-0.5, -0.5, -0.5]])
    upscaled = cv2.filter2D(upscaled, -1, kernel)
    
    out_rgb = cv2.cvtColor(upscaled, cv2.COLOR_BGR2RGB)
    Image.fromarray(out_rgb).save(output_path)
    return output_path
```

### 3. Smart Upscaling (AI + Sharpening)

```python
def smart_upscale(img_path, output_path, scale=2, target_dpi=300):
    """AI upsample with target DPI calculation for print."""
    img = Image.open(img_path)
    w, h = img.size
    
    # Calculate required size for target DPI at print dimensions
    # If we want to print at A4 (210×297mm) at 300 DPI
    target_width_inches = 8.27  # A4 width in inches
    target_height_inches = 11.69
    
    required_w = int(target_width_inches * target_dpi)
    required_h = int(target_height_inches * target_dpi)
    
    # Scale to meet or exceed required resolution
    scale_x = required_w / w
    scale_y = required_h / h
    effective_scale = max(scale_x, scale_y, scale)
    
    # Use AI upscaling if needed
    if effective_scale > 1.5:
        return upscale_realesrgan(img_path, output_path, scale=int(np.ceil(effective_scale)))
    else:
        return upscale_opencv(img_path, output_path, scale=max(1, int(effective_scale)))
```

### 4. Batch Upscale for Board Images

```python
import os
from pathlib import Path

def batch_upscale(input_dir, output_dir, scale=2):
    """Batch upscale all images in a directory."""
    os.makedirs(output_dir, exist_ok=True)
    results = []
    
    for ext in ['*.png', '*.jpg', '*.jpeg', '*.tif', '*.bmp']:
        for f in Path(input_dir).glob(ext):
            out_path = os.path.join(output_dir, f"{f.stem}_x{scale}.png")
            smart_upscale(str(f), out_path, scale=scale)
            results.append(out_path)
    
    return results
```

## Resolution Reference for Printing

| Paper Size | Dimensions (mm) | 150 DPI (px) | 300 DPI (px) | 600 DPI (px) |
|------------|----------------|-------------|-------------|-------------|
| A4 | 210×297 | 1240×1754 | 2480×3508 | 4960×7016 |
| A3 | 297×420 | 1754×2480 | 3508×4960 | 7016×9921 |
| A2 | 420×594 | 2480×3508 | 4960×7016 | 9921×14032 |
| A1 | 594×841 | 3508×4960 | 7016×9921 | 14032×19843 |

## When to Use

- **Low-res render output** → Real-ESRGAN 4x upscale
- **PDF-extracted elevation** → OpenCV Lanczos 2x + sharpen
- **Thumbnail for board** → Smart upscale to 300 DPI target
- **Batch board images** → Batch upscale for consistent resolution
