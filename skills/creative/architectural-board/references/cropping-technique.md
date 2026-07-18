# Drawing Cropping Technique for 展板

## Source: Session with 栖院 project (June 2026)

### Key Lessons Learned

#### 1. Always analyze the full page first
Before any cropping, render the full PDF page at 600 DPI and analyze with `vision_analyze` to get percentage-based boundary coordinates for EACH drawing.

**Why percentages?** The coordinates from vision analysis are in 0-100% of the rendered image. Convert to pixels by multiplying by the actual image dimensions.

#### 2. Add margin tricks
- Use the vision analysis boundaries as a starting point, then **add ~1% margin** inside each boundary to avoid adjacent content
- If a title character is cut off, extend the relevant boundary by 1-2%

#### 3. Elevations must be uniform
Always resize all elevation drawings to the **same dimensions** after cropping:
1. Find max width and max height across all elevations
2. Scale each to the target height
3. Pad with white background to match the target width
4. This prevents visual imbalance in the 2-column grid

#### 4. Validate every crop
After cropping, use `vision_analyze` on each cropped image with specific questions:
- "Is the title complete?"
- "Is the roof/顶部完整?"
- "Is there content from adjacent drawings mixed in?"

#### 5. Common failure modes
| Symptom | Cause | Fix |
|---------|-------|-----|
| "层平面图" missing "一" | Left boundary too tight | Extend left 1-2% |
| Roof cut off on elevation | Top boundary too low | Move top boundary up 1-2% |
| Bottom of plan has extra lines | Bottom boundary too low | Raise bottom boundary |
| Elevations look different sizes | Not resized uniformly | Resize all to same height |

#### 6. CAD PDF layout patterns
Chinese architectural PDFs typically follow this layout:
- **Left column** (40-47%): Floor plans stacked vertically (一层 above, 二层 below)
- **Right column** (55-85%): Elevations stacked vertically (侧面 top, 背面 middle, 正面 bottom)
- Each drawing has its title underlined in green at the bottom
- Scale indicator "1:100" at bottom-right of each drawing

#### 7. Site plan cropping — DON'T erase contours
When cropping a site map for 总平面图:
- **Never erase contour lines/terrain** — they're essential site information
- If annotation text overlaps contours, **crop to a clean area** instead of erasing
- Target ~1:1 aspect ratio for the final site plan image
- Remove blank vertical space aggressively (users dislike wasted space)

#### 8. Image file paths with Chinese characters
- `cv2.imread()` and `cv2.imwrite()` **fail silently** on Windows with Chinese paths
- Always use PIL for reading/saving: `Image.open(path)` → numpy → OpenCV, and reverse for saving
- This applies to ALL image operations in this workflow
