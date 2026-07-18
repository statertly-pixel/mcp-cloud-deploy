# DWG GBK Byte Patterns for Chinese Room Names

Common Chinese room names as GBK-encoded byte patterns for binary search in DWG files:

| Room Name | GBK Bytes | Notes |
|-----------|-----------|-------|
| 客厅 (living room) | `b'\xbf\xcd\xcc\xfc'` |  |
| 餐厅 (dining room) | `b'\xb2\xcd\xcc\xfc'` |  |
| 主卧 (master bedroom) | `b'\xd6\xf7\xce\xd4'` |  |
| 厨房 (kitchen) | `b'\xb3\xfe\xb7\xbf'` |  |
| 卫生间 (bathroom) | `b'\xce\xc0\xc9\xfa\xbc\xe4'` | 3 chars |
| 杂物间 (storage) | `b'\xd4\xd3\xce\xef\xbc\xe4'` | 3 chars |
| 杂物 | `b'\xd4\xd3\xce\xef'` | 2 chars |
| 书房 (study) | `b'\xca\xe9\xb7\xbf'` |  |
| 卧室 (bedroom) | `b'\xce\xd4\xca\xd2'` | generic bedroom |
| 客房 (guest room) | `b'\xbf\xcd\xce\xd4'` | same as 客卧 |
| 客卧 (guest bedrm) | `b'\xbf\xcd\xce\xd4'` | same as 客房 |
| 楼梯间 (stairwell) | `b'\xc2\xa5\xcc\xdd\xbc\xe4'` | 3 chars |
| 阳台 (balcony) | `b'\xd1\xf4\xcc\xa8'` |  |
| 露台 (terrace) | `b'\xc2\xb6\xcc\xa8'` |  |
| 车位 (parking space) | `b'\xb3\xb5\xce\xbb'` |  |
| 停车位 (parking) | `b'\xcd\xa3\xb3\xb5\xce\xbb'` | 3 chars |
| 楼梯 (stairs) | `b'\xc2\xa5\xcc\xdd'` |  |
| 入户 (entrance) | `b'\xc8\xeb\xbb\xa7'` |  |
| 走廊 (corridor) | `b'\xd7\xdf\xc0\xc9'` |  |
| 一层 (1st floor) | `b'\xd2\xbb\xb2\xe3'` |  |
| 二层 (2nd floor) | `b'\xb6\xfe\xb2\xe3'` |  |

# Elevation-to-Plan Window Mapping

When aligning floor plan windows with elevation drawings (Chinese residential):

| Elevation | Typical Content |
|-----------|-----------------|
| 南立面 (South) | Main entrance, large windows for living/dining rooms, balcony doors |
| 北立面 (North) | Bedroom windows (smaller), bathroom high windows |
| 东立面 (East) | Narrow vertical windows, stairwell windows, entry corridor |
| 西立面 (West) | Minimal windows (privacy), bathroom/storage narrow windows |

# Typical Door/Window Codes

| Code | Meaning |
|------|---------|
| M0821 | Door 800×2100mm |
| M0921 | Door 900×2100mm |
| M1821 | Door 1800×2100mm (double) |
| C1817 | Window 1800×1700mm |
| C1821 | Window 1800×2100mm |
| C2117 | Window 2100×1700mm |
| C2423 | Window 2400×2300mm |
| MC3827 | Door+window combo 3800×2700mm |
| TM1824 | Sliding door 1800×2400mm |
| FM1022 | Fire door 1000×2200mm |
