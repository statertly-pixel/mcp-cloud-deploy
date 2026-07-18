# Scanned Chinese PDF OCR with vision_analyze

When a Chinese reference PDF is image-based (scanned, no selectable text), Tesseract may fail if Chinese language data is missing. Use vision_analyze as a reliable fallback.

## Workflow

### Step 1: Render PDF pages to images

Use PyMuPDF (fitz) to render each page at sufficient resolution:

```bash
python3 -c "
import fitz
doc = fitz.open('input.pdf')
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=200)  # 200 DPI is enough for OCR
    pix.save(f'page_{i+1}.png')
    print(f'Saved page {i+1} ({pix.width}x{pix.height})')
"
```

### Step 2: OCR via vision_analyze

Call vision_analyze on each rendered page with a Chinese-specific prompt:

```
vision_analyze(
    image_url="C:\\path\\to\\page_1.png",
    question="Read and transcribe ALL Chinese text from this page. Extract every Chinese character you can see."
)
```

The current vision-capable model will read and return the Chinese text. The result includes both the AI's interpretation AND a structured transcription.

### Step 3: Handle multi-page documents

Call vision_analyze per page. For a 6-page report, 6 calls sequentially is acceptable (pages are independent).

### When to use this vs Tesseract

| Approach | Best for | Requirements |
|----------|----------|-------------|
| Tesseract CLI | Fast, bulk OCR | Tesseract + chi_sim language data installed |
| vision_analyze | No setup needed, works with any image-based PDF | Active vision-capable model |

### Pitfalls

1. **Chinese filename handling**: Windows paths with Chinese characters may cause issues in bash/python. Copy files to a temp directory with ASCII names first:
   ```python
   import shutil, os
   src = r"C:\Users\user\Desktop\中文文件.pdf"
   dst = r"C:\Users\user\AppData\Local\Temp\input.pdf"
   shutil.copy2(src, dst)
   ```

2. **Model context limits**: vision_analyze sends the image to the model. For very dense pages of small text, the model may miss some characters. Use 200 DPI minimum and prompt explicitly to extract "every Chinese character."

3. **No image persistence**: vision_analyze does NOT store the OCR'd text — you must capture it from the response and save it (e.g., to a .txt file or directly incorporate into your document generation script).
