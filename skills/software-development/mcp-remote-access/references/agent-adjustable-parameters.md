# Agent-Adjustable MCP Server Parameters

Design pattern for MCP servers whose behavior (weights, thresholds, keyword effects, decay rates) can be read and modified at runtime by the remote agent — enabling self-tuning without server restart.

## When to Use

- Emotion/personality engines that need sensitivity calibration per user
- Recommendation or scoring systems where the agent should tune the curve
- Any MCP server where "one size fits all" defaults are wrong for a specific user
- The remote agent (Kelivo) reads the user's conversation context and adjusts server behavior accordingly

## Architecture

```
Agent (Kelivo)                          MCP Server
      │                                      │
      ├── get_config() ──────────────────────►│
      │◄── {weights, thresholds, effects...}  │
      │                                      │
      │── set_weight("temp_pleasure", 0.8)──►│
      │◄── {status:ok, new_value:0.8}         │
      │                                      │
      │── set_threshold("温暖", 0.3) ────────►│
      │◄── {status:ok, thresholds:[...]}      │
      │                                      │
      │── context_analyze(text) ────────────►│  ← uses adjusted params
      │◄── {temperature:0.62, label:"温暖"}   │
```

## Tool Design

### Config Exploration Tool

```python
{
    "name": "get_config",
    "description": "Read all adjustable parameters at once",
    "inputSchema": {"type": "object", "properties": {}}
}
```

Returns the FULL STATE as a flat JSON — weights, thresholds, keyword effects, decay rates, baselines, current neurotransmitter levels. One call gives the agent complete introspection.

### Adjustment Tools — One Tool per Concern

Each adjustment tool does ONE thing, validated immediately:

| Tool | Purpose | Validation |
|------|---------|------------|
| `set_weight` | Change a named weight in temperature calculation | Range [0,1], must exist in weights dict |
| `set_threshold` | Change the min temperature for an emotion label | Sorts thresholds after change |
| `set_keyword_effect` | Change how much a keyword category affects a neurotransmitter | Must exist in word_effects |
| `set_decay` | Change decay rate/interval/max_steps/keyword_multiplier | Type-specific bounds |
| `set_baseline` | Change a neurotransmitter's baseline value | Range [0,1], must exist |
| `set_neurotransmitter` | Directly set a neurotransmitter's current value | Range [0,1], must be attr |
| `add_keyword` | Add a new word to a keyword category | Must exist in word_lists |

### Implementation Pattern

Store all configurable parameters as **plain dicts/attrs** on the engine object:

```python
class Engine:
    def __init__(self):
        # Configurable — exposed via get_config
        self.weights = {
            "pleasure_d": 0.30, "pleasure_s": 0.25,
            "temp_pleasure": 0.60, "temp_stress_inv": 0.40,
        }
        self.label_thresholds = [["温暖", 0.5], ["平和", 0.2], ...]
        self.word_effects = {
            "positive": {"d": 0.03, "s": 0.02},
            "negative": {"c": 0.03, "d": -0.02},
        }
        self.decay_rate = 0.02
        self.keyword_multiplier = 1.0
        # Runtime state (NOT in get_config — tracked separately)
        self.d = 0.5  # dopamine
        self.memory = []
```

Then the `get_config` handler just dumps these:

```python
if name == "get_config":
    return json.dumps({
        "weights": engine.weights,
        "label_thresholds": engine.label_thresholds,
        "word_effects": engine.word_effects,
        "decay_rate": engine.decay_rate,
        "keyword_multiplier": engine.keyword_multiplier,
        "baseline": engine.baseline,
        "neurotransmitters": engine.get_nt(),  # current live values
    })
```

And each `set_*` handler modifies the corresponding parameter and returns the new value for confirmation:

```python
if name == "set_weight":
    wn, val = args["weight_name"], float(args["value"])
    if wn in engine.weights:
        engine.weights[wn] = max(0.0, min(1.0, val))
        return json.dumps({"status":"ok", "weight":wn, "new_value":engine.weights[wn]})
    return json.dumps({"error": f"Unknown: {wn}"})
```

## Agent Usage Pattern (Kelivo)

```
1. User sends a message with strong emotional content
2. Agent calls get_config() to read current parameters
3. Agent reads interaction memory via get_memory(filter_type="all", limit=50)
4. Agent analyzes: the emotion label thresholds are too strict → adjusts:
   set_threshold("温暖", 0.3)  # lower warmth threshold
   set_decay("rate", 0.01)    # slower decay for this user
   set_keyword_effect("positive", "d", 0.05)  # stronger response to praise
5. Agent calls context_analyze(text) to apply new params
6. Agent continues with adjusted emotion model
```

## Pitfalls

- **No persistence**: Adjustments are in-memory only. Server restart resets to defaults. Add SQLite persistence if needed.
- **No auth**: Any connected agent can change parameters. Use a token if untrusted clients connect.
- **Range validation**: Clamp all numeric values to prevent division by zero or NaN temperature calculations.
- **Thread safety**: If adjustments and reads can race, use a threading.Lock. For single-threaded servers, this is not an issue.
