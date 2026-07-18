# SVG Ink-Wash Landscape Patterns for 展板

> Verified in production on the 栖院 project (July 2026). All paths use a viewBox of `0 0 2100 2970` (A4 aspect ratio 210:297).
> After user requested "对比度和背景元素需要增加", the opacity ranges were bumped significantly and more layers were added. Both versions documented below.

## Coordinate System

- viewBox: `0 0 2100 2970`
- Y=0 is top; mountains are drawn from Y=160 (far distance) down to Y=1600 (water)
- Content layer sits on top with z-index: 1
- All paths use `fill="none"` or `fill="#..."` with `opacity` — never use CSS gradients for the mountain shapes themselves

## Full Working Mountain Sequence (High-Contrast Version)

This is the version that passed user scrutiny after "对比度和背景元素需要增加":

```svg
<!-- Far mountains layer 1 — highest, most distant -->
<path d="M0 700 Q 80 500 200 550 Q 350 580 450 480 Q 550 380 700 420
         Q 800 450 920 350 Q 1050 260 1200 300 Q 1320 330 1450 250
         Q 1550 200 1680 240 Q 1800 280 1950 200 Q 2050 160 2100 180
         L 2100 700 Z"
      fill="#7a7068" opacity="0.28"/>

<!-- Far mountains layer 2 — slightly lower, offset peaks -->
<path d="M150 750 Q 250 580 400 620 Q 500 650 600 550 Q 700 460 850 500
         Q 950 520 1050 420 Q 1150 340 1300 370 Q 1420 400 1550 320
         Q 1650 260 1800 300 Q 1900 330 2100 240 L 2100 750 Z"
      fill="#8a8078" opacity="0.22"/>

<!-- Mid mountains left group — starts rising from left edge -->
<path d="M0 850 Q 100 680 220 720 Q 340 750 440 660 Q 540 570 680 600
         Q 780 630 880 540 Q 950 490 1050 510 L 1050 850 Z"
      fill="#6b6058" opacity="0.30"/>

<!-- Mid mountains right group — starts from center-right -->
<path d="M1100 850 Q 1200 680 1320 640 Q 1420 600 1550 540 Q 1650 480
         1780 520 Q 1880 550 1980 480 Q 2050 430 2100 450 L 2100 850 Z"
      fill="#6b6058" opacity="0.28"/>

<!-- Closer mountains left — more defined -->
<path d="M0 1050 Q 80 900 200 920 Q 320 940 420 870 Q 520 800 650 830
         Q 720 850 820 780 Q 880 740 950 760 L 950 1050 Z"
      fill="#5c5149" opacity="0.32"/>

<!-- Closer mountains right -->
<path d="M1200 1050 Q 1300 880 1420 850 Q 1550 810 1680 780 Q 1780 760
         1900 720 Q 2000 690 2100 710 L 2100 1050 Z"
      fill="#5c5149" opacity="0.30"/>

<!-- Foreground hill left — darkest, highest contrast -->
<path d="M-50 1350 Q 80 1220 220 1250 Q 380 1280 520 1200 Q 650 1150
         780 1180 L 780 1350 Z"
      fill="#4a4038" opacity="0.35"/>

<!-- Foreground hill right -->
<path d="M1200 1350 Q 1400 1200 1550 1220 Q 1700 1240 1850 1160
         Q 1950 1120 2100 1150 L 2100 1350 Z"
      fill="#4a4038" opacity="0.35"/>

<!-- Water/river at bottom -->
<path d="M0 1450 Q 300 1420 600 1440 Q 900 1460 1200 1430 Q 1500 1410
         1800 1440 Q 1950 1450 2100 1430 L 2100 1600 Q 1500 1580 1000 1590
         Q 500 1600 0 1580 Z"
      fill="#8a8278" opacity="0.15"/>
```

### Opacity Ladder

| Layer | Color | Opacity | Visual effect |
|-------|-------|---------|--------------|
| Far mountains 1 | `#7a7068` | 0.28 | Medium grey, receding — darker than default doc |
| Far mountains 2 | `#8a8078` | 0.22 | Lighter grey, offset to create depth |
| Mid mountains L | `#6b6058` | 0.30 | Warmer grey-brown |
| Mid mountains R | `#6b6058` | 0.28 | Slightly lighter = implied light source |
| Closer mountains L | `#5c5149` | 0.32 | Strong presence |
| Closer mountains R | `#5c5149` | 0.30 | Slightly lighter right side |
| Foreground hills | `#4a4038` | 0.35 | Warm dark grey, ground plane — highest contrast |
| Water | `#8a8278` | 0.15 | Subtle river band at page bottom |

## Mist Gradients

```svg
<defs>
  <linearGradient id="mist1" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="#c5bfb5" stop-opacity="0"/>
    <stop offset="50%" stop-color="#c5bfb5" stop-opacity="0.20"/>
    <stop offset="100%" stop-color="#c5bfb5" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="mist2" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="#b8b0a6" stop-opacity="0"/>
    <stop offset="40%" stop-color="#b8b0a6" stop-opacity="0.15"/>
    <stop offset="100%" stop-color="#b8b0a6" stop-opacity="0"/>
  </linearGradient>
</defs>
<!-- Apply as rectangles spanning the page, placed between mountain layers -->
<rect x="0" y="780" width="2100" height="50" fill="url(#mist1)"/>
<rect x="0" y="900" width="2100" height="35" fill="url(#mist2)"/>
<rect x="0" y="1100" width="2100" height="30" fill="url(#mist1)"/>
```

Place mist bands between mountain layers (e.g. after far mountains at Y=780, after mid mountains at Y=900, after closer mountains at Y=1100).

## Flying Birds (Dual-Arc Stroke) — High-Visibility Version

```svg
<path d="M1500 480 Q 1510 470 1520 480 Q 1510 475 1500 480" stroke="#444" stroke-width="1" fill="none" opacity="0.35"/>
<path d="M1540 460 Q 1550 450 1560 460 Q 1550 455 1540 460" stroke="#444" stroke-width="1" fill="none" opacity="0.30"/>
<path d="M1470 510 Q 1480 500 1490 510 Q 1480 505 1470 510" stroke="#444" stroke-width="0.9" fill="none" opacity="0.28"/>
<path d="M1570 440 Q 1578 432 1585 440 Q 1578 436 1570 440" stroke="#444" stroke-width="0.8" fill="none" opacity="0.25"/>
<path d="M1430 530 Q 1438 522 1445 530 Q 1438 526 1430 530" stroke="#444" stroke-width="0.8" fill="none" opacity="0.22"/>
<path d="M1600 500 Q 1606 494 1612 500 Q 1606 496 1600 500" stroke="#444" stroke-width="0.7" fill="none" opacity="0.20"/>
```

Each bird = one path with two Q-curves (left wing, right wing). Cluster in upper third of page (Y=440-530), right side. Use 6 birds with descending opacity from lead (0.35) to tail (0.20).

## Pine Trees (Stroke Silhouettes) — 3-per-side Version

```svg
<!-- Left side -->
<path d="M160 1050 L 165 930 L 170 1050 M 155 1050 L 175 1050"
      stroke="#4a4038" stroke-width="2.5" fill="none" opacity="0.28"/>
<path d="M200 1080 L 205 960 L 210 1080 M 195 1080 L 215 1080"
      stroke="#4a4038" stroke-width="2" fill="none" opacity="0.25"/>
<path d="M130 1020 L 135 910 L 140 1020 M 125 1020 L 145 1020"
      stroke="#4a4038" stroke-width="2" fill="none" opacity="0.22"/>

<!-- Right side -->
<path d="M1800 980 L 1805 870 L 1810 980 M 1795 980 L 1815 980"
      stroke="#4a4038" stroke-width="2.5" fill="none" opacity="0.28"/>
<path d="M1850 1020 L 1855 900 L 1860 1020 M 1845 1020 L 1865 1020"
      stroke="#4a4038" stroke-width="2" fill="none" opacity="0.25"/>
<path d="M1900 1050 L 1905 930 L 1910 1050 M 1895 1050 L 1915 1050"
      stroke="#4a4038" stroke-width="2" fill="none" opacity="0.22"/>
```

Place on foreground hills (Y=1000-1100). 3 per side with decreasing stroke-width and opacity toward the edges.

## Cloud Wisps (High-Visibility Version)

```svg
<path d="M150 680 Q 280 665 400 678 Q 460 684 530 676"
      stroke="#8a8278" stroke-width="16" stroke-linecap="round" fill="none" opacity="0.15"/>
<path d="M1400 620 Q 1520 608 1650 620 Q 1720 626 1780 618"
      stroke="#8a8278" stroke-width="14" stroke-linecap="round" fill="none" opacity="0.15"/>
<path d="M0 550 Q 100 540 200 548 Q 260 553 310 545"
      stroke="#8a8278" stroke-width="10" stroke-linecap="round" fill="none" opacity="0.10"/>
```

Place at Y=550-700, spanning ~200-500 units wide. Thicker stroke (14-16px) and higher opacity (0.10-0.15) than the baseline version make mist more visible.

## Small Boat on Water

```svg
<path d="M900 1460 Q 920 1448 940 1460 L 920 1455 Z"
      fill="#4a4038" opacity="0.20"/>
<path d="M920 1452 L 920 1435 M 918 1440 L 922 1440"
      stroke="#4a4038" stroke-width="0.8" fill="none" opacity="0.18"/>
```

Placed at Y=1435-1460 on the water band. Adds a human-scale detail that increases perceived landscape depth.

## Verification Trick

When debugging invisible background: temporarily set `opacity="1"` on a single mountain path. If it appears as a solid dark shape, the SVG is positioned correctly — dial opacity back down. If nothing appears, the SVG element itself is broken (wrong viewBox, or paths off-screen).

## Common Mistakes

| Mistake | Symptom | Fix |
|---------|---------|-----|
| viewBox wrong | Mountains off-screen or distorted | Must be 2100 2970 for A4 |
| No `preserveAspectRatio` | SVG stretches/squishes | Add `xMidYMid meet` |
| Opacity < 0.10 | Invisible on white background | Bump to 0.15-0.35 |
| All mountains same color | Flat, no depth | Vary from `#7a7068` (far) to `#4a4038` (near) |
| Path Z-order wrong | Close mountains behind far ones | Draw far→mid→close→foreground→water in sequence |
| Only one mountain layer | Thin, unconvincing landscape | Split each layer into left+right, add 2nd far layer |
| No water/river at bottom | Page feels bottom-heavy | Add water band at Y=1450-1600, opacity 0.15 |