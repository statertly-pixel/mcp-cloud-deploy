---
name: powerpoint-editor
description: "PowerPoint editor - create/check/edit/replace PPTX files via pptxgenjs + adm-zip"
version: 1.0.0
author: Reasonix Migrated
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [powerpoint, presentation, office, editing]
category: productivity
    source: reasonix-migration
---
# Skill: powerpoint-editor — PowerPoint 演示文稿编辑器

创建、检查、编辑和修改 Microsoft PowerPoint `.pptx` 文件。使用 Node.js `pptxgenjs`（创建）和 `adm-zip`（读取/编辑 ZIP 结构）实现。

## 依赖

- `pptxgenjs` — 创建新演示文稿
- `adm-zip` — 读取和编辑现有 PPTX（PPTX 本质是 ZIP 包）

> 已在 workspace 中安装：`node_modules/pptxgenjs`、`node_modules/adm-zip`

## 触发条件

- 用户说「帮我做个PPT」「创建演示文稿」「生成一个PPT」
- 用户说「修改这个PPTX」「编辑这个幻灯片」
- 用户说「检查一下这个PPT」「帮我看下演示文稿结构」
- 用户说「替换PPT里的XXX为YYY」

## 用法

```
/powerpoint-editor <action> [参数...]
```

**action**：`create` | `check` | `edit` | `replace`

示例：
```
/powerpoint-editor create --title "项目汇报" --slides 5 --output presentation.pptx
/powerpoint-editor check presentation.pptx
/powerpoint-editor replace presentation.pptx "旧文本" "新文本"
```

## 行为步骤

### 1. 创建演示文稿 (create)

使用 `pptxgenjs` 生成新 PPTX。

**Node.js 脚本**（保存为临时 `.js` 文件执行）：

```javascript
const pptxgen = require('pptxgenjs');
const pptx = new pptxgen();

// 16:9 比例
pptx.defineLayout({ name:'WIDE', width:'13.333', height:'7.5' });
pptx.layout = 'WIDE';

// --- 封面 ---
const slide1 = pptx.addSlide();
slide1.addText('演示文稿标题', { x:1, y:2, w:11, h:1.5, fontSize:40, bold:true, color:'1F3864', align:'center' });
slide1.addText('副标题 / 日期', { x:1, y:3.8, w:11, h:0.8, fontSize:18, color:'666666', align:'center' });

// --- 内容页 ---
const slide2 = pptx.addSlide();
slide2.addText('章节标题', { x:0.8, y:0.4, w:11.7, h:1, fontSize:28, bold:true, color:'1F3864' });
slide2.addText([
  { text:'要点一：...\n', options:{ fontSize:18, bullet:true } },
  { text:'要点二：...\n', options:{ fontSize:18, bullet:true } },
  { text:'要点三：...', options:{ fontSize:18, bullet:true } }
], { x:1, y:1.8, w:11, h:4.5 });

// 保存
pptx.writeFile({ fileName:'output.pptx' }).then(() => console.log('PPTX 创建成功'));
```

**参数说明**：

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--title` | 演示文稿标题 | "演示文稿" |
| `--subtitle` | 副标题 | 当前日期 |
| `--slides` | 幻灯片页数（含封面） | 5 |
| `--theme` | 配色主题 | 蓝色专业风 |
| `--output` | 输出路径 | `./output.pptx` |

**常用幻灯片版式**：

| 版式 | 用途 |
|------|------|
| 封面页 | 标题 + 副标题，居中 |
| 内容页 | 标题 + 项目符号列表 |
| 图片页 | 标题 + 大图 |
| 表格页 | 标题 + 数据表格 |
| 图表页 | 标题 + 柱状图/折线图/饼图 |
| 空白页 | 自由布局 |
| 结束页 | 致谢 / Q&A |

### 2. 检查演示文稿 (check)

PPTX 是 ZIP 文件，用 `adm-zip` 解包读取内部 XML 结构。

**Node.js 检查脚本**：

```javascript
const AdmZip = require('adm-zip');
const fs = require('fs');

const pptxPath = process.argv[2] || 'presentation.pptx';
const zip = new AdmZip(pptxPath);

// 列出所有条目
const entries = zip.getEntries();
const slides = entries.filter(e => /ppt\/slides\/slide\d+\.xml/.test(e.entryName));
const images = entries.filter(e => /ppt\/media\//.test(e.entryName));

console.log('📊 PPT 检查报告:', pptxPath);
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('总幻灯片数:', slides.length);
console.log('媒体文件数:', images.length);
console.log('');

// 逐页分析
slides.forEach((slide, i) => {
    const xml = slide.getData().toString('utf8');
    const hasTitle = /<p:title>/.test(xml);
    const textCount = (xml.match(/<a:t[^>]*>/g) || []).length;
    const hasImage = /pic:pic/.test(xml) || /a:blip/.test(xml);
    const hasTable = /a:tbl/.test(xml);

    let type = '文本';
    if (hasImage && !hasTitle) type = '图片';
    if (hasTable) type = '表格';

    console.log(`页 ${i+1}: [${type}] 标题:${hasTitle?'✅':'⚠️无'} 文本:<span class="bg-green-100">${textCount}</span>段 图片:${hasImage?'🖼️':'-'} 表格:${hasTable?'📊':'-'}`);
});

// 检查问题
console.log('\n⚠️ 检查项:');
let issueCount = 0;
slides.forEach((slide, i) => {
    const xml = slide.getData().toString('utf8');
    const textContent = xml.replace(/<[^>]+>/g, '');
    if (!/<p:title>/.test(xml)) {
        console.log(`  - 第${i+1}页缺少标题`);
        issueCount++;
    }
});
if (issueCount === 0) console.log('  ✅ 未发现问题');
```

**检查项目**：
- 幻灯片总数和版式分布
- 每页是否有标题
- 文本框是否可能溢出（文本过长）
- 引用的媒体文件是否存在于 ZIP 包内
- 字体是否一致

### 3. 编辑现有 PPTX (edit)

通过 `adm-zip` 解包 → 修改 XML → 重新打包。

**支持的编辑操作**：

| 操作 | 方法 |
|------|------|
| 修改文本 | 定位 `<a:t>` 元素，替换文本内容 |
| 添加文本框 | 在 `<p:sp>` 树中插入新的 `<a:txtBody>` |
| 删除幻灯片 | 从 `[Content_Types].xml` 和 `ppt/presentation.xml` 中移除引用，删除 slide XML |
| 添加图片 | 将图片放入 `ppt/media/`，在 slide XML 中添加 `<p:pic>` 元素 |
| 修改主题色 | 编辑 `ppt/theme/theme1.xml` 中的色板 |

**Node.js 修改文本示例**：

```javascript
const AdmZip = require('adm-zip');
const path = require('path');

const [pptxPath, slideIndex, oldText, newText] = process.argv.slice(2);
const zip = new AdmZip(pptxPath);

// 定位目标幻灯片 XML
const slideEntry = zip.getEntry(`ppt/slides/slide${parseInt(slideIndex)+1}.xml`);
let xml = slideEntry.getData().toString('utf8');

// 替换文本（在 <a:t> 标签内）
xml = xml.replace(new RegExp(`(<a:t[^>]*>)${escapeRegex(oldText)}(</a:t>)`, 'g'), `$1${newText}$2`);

// 更新 ZIP 条目
zip.updateFile(`ppt/slides/slide${parseInt(slideIndex)+1}.xml`, Buffer.from(xml));

// 保存
const ext = path.extname(pptxPath);
const base = path.basename(pptxPath, ext);
zip.writeZip(`${base}_edited${ext}`);
console.log('编辑完成，已保存为', `${base}_edited${ext}`);
```

### 4. 批量替换文本 (replace)

遍历所有幻灯片 XML 的所有 `<a:t>` 文本节点，替换匹配的字符串。

```javascript
const AdmZip = require('adm-zip');

const [pptxPath, oldText, newText] = process.argv.slice(2);
const zip = new AdmZip(pptxPath);
let totalReplacements = 0;

zip.getEntries().forEach(entry => {
    if (/ppt\/slides\/slide\d+\.xml/.test(entry.entryName)) {
        let xml = entry.getData().toString('utf8');
        const regex = new RegExp(escapeRegex(oldText), 'g');
        const matches = xml.match(regex);
        if (matches) {
            xml = xml.replace(regex, newText);
            zip.updateFile(entry.entryName, Buffer.from(xml));
            totalReplacements += matches.length;
        }
    }
});

zip.writeZip(pptxPath);  // 原地覆盖
console.log(`替换完成：${totalReplacements} 处`);
```

### 5. 高级功能

**插入表格**（pptxgenjs）：

```javascript
const rows = [
    ['项目', 'Q1', 'Q2', 'Q3', 'Q4'],
    ['收入', '120', '145', '160', '190'],
    ['成本', '80', '90', '95', '100'],
];
slide.addTable(rows, {
    x: 1, y: 1.5, w: 11,
    border: { type:'solid', pt:0.5, color:'CCCCCC' },
    colW: [3, 2, 2, 2, 2],
    rowH: [0.6, 0.5, 0.5],
    fontSize: 14
});
```

**插入图表**（pptxgenjs）：

```javascript
slide.addChart(pptx.charts.BAR, [{
    name: 'Q1',
    labels: ['产品A', '产品B', '产品C'],
    values: [120, 85, 150]
}], {
    x: 1, y: 1.5, w: 11, h: 5,
    showTitle: true, title: '季度销售',
    catAxisTitle: '产品', valAxisTitle: '销售额(万)'
});
```

**插入图片**（pptxgenjs）：

```javascript
slide.addImage({ path:'./image.png', x:1, y:1.5, w:5, h:3.5 });
```

## 反操作与容错

| 问题 | 处理 |
|------|------|
| 输出路径不存在 | 自动 `mkdir -p` 父目录 |
| 文件被占用 | 提示先关闭 PowerPoint 再操作 |
| XML 解析失败 | 降级为纯文本替换，跳过 XML 验证 |
| PPTX 损坏 | 提示文件无效，检查 ZIP 结构 |
| 中文乱码 | 确保 UTF-8 编码写入 |
| `.ppt` 旧格式 | 不支持，提示用 PowerPoint 另存为 `.pptx` |

## 注意事项

- 所有操作默认输出到 workspace 当前目录
- 编辑已有文件前自动创建 `.bak` 备份
- 超过 50 页的 PPTX 逐页处理，不做全量 XML 解析
- 不修改 `<p:txBody>` 结构，只在 `<a:t>` 文本节点内替换
- 中文内容无需特殊字体设置，pptxgenjs 默认使用系统字体
- PPTX 本质是 ZIP，手动修改后用 PowerPoint 打开可能提示"修复"，这是正常的
