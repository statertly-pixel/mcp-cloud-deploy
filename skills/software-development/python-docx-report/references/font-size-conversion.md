# Chinese Font Size Conversion Table

For use with python-docx (`from docx.shared import Pt`).

## Common Chinese Font Sizes

| Chinese name | English name | Points (pt) | EMU | First-line indent (2 chars) |
|-------------|-------------|:-----------:|:---:|:---------------------------:|
| 初号 | 0 | 42pt | 533400 | — |
| 小初号 | Small 0 | 36pt | 457200 | — |
| 一号 | 1 | 26pt | 330200 | — |
| 小一号 | Small 1 | 24pt | 304800 | — |
| **二号** | **2** | **22pt** | 279400 | — |
| **小二号** | **Small 2** | **18pt** | 228600 | — |
| **三号** | **3** | **16pt** | 203200 | — |
| **小三号** | **Small 3** | **15pt** | 190500 | 30pt |
| **四号** | **4** | **14pt** | 177800 | **28pt** |
| **小四号** | **Small 4** | **12pt** | 152400 | 24pt |
| 五号 | 5 | 10.5pt | 133350 | — |
| 小五号 | Small 5 | 9pt | 114300 | — |
| 六号 | 6 | 7.5pt | 95250 | — |

## Common Formatting Rules

| Element | Font | Size | Bold? | Alignment | Line spacing |
|---------|------|:----:|:-----:|:---------:|:------------:|
| 文章题目 (Title) | 宋体 | 小二号(18pt) | ✅ | Center | — |
| 作者信息 (Author) | 楷体 | 三号(16pt) | ❌ | Center | — |
| 一级标题 (L1) | 宋体 | 四号(14pt) | ✅ | Left | 1.5 |
| 二级标题 (L2) | 宋体 | 四号(14pt) | ✅ | Left | 1.5 |
| 三级标题 (L3) | 宋体 | 四号(14pt) | ✅ | Left | 1.5 |
| 四级标题 (L4) | 宋体 | 四号(14pt) | ❌ | Left | 1.5 |
| 正文 (Body) | 宋体 | 四号(14pt) | ❌ | Left | 1.5 |
| 图注 (Caption) | 宋体 | 小四号(12pt) | ❌ | Center | 1.5 |
| 目录 (TOC) | 宋体 | 小四号(12pt) | ❌ | Left | 1.0 |

## python-docx Code Patterns

```python
# Constants
from docx.shared import Pt

FONT_SONGTI = '宋体'        # SimSun
FONT_KAITI = '楷体'         # KaiTi
FONT_HEITI = '黑体'         # SimHei

SIZE_XIAO_ER = Pt(18)      # 小二号
SIZE_SAN_HAO = Pt(16)      # 三号
S_SAN_HAO    = Pt(15)      # 小三号
SIZE_SI_HAO  = Pt(14)      # 四号
SIZE_XIAO_SI = Pt(12)      # 小四号
SIZE_WU_HAO  = Pt(10.5)    # 五号

LINE_SPACING_15 = 1.5
INDENT_2CHAR = Pt(28)      # 首行缩进 for 四号 body
```

## Quick Conversions

- **Pt to EMU**: `pt × 12700 = EMU` (e.g. 14pt × 12700 = 177800 EMU)
- **Cm to Pt**: `cm × 28.35 = pt` (e.g. 0.74cm × 28.35 ≈ 21pt)
- **Inches to Pt**: `in × 72 = pt`
