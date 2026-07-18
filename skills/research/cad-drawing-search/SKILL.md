---
title: CAD Drawing Search
name: cad-drawing-search
description: Search, identify, and match architectural CAD floor plans against reference images. Techniques for scanning large DWG/PDF repositories, extracting layout info, and finding matching buildings.
trigger: user asks to find a CAD file matching reference images, plans, or layout description
---

# CAD Drawing Search

适用于从大量CAD图纸中找出与参考图匹配的建筑平面图。

## 前置检查

- 确认参考图是一层还是二层（或两者都有）
- 确认参考图中的关键房间名称列表
- 确认目录结构（"两层"=含1F+2F，"二层"=仅2F）

## 工作流

### 1. 目录初筛

```
# 查看顶层目录结构
ls -la /d/目标目录/
# 查找所有DWG文件
find /d/目标目录/ -name "*.dwg" | head -200
```

**目录命名惯例：**
- `两层(X×Y米)` — 含一层+二层图纸（优先检查）
- `二层(X×Y米)` — 可能仅含二层平面图
- `带车库`/`带院子` — 附加特征
- `双拼` — 联排/双拼户型（一般不匹配独立住宅）
- `联排` — 联排别墅

### 2. 从DWG提取房间名称（GBK字节码搜索）

DWG中的中文文本以GBK编码存储，可用二进制模式匹配：

```python
# 常用房间名称的GBK字节模式
patterns = {
    '客厅': b'\\xbf\\xcd\\xcc\\xfc',
    '餐厅': b'\\xb2\\xcd\\xcc\\xfc',
    '主卧': b'\\xd6\\xf7\\xce\\xd4',
    '厨房': b'\\xb3\\xfe\\xb7\\xbf',
    '卫生间': b'\\xce\\xc0\\xc9\\xfa\\xbc\\xe4',
    '杂物': b'\\xd4\\xd3\\xce\\xef',
    '书房': b'\\xca\\xe9\\xb7\\xbf',
    '卧室': b'\\xce\\xd4\\xca\\xd2',
    '车位': b'\\xb3\\xb5\\xce\\xbb',
    '停车': b'\\xcd\\xa3\\xb3\\xb5',
    '楼梯': b'\\xc2\\xa5\\xcc\\xdd',
    '入户': b'\\xc8\\xeb\\xbb\\xa7',
    '走廊': b'\\xd7\\xdf\\xbf\\xad',
    '一层': b'\\xd2\\xbb\\xb2\\xe3',
    '二层': b'\\xb6\\xfe\\xb2\\xe3',
}
```

对每个DWG读取前2MB内容，统计匹配各模式的次数，按目标房间组合评分排序。

### 3. PDF施工图 → 图像渲染

用PyMuPDF将PDF中的平面图页面渲染为PNG进行视觉比对：

```python
import fitz
doc = fitz.open(pdf_path)
page = doc[page_index]  # 0-indexed
mat = fitz.Matrix(1.5, 1.5)  # 缩放
pix = page.get_pixmap(matrix=mat)
pix.save("output.png")
```

**PDF中的页面定位：** 用 `page.get_text()` 提取页面标签，查找"一层平面图"/"二层平面图"字符串。

### 4. 视觉比对要点

用 `vision_analyze` 检查渲染出的图像，重点核对：
- **楼梯位置**（一层VS二层是否一致）
- **停车位**（数量、位置——东侧/南侧/室内/露天）
- **房间轴网**（房间之间的相对拓扑关系）
- **建筑轮廓**（矩形/凹凸、是否有阳台突出）

### 5. 评分策略

按目标建筑的一层+二层房间交集评分：

```python
score = (1F匹配房间数 + 2F匹配房间数) * 2 + bonus
# bonus: 书房+2, 杂物间+1, 车位+1
```

## 注意事项

- "客卧"（guest bedroom）在CAD施工图中几乎不用，应改为搜索"卧室"
- "停车位"在DWG中通常写为"车位"
- "杂物间"可能简写为"杂物"
- 同一个建筑可能在多个目录中有副本（如 `01-新更新-二层-27套` 与根目录内容重复）
- PDF中的房间标签通常以矢量图形嵌入，pdfminer可能无法提取为纯文本，必须用PyMuPDF渲染为图像
- 结构/水施/电施图纸不含房间布局信息，应跳过

## 依赖安装

```bash
pip install pymupdf pdfminer.six
```
