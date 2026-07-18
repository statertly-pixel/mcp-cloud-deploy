# python-docx Image Detection & Placement

Detecting inline images in python-docx is the most common pitfall when reformatting documents that contain pictures.

## How Images Are Stored in .docx

Images embedded in the text flow are stored as `<w:drawing>` elements inside `<w:r>` (run) elements:

```xml
<w:r>
  <w:drawing>
    <wp:inline ...>
      <a:graphic ...>
        <a:graphicData uri="...">
          <pic:pic ...>
            <pic:blipFill>
              <a:blip r:embed="rIdN" />
            </pic:blipFill>
          </pic:pic>
        </a:graphicData>
      </a:graphic>
    </wp:inline>
  </w:drawing>
</w:r>
```

## Critical: Check Drawings Before Skipping Blanks

Image-only paragraphs have **no runs** and **no text** — they are entirely `<w:drawing>` elements. This means:

```python
# WRONG — skips all images!
for para in doc.paragraphs:
    if not para.text.strip():
        continue           # ← image paragraphs are empty text!
    if check_drawing(para): # ← never reached
        ...
```

```python
# RIGHT — check drawings first
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

def paragraph_has_drawing(para):
    """Check if a paragraph contains an inline drawing (image)."""
    body = para._element
    for el in body.iter(f'{{{W_NS}}}drawing'):
        return True
    # Also check mc:AlternateContent fallback
    for alt in body.iter(f'{{http://schemas.openxmlformats.org/markup-compatibility/2006}}AlternateContent'):
        for fallback in alt.iter(f'{{http://schemas.openxmlformats.org/markup-compatibility/2006}}Fallback'):
            for drawing in fallback.iter(f'{{{W_NS}}}drawing'):
                return True
    return False

for para in doc.paragraphs:
    # 1. Check image FIRST
    if paragraph_has_drawing(para):
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        continue
    
    # 2. Then skip blanks
    if not para.text.strip():
        continue
    
    # 3. Now format text content
    ...
```

## Mixed Text + Image Paragraphs

Some documents embed both text (like "七教 图1") AND the image drawing in the same paragraph. In that case:
- `paragraph_has_drawing()` returns True
- `para.text` is NOT empty (contains the caption text)
- Handle by centering the whole paragraph (both text and image)

## Extracting Images from .docx

```python
import zipfile, os

def extract_images(docx_path, output_dir):
    """Extract all images from a docx file to a directory."""
    os.makedirs(output_dir, exist_ok=True)
    images = {}
    with zipfile.ZipFile(docx_path, 'r') as z:
        for name in z.namelist():
            if name.startswith('word/media/'):
                basename = os.path.basename(name)
                out_path = os.path.join(output_dir, basename)
                with z.open(name) as src, open(out_path, 'wb') as dst:
                    dst.write(src.read())
                images[basename] = out_path
    return images
```

## Checking Image Count

```python
# Method 1: Inline shapes
count = len(doc.inline_shapes)

# Method 2: Image relationships
count = sum(1 for r in doc.part.rels.values() if 'image' in r.reltype)

# Method 3: XML zip inspection
import zipfile
with zipfile.ZipFile(path) as z:
    media = [n for n in z.namelist() if n.startswith('word/media/')]
    count = len(media)
```

## XML Namespace Constants

| Prefix | Namespace URI | Use |
|--------|---------------|-----|
| w | `http://schemas.openxmlformats.org/wordprocessingml/2006/main` | Body, paragraphs, runs |
| wp | `http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing` | Inline image layout |
| a | `http://schemas.openxmlformats.org/drawingml/2006/main` | DrawingML shapes |
| r | `http://schemas.openxmlformats.org/officeDocument/2006/relationships` | Relationship IDs |
| pic | `http://schemas.openxmlformats.org/drawingml/2006/picture` | Picture containers |
| mc | `http://schemas.openxmlformats.org/markup-compatibility/2006` | Alternate Content wrappers |
