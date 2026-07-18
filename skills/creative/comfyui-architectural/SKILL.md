---
name: comfyui-architectural
description: "ComfyUI workflows for architectural visualization — AI rendering enhancement, style transfer for elevations, facade materialization, and conceptual massing visualization"
version: 1.0.0
author: Vivica
tags: [comfyui, architecture, stable-diffusion, rendering, AI-enhanced, style-transfer, elevation-colorization]
category: creative
---

# ComfyUI for Architectural Visualization

Use ComfyUI with Stable Diffusion / Flux to enhance architectural renderings, colorize CAD elevations, generate conceptual visuals, and apply architectural styles. Built on top of the `comfyui` skill.

## Prerequisites

- ComfyUI installed and running (see `comfyui` skill)
- Compatible model: SDXL, Flux Dev, or SD 1.5
- **ControlNet** extensions for controlled generation
- Required nodes: `ComfyUI-Impact-Pack`, `ComfyUI-ControlNet-Aux`

## Core Workflows

### 1. Colorize CAD Elevations (Line Art → Color)

Convert black-and-white CAD elevation drawings to colored architectural illustrations while preserving original linework:

```
[Load Image] → [Canny Edge ControlNet] → [Prompt: "architectural elevation, warm beige walls, blue glass windows, stone base, green landscape"]
                                                  ↓
                                        [SDXL Checkpoint] → [VAE Decode] → [Save Image]
```

**Key parameters:**
- ControlNet: Canny (low threshold 100, high threshold 200)
- Denoise: 0.75-0.85 (balance between color and line preservation)
- Prompt: "architectural facade elevation, {material} walls, {glass} windows, professional architectural illustration, flat elevation view"
- Negative: "abstract, 3D perspective, cartoon, sketchy lines"

### 2. Material Style Transfer

Replace or enhance materials on rendered facades:

```python
# Prompt template for different architectural styles:
styles = {
    "brutalist": "raw concrete texture, brutalist architecture, sharp geometric forms, monochrome",
    "parametric": "parametric architecture, Zaha Hadid style, organic flowing forms, white panels",
    "green_wall": "vertical garden facade, green wall, plants on building, sustainable architecture",
    "glass_curtain": "curtain wall facade, reflective blue glass, modern skyscraper, sleek",
    "brick_classic": "red brick facade, classical proportions, arched windows, traditional",
    "wood_clad": "wooden slat cladding, warm timber facade, modern natural architecture",
    "white_modern": "white minimalist facade, clean lines, modern architecture, large windows",
}
```

### 3. Rendering Style Transfer (SketchUp → Photorealistic)

Take a basic SketchUp export and add photorealism:

```
[Load SketchUp Image] → [IPAdapter + CLIP Vision] → [ControlNet Lineart] → [Refiner]
                                                         ↓
                                               [Prompt: "photorealistic architectural rendering, highly detailed, natural lighting, high quality, 8K"]
```

**Nodes needed:**
- IPAdapter: preserve composition from SketchUp export
- Lineart ControlNet: preserve edge geometry
- Refiner: enhance texture detail

### 4. Sky/Background Replacement

Replace plain or overexposed skies in renderings:

```
[Load Rendering] → [Inpaint (sky region)] → [ControlNet (depth)] → [Generate: "dramatic sunset sky with clouds"]
```

Or use image-to-image with a mask for the sky area.

### 5. Conceptual Massing Visualization

Quick generation of conceptual design options from massing models:

```python
# Variation prompts for conceptual design
massing_prompts = {
    "contemporary": "contemporary architecture, clean white volumes, glass curtain wall, minimalist",
    "traditional": "traditional pitched roof architecture, brick and stone facade, symmetrical",
    "tropical_modern": "tropical modern architecture, shaded terraces, indoor-outdoor flow, natural materials",
    "industrial_loft": "industrial architecture, exposed steel and glass, factory aesthetic",
}
```

## Recommended Architectural Models

| Model | Best For | Size |
|-------|----------|------|
| SDXL (base) | General architectural visualization | ~6.5 GB |
| Flux Dev | Highest quality renders | ~12 GB |
| Realistic Vision | Photorealistic renderings | ~4 GB (SD 1.5) |
| DreamShaper | Artistic architectural concepts | ~4 GB (SD 1.5) |

### Architectural LoRAs

Install via ComfyUI:

```bash
# CivitAI architectural LoRAs (example IDs)
comfy model download --url "https://civitai.com/api/download/models/{ID}" --relative-path models/loras
```

Search keywords for best results:
- "architectural visualization"
- "archviz"
- "architectural rendering style"
- "facade texture"
- "building elevation"
- "interior design"

## Quick Start

```bash
# 1. Start ComfyUI
comfy launch --background

# 2. Check health
python3 scripts/health_check.py

# 3. Run elevation colorization
python3 scripts/run_workflow.py \
  --workflow workflows/elevation_colorize.json \
  --input-image image=./elevation_1f.png \
  --args '{"prompt": "architectural elevation, warm beige tones, blue glass, professional rendering", "denoise": 0.8}'
  --output-dir ./outputs
```

## Fallback: No ComfyUI

If ComfyUI is not available, use `rendering-enhancement` skill with OpenCV/PIL for basic post-processing, or use `photoshop-image-editing` for manual control.

## Pitfalls

- **Requires GPU** — ComfyUI generation needs a capable GPU. Use Comfy Cloud (see `comfyui` skill) if local hardware is insufficient
- **ControlNet matters** — Without proper ControlNet, AI will "hallucinate" geometry and lose the original design intent
- **Over-processing** — AI enhancement can make renderings look "plastic"; keep denoise below 0.85 for architectural work
- **Consistency** — Same seed + same prompt across a series of elevation views produces matching styles
- **Linework preservation** — For CAD elevation colorization, use Canny ControlNet with denoise ≤ 0.8 to keep original lines visible
