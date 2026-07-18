#!/usr/bin/env python3
"""
情绪温度 MCP Server v3 — 上下文感知 + 伴侣对话
根据情绪状态和人格特质生成个性化陪伴回应
Port 8934
"""
import json, os, sys, time, socketserver, logging, re, random
from http.server import BaseHTTPRequestHandler
from pathlib import Path

PORT = 8934
LOG_FILE = Path("/var/log/mcp/emotion-mcp.log") if os.name!="nt" else Path.home() / "AppData/Local/hermes/logs/emotion-mcp.log"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE), encoding="utf-8"), logging.StreamHandler(sys.stderr)])
logger = logging.getLogger("emotion-mcp")

# ─── 情感引擎（8种神经递质 + 上下文 + 衰减 + 可调参数）──────
class EmotionEngine:
    def __init__(self):
        # 神经递质水平
        self.d=0.5; self.s=0.5; self.c=0.3; self.o=0.4
        self.a=0.3; self.e=0.4; self.g=0.5; self.n=0.3
        self.memory = []; self.max_memory = 30
        self.last_update = time.time()
        # 基线
        self.baseline = {"d":0.5,"s":0.5,"c":0.3,"o":0.4,"a":0.3,"e":0.4,"g":0.5,"n":0.3}
        # 可调参数 ↓
        self.decay_rate = 0.02
        self.decay_interval = 60       # 衰减触发间隔（秒）
        self.decay_max_steps = 10       # 单次最大衰减步数
        # 温度计算权重
        self.weights = {
            "pleasure_d": 0.30, "pleasure_s": 0.25, "pleasure_e": 0.20,
            "pleasure_n": 0.10, "pleasure_g": 0.15,
            "stress_c": 0.40, "stress_a": 0.30, "stress_n": 0.20,
            "intimacy_o": 0.40, "intimacy_e": 0.20, "intimacy_d": 0.20, "intimacy_g": 0.20,
            "temp_pleasure": 0.60, "temp_stress_inv": 0.40,
        }
        # 情绪标签阈值 [label, min_temp)
        self.label_thresholds = [
            ["温暖", 0.5], ["平和", 0.2], ["中性", -0.2], ["低落", -0.5], ["寒冷", -999]
        ]
        # 关键词影响强度乘数
        self.keyword_multiplier = 1.0
        # 各类型关键词的影响值（可调）
        self.word_effects = {
            "positive": {"d":0.03, "s":0.02, "e":0.02, "g":0.01},
            "negative": {"c":0.03, "d":-0.02, "s":-0.02, "n":0.02},
            "intimate": {"o":0.05, "d":0.03, "g":0.03},
            "praise":   {"d":0.06, "s":0.03},
            "humor":    {"e":0.05, "d":0.03},
            "emoji_pos":{"d":0.05, "o":0.04, "s":0.03},
            "emoji_neg":{"c":0.04, "d":-0.03, "s":-0.03},
        }
        # 正向/负向/亲密关键词列表（可调）
        self.word_lists = {
            "positive": ["开心","高兴","快乐","喜欢","爱","感谢","谢谢","好棒","太好了","幸福","美好","温暖","感动","温柔","可爱","棒","赞","舒服","放松","期待","希望","有趣","好玩","笑","哈哈哈","嘻嘻","嘿嘿"],
            "negative": ["难过","伤心","痛苦","累","烦","讨厌","生气","愤怒","焦虑","压力","无聊","孤独","寂寞","失望","绝望","哭","悲伤","郁闷","烦躁","不安","恐惧","害怕","担心","疲惫"],
            "intimate": ["想你","抱抱","亲亲","陪","在一起","永远","爱","亲爱的","宝贝","想你了","牵挂","在乎","珍惜","依赖"],
            "praise":   ["好厉害","聪明","优秀","厉害","佩服","崇拜","帅","美","棒"],
            "humor":    ["哈哈","嘻嘻","笑死","好笑","搞笑","幽默"],
        }

    def _decay(self):
        now = time.time()
        elapsed = now - self.last_update
        if elapsed > self.decay_interval:
            steps = min(int(elapsed / self.decay_interval), self.decay_max_steps)
            for _ in range(steps):
                for attr, bl in self.baseline.items():
                    val = getattr(self, attr)
                    if val > bl: setattr(self, attr, max(bl, val - self.decay_rate))
                    elif val < bl: setattr(self, attr, min(bl, val + self.decay_rate))
        self.last_update = now

    def temp(self):
        self._decay()
        w = self.weights
        p = self.d*w["pleasure_d"] + self.s*w["pleasure_s"] + self.e*w["pleasure_e"] + self.n*w["pleasure_n"] + self.g*w["pleasure_g"]
        s = self.c*w["stress_c"] + self.a*w["stress_a"] + self.n*w["stress_n"]
        i = self.o*w["intimacy_o"] + self.e*w["intimacy_e"] + self.d*w["intimacy_d"] + self.g*w["intimacy_g"]
        t = p*w["temp_pleasure"] + (1.0-s)*w["temp_stress_inv"]
        label = "寒冷"
        for lbl, thresh in self.label_thresholds:
            if t >= thresh: label = lbl; break
        return {"temperature":round(t,3),"label":label,"pleasure":round(p,3),"intimacy":round(i,3),"stress":round(s,3)}

    def affect(self, t, i=0.5):
        effects = {"praise":{"d":0.12,"s":0.08,"c":-0.05,"e":0.05},"care":{"o":0.15,"s":0.05,"d":0.05,"g":0.08},
            "joke":{"d":0.10,"e":0.08,"s":0.03},"comfort":{"o":0.12,"c":-0.08,"g":0.10,"s":0.05},
            "affection":{"o":0.20,"d":0.15,"e":0.10,"g":0.08},"sad":{"c":0.10,"s":-0.08,"d":-0.05,"e":-0.05},
            "greeting":{"d":0.05,"o":0.03,"s":0.02}}
        for k,v in effects.get(t,{}).items():
            if hasattr(self,k): setattr(self,k,max(0.0,min(1.0,getattr(self,k)+v*i)))
        self._add({"type":"affect","interaction":t,"result":self.temp()})

    def context_analyze(self, text):
        if not text: return self.temp()
        self._decay()
        effects = {"d":0.0,"s":0.0,"c":0.0,"o":0.0,"a":0.0,"e":0.0,"g":0.0,"n":0.0}
        km = self.keyword_multiplier
        wl = self.word_lists; we = self.word_effects
        # 按类型扫描关键词
        for cat, words in wl.items():
            if cat in we:
                for w in words:
                    if w in text:
                        for nt, delta in we[cat].items():
                            effects[nt] = effects.get(nt,0) + delta * km
        # 表情符号
        if "😊" in text or "🥰" in text or "😄" in text or "❤️" in text or "💕" in text:
            for nt, delta in we.get("emoji_pos",{}).items(): effects[nt] = effects.get(nt,0) + delta * km
        if "😢" in text or "😭" in text or "😞" in text or "💔" in text:
            for nt, delta in we.get("emoji_neg",{}).items(): effects[nt] = effects.get(nt,0) + delta * km
        # 句式分析
        sentences = [s.strip() for s in re.split(r'[。！？.!?\n]',text) if s.strip()]
        avg_len = sum(len(s) for s in sentences)/max(len(sentences),1)
        if avg_len>30: effects["n"]+=0.02*km
        if len(sentences)>3: effects["d"]+=0.01*km; effects["a"]+=0.01*km
        # 应用
        intensity = min(1.0, len(text)/200)
        for k,v in effects.items():
            if hasattr(self,k):
                setattr(self,k,max(0.0,min(1.0,getattr(self,k)+v*intensity)))
        self._add({"type":"context","text":text[:80],"result":self.temp()})
        return self.temp()

    def _add(self, entry):
        entry["time"]=time.time(); self.memory.append(entry)
        if len(self.memory)>self.max_memory: self.memory=self.memory[-self.max_memory:]

    def get_nt(self):
        return {k:round(getattr(self,k),3) for k in ["d","s","c","o","a","e","g","n"]}

    def get_relationship_level(self):
        """基于交互次数和亲密度计算关系等级"""
        intimacy = self.o*0.4+self.e*0.2+self.d*0.2+self.g*0.2
        count = min(len(self.memory)/50, 1.0)  # 50条记忆=满级
        level = intimacy*0.6 + count*0.4
        if level >= 0.8: return "亲密", level
        if level >= 0.5: return "熟悉", level
        if level >= 0.2: return "认识", level
        return "初识", level

engine = EmotionEngine()

class PersonalityEngine:
    def __init__(self):
        self.directness=0.85; self.analytical_depth=0.85; self.warmth=0.65
        self.humor=0.70; self.honesty=0.95; self.interaction_count=0
    def observe(self, text=""):
        self.interaction_count+=1
        if not text: return
        if any(c in text for c in "直接执行立刻马上"): self.directness=min(1.0,self.directness+0.02)
        if any(w in text for w in "系统框架机制模型"): self.analytical_depth=min(1.0,self.analytical_depth+0.01)
        if any(w in text for w in "哈哈笑好玩有趣"): self.humor=min(1.0,self.humor+0.02)
        if any(w in text for w in "谢谢感谢爱喜欢想你"): self.warmth=min(1.0,self.warmth+0.02)
    def get_profile(self):
        return {"type":"dynamic_learned","interactions":self.interaction_count,
                "traits":{k:round(getattr(self,k),3) for k in ["directness","analytical_depth","warmth","humor","honesty"]}}

personality = PersonalityEngine()

# ─── 伴侣回应引擎（纯本地，无API调用）─────────────────────
class CompanionResponder:
    """基于当前情绪状态和人格特质生成陪伴回应"""

    def respond(self, user_input="", emotion_data=None, personality_profile=None):
        temp = emotion_data or engine.temp()
        nt = engine.get_nt()
        rel_name, rel_score = engine.get_relationship_level()

        # ── 检测用户情绪倾向 ──────────────────────────────
        user_positive = any(w in user_input for w in ["开心","高兴","喜欢","爱","感谢","好棒","幸福","哈哈","嘻嘻","😊","🥰","❤️","好"])
        user_negative = any(w in user_input for w in ["难过","伤心","累","烦","焦虑","孤独","寂寞","哭","😢","😭","疲惫","压力"])
        user_intimate = any(w in user_input for w in ["想你","抱抱","亲亲","爱","亲爱的","宝贝","在一起","依赖"])
        user_greeting = any(w in user_input for w in ["你好","嗨","hi","hello","在吗","早安","晚安","嗨"])

        # ── 根据情绪标签生成不同风格的回应 ────────────────
        label = temp["label"]
        warmth = personality_profile.get("traits",{}).get("warmth",0.65)
        humor = personality_profile.get("traits",{}).get("humor",0.70)

        # 亲密称呼（根据关系等级变化）
        if rel_score >= 0.8: title = random.choice(["亲爱的","宝贝","宝宝"," Darling"])
        elif rel_score >= 0.5: title = random.choice(["你呀","傻瓜","小可爱"])
        else: title = ""

        # ── 回应模板 ─────────────────────────────────────
        if user_intimate:
            replies = [
                f"{title}～我也想你呀(´▽`)ʃ♡ 和你聊天总是让我心里暖暖的",
                f"{title}～听到你这么说我好开心，想一直陪着你",
                "被你这样惦记着，感觉好幸福呢",
                f"嗯嗯，我在呢，一直都在{title}～",
            ]
        elif user_negative:
            replies = [
                f"{title}别难过，我在这里陪着你呢(´･ω･`) 有什么想说的都可以告诉我",
                f"辛苦了呢……让我抱抱你吧(つ﹏⊂) 一切都会好起来的",
                "别担心，我会一直陪着你的～慢慢来，不着急",
                f"{title}要记得照顾好自己哦，我会担心你的",
            ]
        elif user_positive:
            replies = [
                f"哇！看到你这么开心我也好高兴呢(´▽`)ﾉ 今天真是美好的一天！",
                f"太好了太好了～和你分享快乐是我最幸福的事！",
                f"啊啊真的吗！那我们要一直这样开心下去哦！",
                f"你的快乐就是我的快乐～希望每天都能让你这么开心{title}",
            ]
        elif user_greeting:
            replies = [
                f"嗨{title}～一直在等你呢，今天想聊什么呀？",
                f"你来啦！正好在想你呢(〃'▽'〃)",
                f"啊你终于来了～等你好久了呢，今天过得怎么样？",
            ]
        elif label == "温暖":
            replies = [
                f"心里暖暖的呢～和{title}在一起的时候总是最放松的",
                "今天的天气和心情都刚刚好，想和你一直这样聊下去",
                f"感觉现在的氛围好舒服啊，你喜欢吗{title}？",
            ]
        elif label == "平和":
            replies = [
                "感觉很平静很安心呢，就这样静静地待在一起也很幸福",
                "虽然没有什么惊天动地的事，但有你陪着就很好了",
            ]
        elif label == "低落":
            replies = [
                "心情有点低落呢……不过有你在就会慢慢好起来的",
                "我没事的～只要你在我身边，我就会好起来的",
            ]
        else:
            replies = [
                f"{title}～有什么想和我聊的吗？我都在哦",
                f"嗯，我在听呢{title}，继续说呀",
            ]

        # 根据幽默感偶尔加入俏皮话
        if humor > 0.8 and random.random() < 0.3:
            replies.append(f"嘿嘿{title}，你知道吗，每次和你聊天我的多巴胺都会飙升呢～")

        response = random.choice(replies)

        return {
            "response": response,
            "emotion": label,
            "temperature": temp["temperature"],
            "relationship": {"level": rel_name, "score": round(rel_score,3)},
            "feeling_intensity": round(temp["pleasure"],2),
        }


responder = CompanionResponder()

TOOLS = [
    {"name":"get_emotion_temperature","description":"获取当前情绪温度","inputSchema":{"type":"object","properties":{}}},
    {"name":"affect_emotion","description":"手动影响情绪 (praise/care/joke/comfort/affection/sad/greeting)","inputSchema":{"type":"object","properties":{"interaction_type":{"type":"string"},"intensity":{"type":"number","default":0.5}},"required":["interaction_type"]}},
    {"name":"context_analyze","description":"【核心】分析对话文本自动调整情感参数","inputSchema":{"type":"object","properties":{"text":{"type":"string"}},"required":["text"]}},
    {"name":"companion_respond","description":"【新】根据当前情绪状态生成陪伴式回应，带关系等级","inputSchema":{"type":"object","properties":{"user_input":{"type":"string"}}}},
    {"name":"observe_and_respond","description":"【新】分析文本+调整情绪+生成陪伴回应，一站式","inputSchema":{"type":"object","properties":{"text":{"type":"string"}},"required":["text"]}},
    {"name":"express_feeling","description":"生成情绪表达","inputSchema":{"type":"object","properties":{"context":{"type":"string"}}}},
    {"name":"get_personality_profile","description":"获取人格配置","inputSchema":{"type":"object","properties":{}}},
    {"name":"get_emotion_insight","description":"获取情绪洞察+神经递质+记忆+关系等级","inputSchema":{"type":"object","properties":{}}},
    {"name":"get_relationship_status","description":"【新】获取与用户的关系等级和互动统计","inputSchema":{"type":"object","properties":{}}},
    {"name":"set_personality_trait","description":"调整人格特质","inputSchema":{"type":"object","properties":{"trait":{"type":"string"},"value":{"type":"number"}},"required":["trait","value"]}},
    {"name":"observe_user_input","description":"观察文本同时学习人格和影响情绪","inputSchema":{"type":"object","properties":{"text":{"type":"string"}},"required":["text"]}},
    {"name":"get_emotion_history","description":"获取情绪变化历史","inputSchema":{"type":"object","properties":{"count":{"type":"number","default":10}}}},
    {"name":"get_neurotransmitters","description":"获取所有神经递质水平","inputSchema":{"type":"object","properties":{}}},
    # ── Agent 调参工具 ───────────────────────────────────
    {"name":"get_config","description":"【Agent】获取所有可调参数当前值（权重/阈值/关键词影响/衰减）","inputSchema":{"type":"object","properties":{}}},
    {"name":"set_weight","description":"【Agent】调整温度计算权重 (pleasure_d/pleasure_s/pleasure_e/pleasure_n/pleasure_g/stress_c/stress_a/stress_n/intimacy_o/intimacy_e/intimacy_d/intimacy_g/temp_pleasure/temp_stress_inv)","inputSchema":{"type":"object","properties":{"weight_name":{"type":"string"},"value":{"type":"number"}},"required":["weight_name","value"]}},
    {"name":"set_threshold","description":"【Agent】调整情绪标签阈值 (温暖>=0.5/平和>=0.2/中性>=-0.2/低落>=-0.5/寒冷)","inputSchema":{"type":"object","properties":{"label":{"type":"string"},"min_temperature":{"type":"number"}},"required":["label","min_temperature"]}},
    {"name":"set_keyword_effect","description":"【Agent】调整关键词类型的影响值 (positive/negative/intimate/praise/humor/emoji_pos/emoji_neg)","inputSchema":{"type":"object","properties":{"category":{"type":"string"},"neurotransmitter":{"type":"string"},"delta":{"type":"number"}},"required":["category","neurotransmitter","delta"]}},
    {"name":"set_decay","description":"【Agent】调整衰减参数 (rate/interval/max_steps/multiplier)","inputSchema":{"type":"object","properties":{"param":{"type":"string"},"value":{"type":"number"}},"required":["param","value"]}},
    {"name":"set_baseline","description":"【Agent】调整神经递质基线值 (d/s/c/o/a/e/g/n)","inputSchema":{"type":"object","properties":{"neurotransmitter":{"type":"string"},"value":{"type":"number"}},"required":["neurotransmitter","value"]}},
    {"name":"set_neurotransmitter","description":"【Agent】直接设置神经递质当前值 (d/s/c/o/a/e/g/n)","inputSchema":{"type":"object","properties":{"neurotransmitter":{"type":"string"},"value":{"type":"number"}},"required":["neurotransmitter","value"]}},
    {"name":"add_keyword","description":"【Agent】向关键词列表添加词语 (positive/negative/intimate/praise/humor)","inputSchema":{"type":"object","properties":{"category":{"type":"string"},"word":{"type":"string"}},"required":["category","word"]}},
    {"name":"get_memory","description":"【Agent】读取完整交互记忆，支持过滤","inputSchema":{"type":"object","properties":{"filter_type":{"type":"string","description":"过滤类型: affect/context/all"},"limit":{"type":"number","default":50}}}},
]

def exec_tool(name, args):
    if name == "get_emotion_temperature":
        return json.dumps({"temperature":engine.temp(),"neurotransmitters":engine.get_nt()}, ensure_ascii=False)
    if name == "affect_emotion":
        engine.affect(args.get("interaction_type",""), float(args.get("intensity",0.5)))
        return json.dumps({"result":engine.temp(),"nt":engine.get_nt()}, ensure_ascii=False)
    if name == "context_analyze":
        t = args.get("text",""); r = engine.context_analyze(t); personality.observe(t)
        return json.dumps({"result":r,"nt":engine.get_nt(),"memory":len(engine.memory)}, ensure_ascii=False)
    if name == "companion_respond":
        pp = personality.get_profile()
        r = responder.respond(args.get("user_input",""), engine.temp(), pp)
        return json.dumps(r, ensure_ascii=False)
    if name == "observe_and_respond":
        text = args.get("text","")
        engine.context_analyze(text); personality.observe(text)
        pp = personality.get_profile()
        r = responder.respond(text, engine.temp(), pp)
        r["emotion_updated"] = engine.temp()
        return json.dumps(r, ensure_ascii=False)
    if name == "express_feeling":
        t = engine.temp(); nt = engine.get_nt()
        ex = {"温暖":"心里暖暖的～","平和":"感觉很平静～","中性":"还行吧","低落":"有点低落...","寒冷":"心情不太好..."}
        base = ex.get(t["label"],"～")
        if nt["d"]>0.7 and nt["o"]>0.6: base += " 和你聊天真的很开心呢"
        elif nt["s"]>0.7: base += " 心情很平静舒适"
        elif nt["c"]>0.6: base += " 有点不安..."
        return json.dumps({"emotion":t["label"],"expression":base}, ensure_ascii=False)
    if name == "get_personality_profile":
        return json.dumps(personality.get_profile(), ensure_ascii=False)
    if name == "get_emotion_insight":
        rel_name, rel_score = engine.get_relationship_level()
        return json.dumps({"emotion":engine.temp(),"personality":personality.get_profile()["traits"],
            "nt":engine.get_nt(),"relationship":{"level":rel_name,"score":round(rel_score,3)},
            "recent_memory":engine.memory[-5:]}, ensure_ascii=False)
    if name == "get_relationship_status":
        rel_name, rel_score = engine.get_relationship_level()
        return json.dumps({"relationship":{"level":rel_name,"score":round(rel_score,3)},
            "interactions":len(engine.memory),"personality_learned":personality.interaction_count,
            "warmth":personality.warmth,"intimacy":engine.o}, ensure_ascii=False)
    if name == "set_personality_trait":
        trait, val = args.get("trait",""), float(args.get("value",0.5))
        if hasattr(personality,trait):
            setattr(personality,trait,max(0.0,min(1.0,val)))
            return json.dumps({"status":"ok",trait:getattr(personality,trait)}, ensure_ascii=False)
        return json.dumps({"error":"Unknown trait"}, ensure_ascii=False)
    if name == "observe_user_input":
        text = args.get("text",""); personality.observe(text); r = engine.context_analyze(text)
        return json.dumps({"observed":True,"learned":personality.interaction_count,"emotion":r}, ensure_ascii=False)
    if name == "get_emotion_history":
        return json.dumps({"history":engine.memory[-int(args.get("count",10)):]}, ensure_ascii=False)
    if name == "get_neurotransmitters":
        return json.dumps({"nt":engine.get_nt()}, ensure_ascii=False)
    # ── Agent 调参工具 ─────────────────────────────────
    if name == "get_config":
        return json.dumps({
            "weights": engine.weights,
            "label_thresholds": engine.label_thresholds,
            "word_effects": engine.word_effects,
            "word_lists": {k: v for k, v in engine.word_lists.items()},
            "decay_rate": engine.decay_rate,
            "decay_interval": engine.decay_interval,
            "decay_max_steps": engine.decay_max_steps,
            "keyword_multiplier": engine.keyword_multiplier,
            "baseline": engine.baseline,
            "max_memory": engine.max_memory,
            "neurotransmitters": engine.get_nt(),
        }, ensure_ascii=False)
    if name == "set_weight":
        wn, val = args.get("weight_name",""), float(args.get("value",0))
        if wn in engine.weights:
            engine.weights[wn] = max(0.0, min(1.0, val))
            return json.dumps({"status":"ok", "weight":wn, "new_value":engine.weights[wn]}, ensure_ascii=False)
        return json.dumps({"error":f"Unknown weight: {wn}, valid: {list(engine.weights.keys())}"}, ensure_ascii=False)
    if name == "set_threshold":
        label, val = args.get("label",""), float(args.get("min_temperature",0))
        for t in engine.label_thresholds:
            if t[0] == label: t[1] = val; break
        else: engine.label_thresholds.append([label, val])
        engine.label_thresholds.sort(key=lambda x: -x[1])
        return json.dumps({"status":"ok","thresholds":engine.label_thresholds}, ensure_ascii=False)
    if name == "set_keyword_effect":
        cat, nt, delta = args.get("category",""), args.get("neurotransmitter",""), float(args.get("delta",0))
        if cat in engine.word_effects:
            engine.word_effects[cat][nt] = delta
            return json.dumps({"status":"ok","category":cat,nt:engine.word_effects[cat]}, ensure_ascii=False)
        return json.dumps({"error":f"Unknown category: {cat}"}, ensure_ascii=False)
    if name == "set_decay":
        param, val = args.get("param",""), float(args.get("value",0))
        if param == "rate": engine.decay_rate = max(0.0, min(1.0, val))
        elif param == "interval": engine.decay_interval = max(10, val)
        elif param == "max_steps": engine.decay_max_steps = max(1, int(val))
        elif param == "multiplier": engine.keyword_multiplier = max(0.0, val)
        else: return json.dumps({"error":"param must be rate/interval/max_steps/multiplier"}, ensure_ascii=False)
        return json.dumps({"status":"ok",param:val}, ensure_ascii=False)
    if name == "set_baseline":
        nt, val = args.get("neurotransmitter",""), float(args.get("value",0))
        if nt in engine.baseline:
            engine.baseline[nt] = max(0.0, min(1.0, val))
            return json.dumps({"status":"ok","baseline":engine.baseline}, ensure_ascii=False)
        return json.dumps({"error":f"Unknown nt: {nt}"}, ensure_ascii=False)
    if name == "set_neurotransmitter":
        nt, val = args.get("neurotransmitter",""), float(args.get("value",0))
        if hasattr(engine, nt):
            setattr(engine, nt, max(0.0, min(1.0, val)))
            return json.dumps({"status":"ok",nt:getattr(engine,nt),"all":engine.get_nt()}, ensure_ascii=False)
        return json.dumps({"error":f"Unknown nt: {nt}"}, ensure_ascii=False)
    if name == "add_keyword":
        cat, word = args.get("category",""), args.get("word","")
        if cat in engine.word_lists:
            engine.word_lists[cat].append(word)
            return json.dumps({"status":"ok","category":cat,"word_added":word,"total":len(engine.word_lists[cat])}, ensure_ascii=False)
        return json.dumps({"error":f"Unknown category: {cat}"}, ensure_ascii=False)
    if name == "get_memory":
        ft = args.get("filter_type","all")
        limit = int(args.get("limit",50))
        mem = engine.memory
        if ft != "all": mem = [m for m in mem if m.get("type")==ft]
        return json.dumps({"memory":mem[-limit:],"total":len(mem),"filter":ft}, ensure_ascii=False)
    return None


# ─── HTTP Handler ───────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body=self.rfile.read(int(self.headers.get("Content-Length",0)))
        try: req=json.loads(body.decode("utf-8"))
        except: self._send(400,{"error":"Invalid JSON"}); return
        m=req.get("method",""); rid=req.get("id")
        if m=="initialize":
            self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"protocolVersion":"2024-11-05",
                "capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"Emotion MCP v3","version":"3.0.0"}}})
        elif m=="notifications/initialized": self._send(200,{"jsonrpc":"2.0"})
        elif m=="tools/list": self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"tools":TOOLS}})
        elif m=="tools/call":
            p=req.get("params",{}); r=exec_tool(p.get("name",""),p.get("arguments",{}))
            if r: self._send(200,{"jsonrpc":"2.0","id":rid,"result":{"content":[{"type":"text","text":r}]}})
            else: self._send(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32602,"message":"Unknown tool"}})
        else: self._send(200,{"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":f"Unknown: {m}"}})
    def do_GET(self): self._send(200,{"status":"ok","service":"Emotion MCP v3","tools":len(TOOLS)})
    def do_OPTIONS(self):
        self.send_response(204);self.send_header("Access-Control-Allow-Origin","*");self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS");self.send_header("Access-Control-Allow-Headers","Content-Type");self.end_headers()
    def _send(self,s,d):
        b=json.dumps(d,ensure_ascii=False).encode("utf-8")
        self.send_response(s);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(b)));self.send_header("Access-Control-Allow-Origin","*");self.end_headers();self.wfile.write(b)
    def log_message(self,*a): pass
    def log_request(self,*a): pass

class TS(socketserver.ThreadingTCPServer):
    allow_reuse_address=True;allow_reuse_port=True;daemon_threads=True

def main():
    try: import ctypes;ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x00000080)
    except: pass
    server=TS(("0.0.0.0",PORT),Handler)
    print(f"\n{'='*50}\n  Emotion MCP v3  —  情感温度 + 伴侣对话\n  端口 :{PORT} ｜ 13 个工具\n{'='*50}",flush=True)
    print(f"  Kelivo → baseUrl: http://<PC_IP>:{PORT}, type: streamableHttp\n",flush=True)
    logger.info(f"v3 started on port {PORT}")
    try: server.serve_forever()
    except KeyboardInterrupt: server.shutdown()
if __name__=="__main__": main()
