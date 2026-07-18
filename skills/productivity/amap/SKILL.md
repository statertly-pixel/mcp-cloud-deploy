---
name: amap
description: "高德地图定位/规划/导航 — geocode, POI search, route planning, distance, transit via AMap API (中国)"
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [amap, gaode, gaode-maps, maps, china, geocoding, routing, navigation, poi, chinese-maps]
category: productivity
    requires_toolsets: [terminal]
---

# 高德地图 (AMap) Skill

中国地区定位、路线规划、POI搜索。基于高德地图开放平台 Web API。

数据源：高德地图 (AMap / AutoNavi) —— 中国最全面的地图数据，覆盖 POI、实时路况、公交、驾车、骑行、步行路线。

## 前置条件

1. **注册高德开放平台** → https://lbs.amap.com/
2. **创建应用** → 控制台 → 应用管理 → 创建新应用
3. **添加 Key** → 选择「Web服务」类型
4. **设置环境变量**：

```bash
export AMAP_API_KEY="你的高德Web服务API Key"
```

推荐写入 `~/.hermes/.env`：

```
AMAP_API_KEY=你的高德Web服务API Key
```

> 个人开发者免费额度：日调用量 5,000 次（每个API独立计算），QPS 限制约 2-5 次/秒。

## 脚本路径

```bash
AMAP=~/.hermes/skills/productivity/amap/scripts/amap_client.py
```

## 命令参考

### search — 地理编码（地址转坐标）

```bash
python3 $AMAP search "北京市朝阳区望京SOHO"
python3 $AMAP search "海南省海口市美兰区五指山路39号"
python3 $AMAP search "上海虹桥火车站"
```

返回：`lat`, `lon`, `level`(地址类型), `address`, `precise`(是否精准匹配)

### reverse — 逆地理编码（坐标转地址）

```bash
python3 $AMAP reverse 39.9042 116.4074
python3 $AMAP reverse 20.0201 110.3494
```

返回：详细地址、省、市、区、街道、门牌号、邮编、商圈、POI列表

### poi — 关键词搜POI

```bash
python3 $AMAP poi "火锅" --city "成都"
python3 $AMAP poi "三甲医院" --city "广州" --offset 20
python3 $AMAP poi "加油站" --lat 39.90 --lon 116.40 --radius 2000
```

支持高德POI类型（`--type`）：
- `060000` 餐饮
- `060100` 中餐厅
- `070000` 购物
- `080000` 生活服务
- `090000` 体育休闲
- `100000` 医疗保健
- `110000` 住宿
- `120000` 风景名胜
- `150000` 汽车服务
- `170000` 生活服务
- `180000` 教育培训
- `190000` 交通设施
- `200000` 金融保险

完整POI分类码表：https://lbs.amap.com/api/webservice/download

### route — 路线规划

```bash
# 驾车
python3 $AMAP route "北京天安门" --to "北京故宫" --mode driving
# 步行
python3 $AMAP route "北京天安门" --to "北京故宫" --mode walking
# 骑行
python3 $AMAP route "上海外滩" --to "陆家嘴" --mode bicycling
# 公交/地铁
python3 $AMAP route "北京西站" --to "北京南站" --mode transit
```

驾车模式可选策略：`--strategy 0` (最快/默认), `1` (避免收费), `2` (距离最短), `3` (不走高速)

返回：总距离、预计时间(含实时路况)、分段指引

### distance — 距离测量

```bash
python3 $AMAP distance "北京天安门" --to "北京故宫"
python3 $AMAP distance "39.9042,116.4074" --to "39.9142,116.4174" --type driving
```

`--type`: `driving`(默认/驾车), `walking`(步行)

### near — 周边搜索

```bash
# 按坐标周边搜
python3 $AMAP near 39.9042 116.4074 --radius 1000 --types 060000,070000

# 按地址名周边搜（自动地理编码）
python3 $AMAP near --near "北京望京" --types 060100 --radius 500
```

### around — 搜周边（整合restaurant/hotel等语义分类）

```bash
python3 $AMAP around "北京天安门" --category restaurant --limit 15
python3 $AMAP around "上海虹桥" --category hotel --radius 2000
```

语义分类：`restaurant`, `hospital`, `hotel`, `school`, `bank`, `mall`, `cafe`, `park`, `gas_station`, `parking`, `bus_stop`, `metro`, `scenic`

### place — 地点详情

```bash
python3 $AMAP place "B001234567"     # 通过POI ID查询
python3 $AMAP place --lat 39.9042 --lon 116.4074  # 查询当前坐标附近地点详情
```

## 工作流示例

**查找附近的医院：**
```
python3 $AMAP around "海口美兰区五指山路" --category hospital --limit 10
```

**从家到公司怎么走（公交）：**
```
python3 $AMAP route "海口美兰区五指山路39号" --to "国兴大道" --mode transit
```

**搜索附近的餐馆：**
```
python3 $AMAP near 20.02 110.35 --types 060100 --radius 1000
```

**地理编码查邮编：**
```
python3 $AMAP search "海南省海口市美兰区五指山路39号"
# 返回结果中的 addressComponent.postcode 就是邮编
```

## 注意事项

- 所有请求需要 `AMAP_API_KEY` 环境变量
- Web服务API Key 只能在服务端使用，**不能**在前端暴露
- 高德坐标系使用 GCJ-02（火星坐标），与 GPS WGS-84 有偏移
- QPS 限制：个人开发者约 2-5次/秒，批量查询建议加 `time.sleep(0.3)`
- `transit` 公交模式不返回分段步骤的文字指引（高德限制），仅返回距离和预估时间
- POI搜索目前使用 `search` 子命令而非旧的 `poi` 子命令

## 验证

```bash
AMAP_API_KEY=your_key python3 ~/.hermes/skills/productivity/amap/scripts/amap_client.py search "北京天安门"
# 应返回 lat=39.9087, lon=116.3975 左右

AMAP_API_KEY=your_key python3 ~/.hermes/skills/productivity/amap/scripts/amap_client.py reverse 39.9087 116.3975
# 应返回 "天安门" 地址
```
