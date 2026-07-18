---
name: route-planner
description: "交通路线规划、地形地貌地况查询 —— 自动调用高德地图API处理任何与路线、地形、地况相关的问题"
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [route, navigation, traffic, terrain, amap, gaode, directions, driving, transit, cycling, walking]
category: autonomous-ai-agents
    requires_toolsets: [terminal]
---

# 路线规划 · 地形地况 Skill

当用户的问题涉及**任何以下场景**时，自动调用高德地图 API 获取数据并回答：

## 🎯 触发条件（命中任一即激活）

| 类别 | 触发关键词（用户说了这些就要调用） |
|------|-----------------------------------|
| **路线规划** | 怎么走、路线、导航、去XX怎么坐车、开车/骑行/步行路线、公交/地铁换乘、从A到B |
| **距离测算** | 多远、多少公里、距离、多久能到、几个红灯 |
| **位置查询** | 在哪、定位、地址在哪、附近有什么、周边、找XX地方 |
| **地形地貌** | 海拔、坡度、地形、地貌、地势、平原/山地/丘陵/盆地、地况、路况 |
| **出行方式** | 打车、公交、地铁、步行、骑行、驾车、自驾、坐几路 |
| **道路信息** | 哪条路、封路、路况、拥堵、施工、限行、岔路口 |

## 📍 脚本路径

```bash
AMAP=~/.hermes/skills/productivity/amap/scripts/amap_client.py
```

## 🧠 决策树：根据用户意图选择命令

### 场景 1：用户问「XX 到 YY 怎么走」

```python
# 先地理编码确定坐标
python3 $AMAP search "起点地址"
python3 $AMAP search "终点地址"

# 然后根据出行方式选择
python3 $AMAP route "起点" --to "终点" --mode driving    # 驾车
python3 $AMAP route "起点" --to "终点" --mode transit     # 公交/地铁
python3 $AMAP route "起点" --to "终点" --mode walking     # 步行
python3 $AMAP route "起点" --to "终点" --mode bicycling   # 骑行
```

**展示要点：** 总距离、预计时间(驾车含实时路况)、分段导航步骤、红灯数

### 场景 2：用户问「多远 / 多少公里」

```python
python3 $AMAP distance "起点" --to "终点" --type driving
# 或
python3 $AMAP distance "起点" --to "终点" --type walking
```

### 场景 3：用户问「XX 附近有什么」

```python
# 语义分类（推荐）
python3 $AMAP around "北京天安门" --category restaurant --limit 10

# 高德分类码（精确控制）
python3 $AMAP around "地址" --category hospital   # 医院
python3 $AMAP around "地址" --category restaurant  # 餐馆
python3 $AMAP around "地址" --category hotel       # 酒店
python3 $AMAP around "地址" --category gas_station # 加油站
python3 $AMAP around "地址" --category metro       # 地铁站
python3 $AMAP around "地址" --category park        # 公园
python3 $AMAP around "地址" --category pharmacy    # 药店
python3 $AMAP around "地址" --category bank        # 银行
python3 $AMAP around "地址" --category school      # 学校
python3 $AMAP around "地址" --category mall        # 购物中心
```

**展示要点：** 每个 POI 的名称、距离、电话、地址，按距离排序

### 场景 4：用户问坐标 / 查地址

```python
# 地址→坐标
python3 $AMAP search "海南省海口市美兰区五指山路39号"

# 坐标→地址
python3 $AMAP reverse 20.0254 110.3502
```

### 场景 5：用户问地形/海拔/路况

```python
# 先用 search 查位置
python3 $AMAP search "地点名"

# 坐标拿到后用 reverse 详查周边信息（含道路信息）
python3 $AMAP reverse lat lon
```

对于地形地貌，结合 `reverse` 返回的 `address_component`（省/市/区/街道）信息，判断所在区域的地形特征。
对于路况，高德驾车路线返回值包含 `traffic_lights`（红灯数）和实时 `duration` 可间接反映拥堵情况。

## 🔌 坐标传递约定

所有命令输出的 `lat`/`lon` 为高德 **GCJ-02（火星坐标系）** 坐标。
当需要将坐标传递给其他系统时，注意坐标系的差异（GPS WGS-84 与 GCJ-02 之间存在偏移）。

## 💡 回答格式建议

### 路线规划回答模板
```
🗺️ 从 [起点] 到 [终点]
━━━━━━━━━━━━━━━━━
📏 距离：[X.X]公里
⏱ 预计：[X]分钟（驾车）
🚦 红灯：[X]个

📋 路线：
1. [第一步]
2. [第二步]
...（关键路段强调）
```

### 周边搜索回答模板
```
📍 [地址] 附近 1000米内的[类型]：
━━━━━━━━━━━━━━━━━
① [名称] — [距离]米 | 📞[电话]（如有）
② ...
```

## ⚠️ 注意事项

- 必须有 `AMAP_API_KEY` 环境变量（已配置在 `~/.hermes/.env`）
- 使用前通过 `set -a; source ~/.hermes/.env; set +a` 加载密钥
- 个人开发者 QPS 约 2-5 次/秒，勿短时间内大量请求
- 高德 API 返回中文地址，直接展示给用户
- `transit`（公交模式）只返距离和预估时间，无分段文字指引
- 驾车策略默认为最快路线，用户可指定 `--strategy 0-8`
