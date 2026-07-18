#!/usr/bin/env python3
"""
amap_client.py - 高德地图定位/路线规划/导航 CLI 工具
基于高德开放平台 Web API (https://lbs.amap.com/)

Commands:
  search     - 地理编码：地址 → 坐标
  reverse    - 逆地理编码：坐标 → 地址
  poi        - POI关键词搜索
  around     - 周边搜索（语义分类）
  near       - 周边搜索（高德分类码）
  route      - 路线规划（驾车/步行/骑行/公交）
  distance   - 距离测量
  place      - 地点详情
"""

import argparse
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

AMAP_BASE = "https://restapi.amap.com/v3"

USER_AGENT = "HermesAgent/AMapSkill/1.0"

# 语义分类 → 高德POI分类码
SEMANTIC_CATEGORIES = {
    "restaurant":  "060100",    # 中餐厅/外国餐厅
    "hospital":    "090100",    # 综合医院
    "hotel":       "100000",    # 住宿服务
    "school":      "140000",    # 教育培训
    "bank":        "160000",    # 银行
    "mall":        "060200",    # 购物中心
    "cafe":        "060300",    # 咖啡厅/茶馆
    "park":        "110000",    # 公园/景区
    "gas_station": "150100",    # 加油站
    "parking":     "150200",    # 停车场
    "bus_stop":    "150500",    # 公交车站
    "metro":       "150600",    # 地铁站
    "scenic":      "110000",    # 风景名胜
    "pharmacy":    "090200",    # 药店
    "supermarket": "070100",    # 超市
    "atm":         "160200",    # ATM
    "police":      "180200",    # 派出所
    "library":     "140200",    # 图书馆
    "cinema":      "130200",    # 电影院
    "hospital_all":"090000",    # 医疗保健（全）
    "catering":    "060000",    # 餐饮（全）
    "shopping":    "070000",    # 购物（全）
}

ROUTE_STRATEGIES = {
    0: "最快路线",
    1: "避免收费",
    2: "距离最短",
    3: "不走高速",
    4: "躲避拥堵",
    5: "不走高速+避免收费",
    6: "躲避拥堵+避免收费",
    7: "躲避拥堵+不走高速",
    8: "躲避拥堵+避免收费+不走高速",
}

MAX_RETRIES = 3
RETRY_DELAY = 1.0

# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------


def get_api_key():
    key = os.environ.get("AMAP_API_KEY", "")
    if not key:
        print(json.dumps({
            "error": "AMAP_API_KEY 环境变量未设置。请注册高德开放平台 https://lbs.amap.com/ 后设置 Key。",
            "status": "error"
        }, ensure_ascii=False))
        sys.exit(1)
    return key


def print_json(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def error_exit(message, code=1):
    print_json({"error": message, "status": "error"})
    sys.exit(code)


def http_get(url, params, retries=MAX_RETRIES):
    params["key"] = get_api_key()
    full_url = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full_url, headers={"User-Agent": USER_AGENT})

    last_error = None
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read().decode("utf-8")
                data = json.loads(raw)
                if data.get("status") != "1":
                    info = data.get("info", "unknown error")
                    # 10003 是 invalid key, 不要重试
                    if data.get("infocode") == "10003":
                        error_exit(f"高德 API Key 无效: {info}")
                    last_error = f"高德API返回错误: {info}"
                    if attempt < retries:
                        time.sleep(RETRY_DELAY * attempt)
                        continue
                    error_exit(last_error)
                return data
        except urllib.error.HTTPError as exc:
            last_error = f"HTTP {exc.code}: {exc.reason}"
            if exc.code in {429, 503, 502, 504}:
                time.sleep(RETRY_DELAY * attempt)
            else:
                error_exit(last_error)
        except urllib.error.URLError as exc:
            last_error = f"网络错误: {exc.reason}"
            time.sleep(RETRY_DELAY * attempt)
        except json.JSONDecodeError as exc:
            last_error = f"JSON解析错误: {exc}"
            time.sleep(RETRY_DELAY * attempt)

    error_exit(f"请求失败(重试{retries}次后). 最后错误: {last_error}")


def geocode(address, city=""):
    """地理编码：地址 → (lat, lon, formatted_address)"""
    params = {"address": address, "output": "JSON"}
    if city:
        params["city"] = city
    data = http_get(f"{AMAP_BASE}/geocode/geo", params)
    geocodes = data.get("geocodes", [])
    if not geocodes:
        error_exit(f"未能找到地址: {address}")
    g = geocodes[0]
    loc = g.get("location", "")
    if not loc:
        error_exit(f"地址无坐标: {address}")
    parts = loc.split(",")
    return float(parts[1]), float(parts[0]), g.get("formatted_address", address), g


def format_duration(seconds):
    seconds = float(seconds)
    if seconds < 60:
        return f"{round(seconds)}秒"
    minutes = seconds / 60
    if minutes < 60:
        return f"{round(minutes)}分钟"
    hours = int(minutes // 60)
    mins = round(minutes % 60)
    return f"{hours}小时{mins}分钟"


def format_distance(metres):
    metres = float(metres)
    if metres < 1000:
        return f"{round(metres)}米"
    return f"{round(metres / 1000, 2)}公里"


# ---------------------------------------------------------------------------
# 命令: search — 地理编码
# ---------------------------------------------------------------------------


def cmd_search(args):
    """地址转坐标"""
    address = " ".join(args.address)
    city = args.city or ""
    lat, lon, formatted, geocode_data = geocode(address, city)
    g = geocode_data

    print_json({
        "query": address,
        "city": city,
        "lat": lat,
        "lon": lon,
        "formatted_address": formatted,
        "level": g.get("level", ""),
        "precise": g.get("precise") == "1",
        "confidence": int(g.get("confidence", 0)),
        "adcode": g.get("adcode", ""),
        "address_component": {
            "province": g.get("province", ""),
            "city": g.get("city", ""),
            "district": g.get("district", ""),
            "township": g.get("township", ""),
            "street": g.get("street", ""),
            "number": g.get("number", ""),
            "postcode": g.get("postcode", ""),
        },
        "source": "高德地图(AMap)",
    })


# ---------------------------------------------------------------------------
# 命令: reverse — 逆地理编码
# ---------------------------------------------------------------------------


def cmd_reverse(args):
    """坐标转地址"""
    lat = float(args.lat)
    lon = float(args.lon)
    radius = args.radius or 1000

    params = {
        "location": f"{lon},{lat}",
        "output": "JSON",
        "radius": radius,
        "extensions": "all",
    }
    data = http_get(f"{AMAP_BASE}/geocode/regeo", params)
    regeo = data.get("regeocode", {})

    addr = regeo.get("formatted_address", "")
    ac = regeo.get("addressComponent", {})

    # 提取附近的POI
    pois = []
    for p in regeo.get("pois", [])[:10]:
        pois.append({
            "name": p.get("name", ""),
            "type": p.get("type", ""),
            "distance": p.get("distance", ""),
            "address": p.get("address", ""),
        })

    # 提取道路信息
    roads = []
    for r in regeo.get("roads", [])[:5]:
        roads.append({
            "name": r.get("name", ""),
            "distance": r.get("distance", ""),
        })

    print_json({
        "lat": lat,
        "lon": lon,
        "formatted_address": addr,
        "address_component": {
            "province": ac.get("province", ""),
            "city": ac.get("city", "") or ac.get("citycode", ""),
            "district": ac.get("district", ""),
            "township": ac.get("township", ""),
            "citycode": ac.get("citycode", ""),
            "adcode": ac.get("adcode", ""),
            "street": ac.get("streetNumber", {}).get("street", "") if isinstance(ac.get("streetNumber"), dict) else "",
            "number": ac.get("streetNumber", {}).get("number", "") if isinstance(ac.get("streetNumber"), dict) else "",
            "postcode": ac.get("postcode", ""),
        },
        "nearby_pois": pois,
        "nearby_roads": roads,
        "business_area": regeo.get("businessAreas", []),
        "source": "高德地图(AMap)",
    })


# ---------------------------------------------------------------------------
# 命令: poi — 关键词搜POI
# ---------------------------------------------------------------------------


def cmd_poi(args):
    """关键词搜索POI"""
    keywords = " ".join(args.keywords)
    params = {
        "keywords": keywords,
        "output": "JSON",
        "offset": args.offset or 10,
        "page": args.page or 1,
    }

    if args.city:
        params["city"] = args.city
    if args.types:
        params["types"] = args.types
    if args.lat and args.lon:
        params["location"] = f"{args.lon},{args.lat}"
        params["radius"] = args.radius or 1000

    if args.extensions == "all":
        params["extensions"] = "all"

    data = http_get(f"{AMAP_BASE}/place/text", params)

    pois = []
    for p in data.get("pois", []):
        loc = p.get("location", "").split(",")
        lat = float(loc[1]) if len(loc) == 2 else None
        lon = float(loc[0]) if len(loc) == 2 else None
        pois.append({
            "name": p.get("name", ""),
            "type": p.get("type", ""),
            "typecode": p.get("typecode", ""),
            "address": p.get("address", ""),
            "lat": lat,
            "lon": lon,
            "pname": p.get("pname", ""),
            "cityname": p.get("cityname", ""),
            "adname": p.get("adname", ""),
            "distance": p.get("distance", ""),
            "tel": p.get("tel", ""),
            "website": p.get("website", ""),
            "business_area": p.get("business_area", ""),
        })

    print_json({
        "keywords": keywords,
        "city": args.city or "",
        "types": args.types or "",
        "count": len(pois),
        "total": int(data.get("count", 0)),
        "results": pois,
        "source": "高德地图(AMap)",
    })


# ---------------------------------------------------------------------------
# 命令: around — 周边搜索(语义分类)
# ---------------------------------------------------------------------------


def cmd_around(args):
    """周边搜POI(语义分类)"""
    if args.near:
        lat, lon, address, _ = geocode(" ".join(args.near))
        center_name = address
    else:
        lat = float(args.lat)
        lon = float(args.lon)
        center_name = f"{lat},{lon}"

    category = args.category.lower()
    types = SEMANTIC_CATEGORIES.get(category)

    params = {
        "location": f"{lon},{lat}",
        "output": "JSON",
        "offset": args.limit or 10,
        "radius": args.radius or 1000,
    }

    if types:
        params["types"] = types

    # 如果有关键词，也传给keywords
    if args.keywords:
        params["keywords"] = " ".join(args.keywords)

    data = http_get(f"{AMAP_BASE}/place/around", params)

    pois = []
    for p in data.get("pois", []):
        loc = p.get("location", "").split(",")
        lat2 = float(loc[1]) if len(loc) == 2 else None
        lon2 = float(loc[0]) if len(loc) == 2 else None
        pois.append({
            "name": p.get("name", ""),
            "type": p.get("type", ""),
            "typecode": p.get("typecode", ""),
            "address": p.get("address", ""),
            "lat": lat2,
            "lon": lon2,
            "distance": p.get("distance", ""),
            "tel": p.get("tel", ""),
            "website": p.get("website", ""),
        })

    print_json({
        "center": center_name,
        "lat": lat,
        "lon": lon,
        "category": category,
        "amap_types": types or "(未匹配)",
        "radius": params["radius"],
        "count": len(pois),
        "total": int(data.get("count", 0)),
        "results": pois,
        "source": "高德地图(AMap)",
    })


# ---------------------------------------------------------------------------
# 命令: near — 高德分类码周边搜索
# ---------------------------------------------------------------------------


def cmd_near(args):
    """高德分类码周边搜索"""
    if args.near:
        lat, lon, address, _ = geocode(" ".join(args.near))
        center_name = address
    else:
        lat = float(args.lat)
        lon = float(args.lon)
        center_name = f"{lat},{lon}"

    types = args.types or ""
    keywords = " ".join(args.keywords) if args.keywords else ""

    params = {
        "location": f"{lon},{lat}",
        "output": "JSON",
        "offset": args.limit or 10,
        "radius": args.radius or 1000,
    }
    if types:
        params["types"] = types
    if keywords:
        params["keywords"] = keywords

    data = http_get(f"{AMAP_BASE}/place/around", params)

    pois = []
    for p in data.get("pois", []):
        loc = p.get("location", "").split(",")
        lat2 = float(loc[1]) if len(loc) == 2 else None
        lon2 = float(loc[0]) if len(loc) == 2 else None
        pois.append({
            "name": p.get("name", ""),
            "type": p.get("type", ""),
            "typecode": p.get("typecode", ""),
            "address": p.get("address", ""),
            "lat": lat2,
            "lon": lon2,
            "distance": p.get("distance", ""),
            "tel": p.get("tel", ""),
        })

    print_json({
        "center": center_name,
        "lat": lat,
        "lon": lon,
        "types": types or "全部",
        "radius": params["radius"],
        "count": len(pois),
        "total": int(data.get("count", 0)),
        "results": pois,
        "source": "高德地图(AMap)",
    })


# ---------------------------------------------------------------------------
# 命令: route — 路线规划
# ---------------------------------------------------------------------------


def _resolve_route_endpoint(mode):
    endpoints = {
        "driving": f"{AMAP_BASE}/direction/driving",
        "walking": f"{AMAP_BASE}/direction/walking",
        "bicycling": f"{AMAP_BASE}/direction/bicycling",
        "transit": f"{AMAP_BASE}/direction/transit/integrated",
    }
    return endpoints.get(mode)


def cmd_route(args):
    """路线规划"""
    origin_text = " ".join(args.origin)
    dest_text = " ".join(args.to)
    mode = args.mode.lower()

    if mode not in ("driving", "walking", "bicycling", "transit"):
        error_exit(f"不支持的出行方式: {mode}，可选: driving, walking, bicycling, transit")

    # 解析起点终点
    if "," in origin_text and origin_text.replace(",", "").replace(".", "").replace("-", "").isdigit():
        parts = origin_text.split(",")
        o_lat, o_lon = float(parts[0]), float(parts[1])
        origin_loc = f"{o_lon},{o_lat}"
        o_name = origin_text
    else:
        o_lat, o_lon, o_name, _ = geocode(origin_text)
        origin_loc = f"{o_lon},{o_lat}"

    if "," in dest_text and dest_text.replace(",", "").replace(".", "").replace("-", "").isdigit():
        parts = dest_text.split(",")
        d_lat, d_lon = float(parts[0]), float(parts[1])
        dest_loc = f"{d_lon},{d_lat}"
        d_name = dest_text
    else:
        d_lat, d_lon, d_name, _ = geocode(dest_text)
        dest_loc = f"{d_lon},{d_lat}"

    endpoint = _resolve_route_endpoint(mode)
    params = {
        "origin": origin_loc,
        "destination": dest_loc,
        "output": "JSON",
    }

    if mode == "driving":
        strategy = args.strategy if args.strategy is not None else 0
        params["strategy"] = strategy
        params["extensions"] = "all"
    elif mode == "transit":
        params["city"] = args.city or ""
        params["cityd"] = args.cityd or args.city or ""

    data = http_get(endpoint, params)

    route_data = data.get("route", {})

    if mode == "transit":
        # 公交模式结构不同
        transits = route_data.get("transits", [])
        plans = []
        for t in transits[:3]:
            duration = t.get("duration", 0)
            walking_dist = t.get("walking_distance", 0)
            segments = []
            for seg in t.get("segments", []):
                seg_info = {}
                if "walking" in seg:
                    seg_info["type"] = "步行"
                    seg_info["distance"] = seg["walking"].get("distance", 0)
                    seg_info["instruction"] = seg["walking"].get("instruction", "")
                elif "bus" in seg:
                    bus = seg["bus"]
                    buslines = bus.get("buslines", [])
                    seg_info["type"] = "公交"
                    seg_info["bus_info"] = [{
                        "name": bl.get("name", ""),
                        "start_stop": bl.get("start_stop", ""),
                        "end_stop": bl.get("end_stop", ""),
                        "distance": bl.get("distance", ""),
                    } for bl in buslines[:3]]
                elif "railway" in seg:
                    rail = seg["railway"]
                    seg_info["type"] = "火车/地铁"
                    seg_info["name"] = rail.get("name", "")
                    seg_info["trip"] = f"{rail.get('departure_stop', {}).get('name', '')} → {rail.get('arrival_stop', {}).get('name', '')}"
                elif "taxi" in seg:
                    seg_info["type"] = "出租车"
                    seg_info["distance"] = seg["taxi"].get("distance", 0)
                segments.append(seg_info)

            plans.append({
                "duration": format_duration(duration),
                "duration_s": int(duration),
                "walking_distance_m": int(walking_dist),
                "segments": segments,
            })

        print_json({
            "origin": o_name,
            "destination": d_name,
            "mode": mode,
            "plan_count": len(plans),
            "plans": plans,
            "source": "高德地图(AMap)",
        })
        return

    paths = route_data.get("paths", [])

    # 驾车/步行/骑行的标准结构
    results = []
    for path in paths[:3]:
        steps = []
        for leg in path.get("steps", []):
            leg_roads = leg.get("road", "") or leg.get("instruction", "")
            steps.append({
                "instruction": leg.get("instruction", ""),
                "road": leg.get("road", ""),
                "distance_m": int(float(leg.get("distance", 0))),
                "duration_s": int(float(leg.get("duration", 0))),
                "orientation": leg.get("orientation", ""),
                "action": leg.get("action", ""),
            })

        result = {
            "distance": format_distance(path.get("distance", 0)),
            "distance_m": int(float(path.get("distance", 0))),
            "duration": format_duration(path.get("duration", 0)),
            "duration_s": int(float(path.get("duration", 0))),
            "tolls": path.get("tolls", "0"),
            "steps": steps,
            "step_count": len(steps),
        }

        if mode == "driving":
            result["traffic_lights"] = path.get("traffic_lights", "0")
            result["restriction"] = path.get("restriction", "0") == "1"

        results.append(result)

    strategy_name = ROUTE_STRATEGIES.get(args.strategy, "") if mode == "driving" else ""

    print_json({
        "origin": o_name,
        "destination": d_name,
        "mode": mode,
        "strategy": strategy_name if mode == "driving" else "",
        "route_count": len(results),
        "routes": results,
        "source": "高德地图(AMap)",
    })


# ---------------------------------------------------------------------------
# 命令: distance — 距离测量
# ---------------------------------------------------------------------------


def cmd_distance(args):
    """距离测量"""
    type_map = {"driving": 0, "walking": 1}
    dist_type = type_map.get(args.type, 0)

    origins_text = " ".join(args.origin)
    dest_text = " ".join(args.dest)

    # 解析起点
    if "," in origins_text and origins_text.replace(",", "").replace(".", "").replace("-", "").isdigit():
        parts = origins_text.split(",")
        o_loc = f"{parts[1]},{parts[0]}"  # fix: 用户输入 lat,lon → 转为 lon,lat
        o_name = origins_text
    else:
        o_lat, o_lon, o_name, _ = geocode(origins_text)
        o_loc = f"{o_lon},{o_lat}"

    # 解析终点
    if "," in dest_text and dest_text.replace(",", "").replace(".", "").replace("-", "").isdigit():
        parts = dest_text.split(",")
        d_loc = f"{parts[1]},{parts[0]}"
        d_name = dest_text
    else:
        d_lat, d_lon, d_name, _ = geocode(dest_text)
        d_loc = f"{d_lon},{d_lat}"

    params = {
        "type": dist_type,
        "origins": o_loc,
        "destination": d_loc,
        "output": "JSON",
    }
    data = http_get(f"{AMAP_BASE}/distance", params)

    results = data.get("results", [])
    if not results:
        error_exit("距离计算失败")

    r = results[0]
    dist_m = int(r.get("distance", 0))
    duration_s = int(r.get("duration", 0))

    print_json({
        "origin": o_name,
        "destination": d_name,
        "type": args.type or "driving",
        "distance": format_distance(dist_m),
        "distance_m": dist_m,
        "duration": format_duration(duration_s),
        "duration_s": duration_s,
        "source": "高德地图(AMap)",
    })


# ---------------------------------------------------------------------------
# 命令: place — 地点详情
# ---------------------------------------------------------------------------


def cmd_place(args):
    """查询地点详情"""
    if args.poi_id:
        params = {
            "id": args.poi_id,
            "output": "JSON",
            "extensions": "all",
        }
        data = http_get(f"{AMAP_BASE}/place/detail", params)
        pois_data = data.get("pois", [])
        if not pois_data:
            error_exit(f"未找到POI: {args.poi_id}")

        p = pois_data[0]
        loc = p.get("location", "").split(",")
        lat = float(loc[1]) if len(loc) == 2 else None
        lon = float(loc[0]) if len(loc) == 2 else None

        print_json({
            "id": p.get("id", ""),
            "name": p.get("name", ""),
            "type": p.get("type", ""),
            "typecode": p.get("typecode", ""),
            "address": p.get("address", ""),
            "lat": lat,
            "lon": lon,
            "pname": p.get("pname", ""),
            "cityname": p.get("cityname", ""),
            "adname": p.get("adname", ""),
            "tel": p.get("tel", ""),
            "website": p.get("website", ""),
            "email": p.get("email", ""),
            "business_area": p.get("business_area", ""),
            "parking_type": p.get("parking_type", ""),
            "distance": p.get("distance", ""),
            "source": "高德地图(AMap)",
        })
    elif args.lat and args.lon:
        # 逆地理 + 周边
        cmd_reverse(args)
    else:
        error_exit("请提供 poi_id 或 --lat/--lon")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser():
    parser = argparse.ArgumentParser(
        prog="amap_client.py",
        description="高德地图 CLI 工具：地理编码、POI搜索、路线规划、距离测量",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "使用前请设置环境变量 AMAP_API_KEY\n"
            "注册: https://lbs.amap.com/\n\n"
            "示例:\n"
            "  amap_client.py search 北京天安门\n"
            "  amap_client.py reverse 39.9042 116.4074\n"
            "  amap_client.py poi 火锅 --city 成都\n"
            "  amap_client.py around 北京望京 --category restaurant\n"
            "  amap_client.py route 北京西站 --to 北京南站 --mode transit\n"
            "  amap_client.py distance 北京天安门 --to 北京故宫"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    # search
    p_search = sub.add_parser("search", help="地理编码：地址→坐标")
    p_search.add_argument("address", nargs="+", help="地址")
    p_search.add_argument("--city", help="所属城市")

    # reverse
    p_reverse = sub.add_parser("reverse", help="逆地理编码：坐标→地址")
    p_reverse.add_argument("lat", type=float, help="纬度")
    p_reverse.add_argument("lon", type=float, help="经度")
    p_reverse.add_argument("--radius", type=int, default=1000, help="搜索半径(米)")

    # poi
    p_poi = sub.add_parser("poi", help="关键词搜POI")
    p_poi.add_argument("keywords", nargs="+", help="关键词")
    p_poi.add_argument("--city", help="城市")
    p_poi.add_argument("--types", help="POI分类码")
    p_poi.add_argument("--lat", type=float, help="中心纬度")
    p_poi.add_argument("--lon", type=float, help="中心经度")
    p_poi.add_argument("--radius", type=int, default=1000, help="搜索半径(米)")
    p_poi.add_argument("--offset", type=int, default=10, help="每页条数")
    p_poi.add_argument("--page", type=int, default=1, help="页码")
    p_poi.add_argument("--extensions", choices=["base", "all"], default="base")

    # around
    p_around = sub.add_parser("around", help="周边搜索(语义分类)")
    p_around.add_argument("lat", nargs="?", type=float, help="中心纬度")
    p_around.add_argument("lon", nargs="?", type=float, help="中心经度")
    p_around.add_argument("--near", nargs="+", help="地址/地名（自动地理编码）")
    p_around.add_argument("--category", default="restaurant", help=f"分类: {', '.join(SEMANTIC_CATEGORIES.keys())}")
    p_around.add_argument("--keywords", nargs="+", help="附加关键词")
    p_around.add_argument("--radius", type=int, default=1000, help="搜索半径(米)")
    p_around.add_argument("--limit", type=int, default=10, help="返回条数")

    # near
    p_near = sub.add_parser("near", help="周边搜索(高德分类码)")
    p_near.add_argument("lat", nargs="?", type=float, help="中心纬度")
    p_near.add_argument("lon", nargs="?", type=float, help="中心经度")
    p_near.add_argument("--near", nargs="+", help="地址/地名（自动地理编码）")
    p_near.add_argument("--types", help="POI分类码(逗号分隔)")
    p_near.add_argument("--keywords", nargs="+", help="关键词")
    p_near.add_argument("--radius", type=int, default=1000, help="搜索半径(米)")
    p_near.add_argument("--limit", type=int, default=10, help="返回条数")

    # route
    p_route = sub.add_parser("route", help="路线规划")
    p_route.add_argument("origin", nargs="+", help="起点")
    p_route.add_argument("--to", nargs="+", required=True, help="终点")
    p_route.add_argument("--mode", default="driving", choices=["driving", "walking", "bicycling", "transit"], help="出行方式")
    p_route.add_argument("--strategy", type=int, default=None, choices=list(ROUTE_STRATEGIES.keys()), help="驾车策略")
    p_route.add_argument("--city", help="公交规划：起点城市")
    p_route.add_argument("--cityd", help="公交规划：终点城市")

    # distance
    p_dist = sub.add_parser("distance", help="距离测量")
    p_dist.add_argument("origin", nargs="+", help="起点")
    p_dist.add_argument("--to", dest="dest", nargs="+", required=True, help="终点")
    p_dist.add_argument("--type", default="driving", choices=["driving", "walking"], help="类型")

    # place
    p_place = sub.add_parser("place", help="地点详情")
    p_place.add_argument("poi_id", nargs="?", default=None, help="POI ID")
    p_place.add_argument("--lat", type=float, help="纬度")
    p_place.add_argument("--lon", type=float, help="经度")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    dispatch = {
        "search": cmd_search,
        "reverse": cmd_reverse,
        "poi": cmd_poi,
        "around": cmd_around,
        "near": cmd_near,
        "route": cmd_route,
        "distance": cmd_distance,
        "place": cmd_place,
    }

    handler = dispatch.get(args.command)
    if handler is None:
        error_exit(f"未知命令: {args.command}")
    handler(args)


if __name__ == "__main__":
    main()
