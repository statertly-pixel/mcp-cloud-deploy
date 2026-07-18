---
name: photoshop-image-editing
description: "Control Adobe Photoshop via MCP for professional image editing, compositing, retouching, and post-processing — P图、合成、调色、效果图后期"
version: 1.0.0
author: Vivica
tags: [photoshop, image-editing, p图, retouching, compositing, post-processing, architectural-visualization]
category: creative
---

# Photoshop Image Editing (Photoshop P图)

Use the Photoshop MCP server (`mcp_photoshop_*` tools) to control Adobe Photoshop programmatically for image editing, compositing, retouching, and post-processing of architectural renderings and presentation materials.

## Prerequisites

- **Adobe Photoshop** installed locally (tested with CC2017–2025)
- **Photoshop MCP Server** registered in Hermes config (already done: `hermes mcp list`)
- **Photoshop must be running** before the MCP server can connect

## Quick Start

```bash
# Enable the MCP server when Photoshop is running:
hermes mcp test photoshop
hermes mcp configure photoshop
```

Then in Hermes, Photoshop tools are available as `mcp_photoshop_*` tools.

## Available Tool Categories

### Document Management
- `mcp_photoshop_create_document` — Create new PSD with dimensions, resolution, color mode
- `mcp_photoshop_open_document` — Open existing PSD/PSB files
- `mcp_photoshop_save_document` — Save the active document
- `mcp_photoshop_close_document` — Close without saving

### Layer Operations
- `mcp_photoshop_create_layer` — Create new empty layer
- `mcp_photoshop_create_text_layer` — Add text with font, size, color, alignment
- `mcp_photoshop_create_solid_color_layer` — Add solid color fill layer
- `mcp_photoshop_delete_layer` — Remove a layer
- `mcp_photoshop_duplicate_layer` — Clone a layer
- `mcp_photoshop_merge_layers` — Merge selected layers
- `mcp_photoshop_set_layer_visibility` — Show/hide layers
- `mcp_photoshop_set_layer_opacity` — Change opacity
- `mcp_photoshop_set_layer_blend_mode` — Set blending mode
- `mcp_photoshop_move_layer` — Reorder layers
- `mcp_photoshop_get_layer_info` — Get layer details

### Selection & Masking
- `mcp_photoshop_select_all` — Select entire canvas
- `mcp_photoshop_deselect` — Clear selection
- `mcp_photoshop_create_mask` — Add layer mask
- `mcp_photoshop_inverse_selection` — Invert selection

### Image Adjustments
- `mcp_photoshop_adjust_brightness_contrast` — Brightness/Contrast
- `mcp_photoshop_adjust_levels` — Levels adjustment
- `mcp_photoshop_adjust_curves` — Curves adjustment
- `mcp_photoshop_adjust_hue_saturation` — Hue/Saturation
- `mcp_photoshop_adjust_color_balance` — Color balance

### Transform
- `mcp_photoshop_transform_scale` — Scale layer
- `mcp_photoshop_transform_rotate` — Rotate layer
- `mcp_photoshop_transform_free_transform` — Free transform

### Filters & Effects
- `mcp_photoshop_apply_filter` — Apply Photoshop filters
- `mcp_photoshop_gaussian_blur` — Gaussian blur
- `mcp_photoshop_unsharp_mask` — Sharpen

### Info & Utility
- `mcp_photoshop_get_document_info` — Document properties
- `mcp_photoshop_get_layer_info` — Layer details
- `mcp_photoshop_get_photoshop_info` — PS version and state

## Common Workflows

### 1. Post-Process Architectural Renderings

```text
User: "帮我P一下这张效果图，调亮整体，增强对比度，让天空更蓝一些"
→ Open rendering in Photoshop
→ Adjust brightness/contrast
→ Adjust hue/saturation for sky
→ Apply unsharp mask
→ Save as PNG
```

### 2. Composite Render + Background

```text
User: "把这张建筑渲染图合成到夜景背景上"
→ Open rendering + background image as layers
→ Remove/add mask around building
→ Match color temperature (warm/cool)
→ Add shadow layer
→ Export composition
```

### 3. Board Image Preparation

```text
User: "批量处理展板用图：统一尺寸、调色、加标注框"
→ Batch resize all images to uniform dimensions
→ Apply consistent color grading across all
→ Add annotation borders/labels as layers
→ Save as print-ready TIFF
```

### 4. Elevation Colorization

```text
User: "给这张CAD立面图着色，墙面色、玻璃色、草地"
→ Open elevation linework
→ Create solid color layers with masks
→ Fill: walls warm white, glass light blue, ground green
→ Set blend mode to Multiply for linework overlay
→ Flatten and save
```

## Architectural Color Palettes (for post-processing)

### Exterior Rendering
- **Sky**: Deep blue → warm horizon gradient
- **Glass**: Cyan-blue (#68A8D0 → #8EC8E8)
- **Walls**: Warm beige (#F0E8D8), White (#F8F6F0)
- **Roof**: Dark charcoal (#4A4A4A)
- **Ground**: Warm gray (#D0D0C8)
- **Vegetation**: Natural greens (#6B8E5A, #8AAA7A)

### Interior Rendering
- **Warm lighting**: #FFF5E6 (incandescent warmth)
- **Cool lighting**: #E8F0FF (daylight)
- **Wood tones**: #C4A882, #8B7355
- **Accent colors**: Used sparingly for furniture

## Tips for Better Results

1. **Work non-destructively** — Use adjustment layers, not direct pixel edits
2. **Mask before filter** — Apply sharpening/blur to selections, not entire image
3. **Match white balance** — All images in a board should have consistent color temperature
4. **Save PSD for iteration** — Always keep layered PSD, export flattened for use
5. **Use Smart Objects** — For renders that may need re-export from 3D software

## Pitfalls

- **Photoshop must be running** — The MCP server connects to a running PS instance
- **PS_VERSION env** — Match your installed version (2024, 2025, etc.)
- **Chinese file paths** — Some Photoshop COM operations may struggle with non-ASCII paths; use short ASCII names for files being opened/saved
- **Layer names** — Use exact layer names for operations; the MCP server needs them to target specific layers
- **Large files** — Very large PSDs may timeout; break into manageable operations
