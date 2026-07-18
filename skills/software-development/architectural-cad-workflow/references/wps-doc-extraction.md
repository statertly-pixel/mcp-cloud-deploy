# WPS .doc Text Extraction

Chinese architecture students frequently receive task briefs (任务书) as old-format .doc files created by WPS Office (Kingsoft WPS). Antiword and catdoc often fail on these because they use a non-standard OLE2 structure.

## Detection

Check the file type first:

```bash
file assignment.doc
# → "Composite Document File V2 Document, ... Name of Creating Application: WPS Office_..."
```

If the `file` command reports "WPS Office", the standard antiword/catdoc tools likely won't work.

## Method: OLE + UTF-16LE Stream Read

These files store text in the `WordDocument` stream as UTF-16LE encoded text interleaved with binary formatting data. The text is readable by treating the whole stream as UTF-16LE and discarding non-printable characters.

### Step-by-step

```python
import olefile
import re

def extract_wps_doc_text(doc_path):
    """Extract Chinese text from a WPS .doc file.

    Works on old-style OLE2 .doc files created by WPS Office
    where antiword/catdoc fail.
    """
    ole = olefile.OleFileIO(doc_path)
    wd = ole.openstream('WordDocument').read()
    ole.close()

    # Decode as UTF-16LE, ignoring binary garbage
    text = wd.decode('utf-16le', errors='ignore')

    # Strip non-printable characters (keep tabs, newlines, printable CJK + ASCII)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)

    # Remove empty/whitespace-only lines
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    return '\n'.join(lines)
```

### Install olefile

```bash
pip install olefile
```

### Example extraction

```python
text = extract_wps_doc_text('风景园林建筑设计实训任务书.doc')
# Returns: clean Chinese text with section headers, room names, etc.
```

## Limitations

- **Binary formatting is lost**: Font, size, bold/italic, tables, and images are stripped.
- **Not reversible**: Cannot reconstruct the original .doc from extracted text.
- **Does NOT work on .docx**: Modern .docx files use ZIP-based XML — use `python-docx` instead.
- **Some WPS files store text in `WpsCustomData`**: If the `WordDocument` stream yields mostly garbage, try the `WpsCustomData` stream (uncommon).

## Distinguishing .doc formats

| Format | Starts with | Best tool |
|--------|-----------|-----------|
| Old .doc (Word 97-2003) | OLE2 `\xD0\xCF\x11\xE0` | antiword / catdoc |
| Old .doc (WPS Office) | OLE2, but antiword fails | olefile + UTF-16LE (this method) |
| .docx (modern) | ZIP `PK\x03\x04` | python-docx |
