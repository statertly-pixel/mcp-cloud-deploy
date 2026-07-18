#!/usr/bin/env python3
"""
route_helper.py — 智能路线/地形/地况查询路由
自动判断用户意图 → 调用对应的高德地图 API

用法:
  python3 route_helper.py "从海口五指山路到美兰机场怎么走"
  python3 route_helper.py "北京天安门附近有什么好吃的"
  python3 route_helper.py "上海虹桥到浦东机场多远"
"""

import json
import os
import re
import subprocess
import sys

# Hermes 安装路径检测
_HERMES_HOME = os.environ.get(
    "HERMES_HOME",
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes")
    if sys.platform == "win32"
    else os.path.expanduser("~/.hermes"),
)

AMAP_SCRIPT = os.path.join(
    _HERMES_HOME,
    "skills",
    "productivity",
    "amap",
    "scripts",
    "amap_client.py",
)


def get_amap_key():
    """优先从环境变量取，否则从 .env 文件加载"""
    key = os.environ.get("AMAP_API_KEY", "")
    if key:
        return key
    env_path = os.path.join(_HERMES_HOME, ".env")
    if os.path.isfile(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line.startswith("AMAP_API_KEY="):
                    return line.split("=", 1)[1].strip().strip("\"'")
    return ""


def run_amap(args):
    """执行 amap_client.py 并返回 JSON"""
    key = get_amap_key()
    env = {**os.environ, "AMAP_API_KEY": key}
    cmd = [sys.executable, AMAP_SCRIPT] + args
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20, env=env)
        return json.loads(r.stdout) if r.stdout else {"error": r.stderr}
    except Exception as e:
        return {"error": str(e)}


def detect_intent(query):
    """解析用户自然语言，返回最佳命令和参数"""
    q = query.strip()

    # --- 路线规划 ---
    route_patterns = [
        r"(?:从|在)?(.+?)(?:到|去|至|→|->)(.+)怎(?:么走|坐车|去|到)",
        r"(?:从|在)?(.+?)(?:到|去|至|→|->)(.+)(?:路线|导航|开车|步行|骑行|公交|地铁)",
        r"(?:从|在)?(.+?)(?:到|去|至|→|->)(.+)",
        r"(.+)怎么(?:去|到|坐车到|开车到)(.+)",
    ]
    for p in route_patterns:
        m = re.search(p, q)
        if m:
            origin = m.group(1).strip()
            dest = m.group(2).strip().rstrip("?？")
            mode = "driving"
            if any(w in q for w in ["公交", "地铁", "坐车", "公共交通"]):
                mode = "transit"
            elif any(w in q for w in ["步行", "走路", "走去", "徒步"]):
                mode = "walking"
            elif any(w in q for w in ["骑行", "骑车", "自行车"]):
                mode = "bicycling"
            return "route", {"origin": origin, "dest": dest, "mode": mode}

    # --- 距离查询 ---
    if any(kw in q for kw in ["多远", "多少公里", "距离", "几公里"]):
        m = re.search(r"(?:从|在)?(.+?)(?:到|去|至|→|->)(.+)", q)
        if m:
            mode = "walking" if any(w in q for w in ["步行", "走路"]) else "driving"
            return "distance", {
                "origin": m.group(1).strip(),
                "dest": m.group(2).strip(),
                "type": mode,
            }

    # --- 周边搜索 ---
    near_patterns = [
        r"(.+?)附近(?:有什|有没|的)?(.+?)(?:吗|呢|？|$)",
        r"(.+?)(?:周围|周边|旁边)(?:有什|有没|的)?(.+?)(?:吗|呢|？|$)",
        r"附近(?:有什|有没|的)?(.+?)(?:吗|呢|？|$)",
    ]
    for p in near_patterns:
        m = re.search(p, q)
        if m:
            groups = m.groups()
            place = groups[0] if len(groups) > 0 else ""
            keyword = groups[1] if len(groups) > 1 else groups[0] if len(groups) == 1 else ""

            cat_map = {
                "吃": "restaurant", "饭": "restaurant", "餐": "restaurant",
                "火锅": "restaurant", "菜": "restaurant", "美食": "restaurant",
                "咖啡": "cafe", "茶": "cafe",
                "医院": "hospital", "诊所": "hospital", "药": "pharmacy",
                "药店": "pharmacy", "酒店": "hotel", "住": "hotel",
                "加油": "gas_station", "加油站": "gas_station",
                "停车": "parking", "停车场": "parking",
                "地铁": "metro", "地铁站": "metro",
                "公交": "bus_stop", "公交站": "bus_stop",
                "公园": "park", "银行": "bank", "学": "school",
                "超市": "supermarket", "购物": "mall",
                "景": "scenic", "景点": "scenic",
            }
            for kw, cat in cat_map.items():
                if kw in keyword or kw in place:
                    return "around", {"near": place, "category": cat}
            return "around", {"near": place, "category": "restaurant"}

    # --- 查地址/坐标 ---
    if any(kw in q for kw in ["坐标", "经纬度", "在哪里", "在哪", "定位", "地址"]):
        for prefix in ["查", "找", "问"]:
            if q.startswith(prefix):
                q = q[len(prefix):]
        for suffix in ["的坐标", "的经纬度", "在哪里", "在哪", "的位置"]:
            q = q.replace(suffix, "")
        q = q.strip().rstrip("?？")
        if q:
            return "search", {"address": q}

    # --- 逆地理编码 ---
    coord_pat = r"(\d+\.\d+)[,\s]+(\d+\.\d+)"
    m = re.search(coord_pat, q)
    if m:
        return "reverse", {"lat": m.group(1), "lon": m.group(2)}

    return None, {"query": q}


def format_result(result_type, data):
    """美化输出结果"""
    if not data or "error" in data:
        return f"查询失败: {data.get('error', '未知错误')}"

    if result_type == "search":
        lat, lon = data.get("lat"), data.get("lon")
        addr = data.get("formatted_address", "")
        level = data.get("level", "")
        ac = data.get("address_component", {})
        return (
            f"📍 {addr}\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"🌐 坐标: {lat}, {lon}\n"
            f"📌 精度: {level}\n"
            f"🏙 省市: {ac.get('province', '')} {ac.get('city', '')} {ac.get('district', '')}\n"
            f"📮 邮编: {ac.get('postcode', '未提供')}"
        )

    if result_type == "reverse":
        addr = data.get("formatted_address", "")
        ac = data.get("address_component", {})
        pois = data.get("nearby_pois", [])[:5]
        roads = data.get("nearby_roads", [])[:3]
        lines = [f"📍 {addr}", f"━━━━━━━━━━━━━━━━━━"]
        if ac.get("province"):
            lines.append(f"🏙 {ac.get('province')} {ac.get('city')} {ac.get('district')}")
            lines.append(f"🏘 {ac.get('street') or ''} {ac.get('number') or ''}".strip())
        if ac.get("postcode"):
            lines.append(f"📮 邮编: {ac.get('postcode')}")
        if roads:
            lines.append(f"\n🛣 附近道路: {'、'.join(r['name'] for r in roads)}")
        if pois:
            lines.append(f"\n🏪 附近POI:")
            for p in pois:
                lines.append(f"  · {p['name']} ({p['distance']}米)")
        return "\n".join(lines)

    if result_type == "route":
        routes = data.get("routes", [])
        if not routes:
            return "未找到路线"
        r = routes[0]
        lines = [
            f"🗺️ 从 {data['origin']}",
            f"   到 {data['destination']}",
            f"━━━━━━━━━━━━━━━━━━",
            f"📏 距离: {r['distance']}",
            f"⏱ 预计: {r['duration']}",
        ]
        if "traffic_lights" in r:
            lines.append(f"🚦 红灯: {r['traffic_lights']}个")
        if "tolls" in r and r["tolls"] != "0":
            lines.append(f"💰 过路费: {r['tolls']}元")
        lines.append(f"\n📋 路线 ({r['step_count']}步):")
        for i, step in enumerate(r.get("steps", []), 1):
            road = f" ({step['road']})" if step.get("road") else ""
            lines.append(f"  {i}. {step['instruction']}{road}")
        return "\n".join(lines)

    if result_type == "distance":
        return (
            f"📏 距离测算\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"从: {data['origin']}\n"
            f"到: {data['destination']}\n"
            f"📐 距离: {data['distance']}\n"
            f"⏱ 预计: {data['duration']}"
        )

    if result_type == "around":
        pois = data.get("results", [])
        if not pois:
            return f"在 {data.get('center', '指定位置')} 附近未找到相关地点"
        lines = [
            f"📍 {data.get('center', '')} 附近 {data.get('radius', 1000)}米内的{data.get('category', '地点')}：",
            f"━━━━━━━━━━━━━━━━━━",
        ]
        for i, p in enumerate(pois[:10], 1):
            tel = f" | 📞{p['tel']}" if p.get("tel") else ""
            lines.append(f"  {i}. {p['name']} — {p['distance']}米{tel}")
        return "\n".join(lines)

    return json.dumps(data, ensure_ascii=False, indent=2)


def main():
    if len(sys.argv) < 2:
        print("用法: python3 route_helper.py \"你的查询\"")
        print("示例:")
        print('  route_helper.py "从海口五指山路到美兰机场怎么走"')
        print('  route_helper.py "北京天安门附近有什么好吃的"')
        sys.exit(1)

    query = " ".join(sys.argv[1:])
    print(f"🔍 分析: {query}", file=sys.stderr)
    print(file=sys.stderr)

    intent_type, params = detect_intent(query)

    if intent_type is None:
        print("❓ 无法识别查询意图，请尝试:\n")
        print('  "从A到B怎么走" — 路线规划')
        print('  "A到B多远" — 距离测算')
        print('  "A附近有什么" — 周边搜索')
        print('  "A的坐标" — 地理编码')
        sys.exit(1)

    print(f"🧠 识别为: {intent_type}", file=sys.stderr)
    print(file=sys.stderr)

    if intent_type == "route":
        result = run_amap(["route", params["origin"], "--to", params["dest"], "--mode", params["mode"]])
    elif intent_type == "distance":
        result = run_amap(["distance", params["origin"], "--to", params["dest"], "--type", params["type"]])
    elif intent_type == "search":
        result = run_amap(["search", params["address"]])
    elif intent_type == "reverse":
        result = run_amap(["reverse", params["lat"], params["lon"]])
    elif intent_type == "around":
        result = run_amap(["around", "--near", params["near"], "--category", params["category"]])
    else:
        result = {"error": f"未知意图: {intent_type}"}

    print(format_result(intent_type, result))


if __name__ == "__main__":
    main()
