# SVG Schematic Patterns for Architectural Case Studies

Reusable inline SVG templates for when real CAD images or photos are unavailable. All patterns are self-contained (no external assets) and render natively in any browser.

## 1. Floor Plan Schematic

```html
<svg width="400" height="280" viewBox="0 0 400 280" style="background:#f0ede6;border:1px solid #ddd;">
  <!-- Exterior wall -->
  <rect x="50" y="30" width="300" height="200" fill="#eee" stroke="#888" stroke-width="2"/>
  <!-- Rooms -->
  <rect x="60" y="40" width="80" height="60" fill="#ddd"/>
  <text x="80" y="75" font-family="sans-serif" font-size="9" fill="#666">Room A</text>
  <rect x="150" y="40" width="80" height="60" fill="#ddd"/>
  <text x="165" y="75" font-family="sans-serif" font-size="9" fill="#666">Room B</text>
  <!-- Circulation / hallway -->
  <rect x="60" y="110" width="170" height="30" fill="#eee"/>
  <text x="110" y="130" font-family="sans-serif" font-size="8" fill="#666">走廊/过道</text>
  <!-- Title -->
  <text x="120" y="260" font-family="sans-serif" font-size="10" fill="#555">方案平面示意</text>
</svg>
```

## 2. Elevation Schematic

```html
<svg width="400" height="280" viewBox="0 0 400 280" style="background:#f0ede6;border:1px solid #ddd;">
  <!-- Building outline -->
  <rect x="50" y="60" width="300" height="150" fill="#eee" stroke="#888" stroke-width="2"/>
  <!-- Roof -->
  <polygon points="40,60 200,20 360,60" fill="#ddd" stroke="#888" stroke-width="1"/>
  <!-- Windows -->
  <rect x="70" y="80" width="50" height="60" fill="#ddf" stroke="#666" stroke-width="1"/>
  <rect x="280" y="80" width="50" height="60" fill="#ddf" stroke="#666" stroke-width="1"/>
  <!-- Door -->
  <rect x="170" y="120" width="60" height="90" fill="#ccc" stroke="#666" stroke-width="1"/>
  <!-- Ground -->
  <rect x="40" y="210" width="320" height="4" fill="#aaa"/>
  <text x="135" y="260" font-family="sans-serif" font-size="10" fill="#555">立面示意</text>
</svg>
```

## 3. Section Schematic

```html
<svg width="400" height="280" viewBox="0 0 400 280" style="background:#f0ede6;border:1px solid #ddd;">
  <!-- Roof -->
  <polygon points="50,40 200,10 350,40" fill="#ccc" stroke="#888" stroke-width="2"/>
  <!-- Floor slabs -->
  <rect x="60" y="60" width="280" height="8" fill="#aaa"/>
  <rect x="60" y="150" width="280" height="8" fill="#aaa"/>
  <!-- Walls (section cut) -->
  <rect x="60" y="68" width="12" height="82" fill="#888"/>
  <rect x="328" y="68" width="12" height="82" fill="#888"/>
  <!-- Room labels -->
  <text x="140" y="110" font-family="sans-serif" font-size="9" fill="#666">二层</text>
  <text x="140" y="200" font-family="sans-serif" font-size="9" fill="#666">一层</text>
  <!-- Foundation -->
  <rect x="50" y="220" width="300" height="6" fill="#999"/>
  <text x="145" y="260" font-family="sans-serif" font-size="10" fill="#555">1-1 剖面示意</text>
</svg>
```

## 4. Bubble / Functional Zone Diagram

```html
<svg width="400" height="280" viewBox="0 0 400 280" style="background:#f0ede6;border:1px solid #ddd;">
  <!-- Zone circles -->
  <ellipse cx="120" cy="100" rx="60" ry="45" fill="#ddf" stroke="#88a" stroke-width="1" opacity="0.8"/>
  <text x="90" y="105" font-family="sans-serif" font-size="9" fill="#555">公共区</text>
  <ellipse cx="280" cy="80" rx="55" ry="40" fill="#dfd" stroke="#8a8" stroke-width="1" opacity="0.8"/>
  <text x="258" y="85" font-family="sans-serif" font-size="9" fill="#555">私密区</text>
  <ellipse cx="200" cy="200" rx="70" ry="50" fill="#ffd" stroke="#aa8" stroke-width="1" opacity="0.8"/>
  <text x="175" y="205" font-family="sans-serif" font-size="9" fill="#555">服务区</text>
  <!-- Connections -->
  <line x1="170" y1="110" x2="230" y2="110" stroke="#999" stroke-width="1" stroke-dasharray="4,3"/>
  <line x1="150" y1="145" x2="180" y2="175" stroke="#999" stroke-width="1" stroke-dasharray="4,3"/>
  <line x1="260" y1="160" x2="240" y2="175" stroke="#999" stroke-width="1" stroke-dasharray="4,3"/>
  <text x="150" y="265" font-family="sans-serif" font-size="10" fill="#555">功能分区泡泡图</text>
</svg>
```

## 5. Site Plan Schematic

```html
<svg width="400" height="280" viewBox="0 0 400 280" style="background:#f0ede6;border:1px solid #ddd;">
  <!-- Site boundary -->
  <path d="M50,200 L30,100 Q100,40 200,50 Q300,60 370,100 L380,200 Q250,240 50,200Z" fill="#e8e4dc" stroke="#888" stroke-width="1"/>
  <!-- Building footprint -->
  <rect x="140" y="100" width="120" height="60" fill="#ccc" stroke="#888" stroke-width="2"/>
  <text x="170" y="135" font-family="sans-serif" font-size="9" fill="#555">建筑</text>
  <!-- Road -->
  <path d="M350,200 Q350,240 200,230 Q80,220 50,200" stroke="#aaa" stroke-width="8" fill="none" opacity="0.5"/>
  <!-- Trees -->
  <circle cx="90" cy="70" r="8" fill="#8a8" opacity="0.6"/>
  <circle cx="110" cy="60" r="6" fill="#8a8" opacity="0.6"/>
  <circle cx="300" cy="180" r="7" fill="#8a8" opacity="0.6"/>
  <circle cx="320" cy="170" r="5" fill="#8a8" opacity="0.6"/>
  <!-- North arrow -->
  <polygon points="365,30 370,45 360,45" fill="#666"/>
  <text x="368" y="28" font-family="sans-serif" font-size="7" fill="#666">北</text>
  <text x="130" y="265" font-family="sans-serif" font-size="10" fill="#555">总平面示意 1:200</text>
</svg>
```

## Usage Notes

- Set `style="background:#f0ede6;border:1px solid #ddd;"` on SVG root for consistent appearance
- Adjust `viewBox` to match your aspect ratio (always use the `viewBox` not just `width/height`)
- Use `font-family="sans-serif"` for Chinese text — system fonts handle CJK reliably
- Test in browser before finalizing; SVG renders are pixel-perfect at any zoom level
- For case studies in training reports, pair each SVG with a 50-100 word description
