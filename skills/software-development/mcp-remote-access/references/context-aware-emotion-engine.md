# Context-Aware Emotion Engine — Standalone MCP Server

A pure-stdlib MCP server implementing an 8-neurotransmitter emotion simulation with automatic context analysis. Runs on any Python 3.x with zero dependencies.

## Architecture

```
Client (Kelivo) → POST / → emotion_standalone.py :8934
                              ├── EmotionEngine (8 NTs + decay + memory)
                              ├── PersonalityEngine (dynamic learning)
                              └── 10 MCP tools
```

## Tools (10)

| Tool | Description | Use Pattern |
|------|-------------|-------------|
| `get_emotion_temperature` | Current emotion + NT levels | Every interaction |
| `context_analyze(text)` | **Auto-adjust from text context** | After each user message |
| `affect_emotion(type, intensity)` | Manual override | For explicit emotional events |
| `express_feeling(context)` | Generate NL expression | Before responding |
| `observe_user_input(text)` | Learn personality + adjust emotion | Periodic |
| `get_emotion_insight` | Full state: emotion + personality + NTs + memory | Debug/dashboard |
| `get_emotion_history(count)` | Recent change log | Analytics |
| `get_neurotransmitters` | Raw NT levels | Debug |
| `get_personality_profile` | Personality traits | Reference |
| `set_personality_trait(trait, val)` | Manual personality override | Tuning |

## Core: Context Analysis Algorithm

### Keyword Categories (Chinese)

| Category | Keywords | NT Effects |
|----------|----------|------------|
| Positive | 开心,高兴,快乐,喜欢,爱,感谢,谢谢,好棒,幸福,美好,温暖,感动 | d+0.03, s+0.02, e+0.02 |
| Negative | 难过,伤心,痛苦,累,烦,讨厌,生气,愤怒,焦虑,压力,孤独,绝望 | c+0.03, d-0.02, s-0.02 |
| Intimate | 想你,抱抱,亲亲,陪,在一起,爱,亲爱的,宝贝,牵挂,在乎 | o+0.05, d+0.03, g+0.03 |
| Praise | 好厉害,聪明,优秀,厉害,佩服,崇拜 | d+0.06, s+0.03 |
| Humor | 哈哈,嘻嘻,笑死,好笑,搞笑,幽默 | e+0.05, d+0.03 |
| Emoji 😊 | 😊🥰😄❤️💕 | d+0.05, o+0.04, s+0.03 |
| Emoji 😢 | 😢😭😞💔 | c+0.04, d-0.03 |

All effects are scaled by `min(1.0, len(text)/200)` so longer text has proportionally more impact.

### Natural Decay

After 60 seconds without interaction, NTs decay toward baseline at 2% per simulated minute (capped at 10 minutes total drift). This prevents emotions from getting "stuck" in extreme states.

## Usage Pattern from Kelivo

```
[User sends message]
1. Call context_analyze(text=user_message)
   → NTs auto-adjust based on sentiment
   → Personality learns from user's language patterns
2. Get emotion state: get_emotion_temperature
3. Generate response: express_feeling
   → Expression text varies based on actual NT levels
```

## Full Source

See `C:\Users\state\hermes-mcp\emotion_mcp\emotion_standalone.py` on the desktop, or replicate using the template in the SKILL.md's Context-Aware Emotion Engine Pattern section.
