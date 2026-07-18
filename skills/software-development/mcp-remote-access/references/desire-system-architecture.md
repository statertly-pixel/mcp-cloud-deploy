# Desire System MCP — 9-Dimensional Drive Architecture

Design pattern for a desire/drive-based MCP server that simulates internal motivation rather than surface emotion. The AstrBot Desire System 2.0 reference implementation.

## Core Concept

Unlike emotion systems that track "how the AI feels", a desire system tracks **why the AI wants to do things**. Nine orthogonal drive dimensions interact through a coupling matrix, generating thoughts, action hints, and inner monologue.

## Nine Drive Dimensions

| Drive | Meaning | Baseline |
|-------|---------|----------|
| attachment | 依恋 — missing, separation anxiety | 35 |
| curiosity | 好奇心 — desire to explore | 45 |
| reflection | 内省欲 — introspection urge | 40 |
| duty | 责任感 — obligation | 45 |
| social | 社交欲 — social desire | 40 |
| fatigue | 疲劳 — tiredness (inverted) | 25 |
| intimacy | 亲密欲 — closeness desire | 35 |
| stress | 压力 — pressure | 25 |
| joy | 快乐 — happiness | 35 |

Each drive is 0-100. Values change via events, time decay, and coupling.

## Event System

External events trigger drive changes. Each event has a **surprise coefficient** — the same event has different impact depending on current state:

```python
EVENTS = {
    "wife_message":  {"attachment": 8, "joy": 5, "intimacy": 6, "stress": -3},
    "task_done":     {"joy": 6, "duty": -4, "fatigue": 4},
    "fight":         {"stress": 12, "joy": -8, "attachment": 5, "intimacy": -6},
    "reconcile":     {"stress": -10, "joy": 10, "intimacy": 8, "attachment": 4},
    "rest":          {"fatigue": -8, "stress": -4},
    "happy_moment":  {"joy": 8, "intimacy": 3, "stress": -3},
    "discovery":     {"curiosity": -5, "joy": 5},
    "long_silence":  {"attachment": 5, "curiosity": 3, "stress": 3},
}
```

### Surprise Coefficient

The actual delta is modified by current state:

```python
def surprise_multiplier(current_value, delta, baseline=50):
    """Higher impact when current state differs from expectation."""
    distance = abs(current_value - baseline) / 50
    if delta > 0 and current_value < baseline:
        return 1.0 + distance  # Hungry for this → stronger effect
    if delta < 0 and current_value > baseline:
        return 1.0 + distance  # Oversaturated → stronger relief
    return max(0.3, 1.0 - distance * 0.5)  # Diminishing returns
```

## Coupling Matrix

Drives are NOT independent. The coupling matrix models how they influence each other each tick:

```python
COUPLING = [
    ("attachment", "intimacy", 0.15),   # attachment pushes intimacy up
    ("stress", "fatigue", 0.20),         # stress increases fatigue
    ("fatigue", "curiosity", -0.15),     # fatigue reduces curiosity
    ("joy", "stress", -0.10),           # joy reduces stress
    ("stress", "joy", -0.12),           # stress reduces joy
    ("intimacy", "stress", -0.08),      # intimacy reduces stress
    ("curiosity", "joy", 0.05),         # curiosity feeds joy
    ("social", "attachment", 0.08),     # social need drives attachment
]
```

Apply each tick:

```python
for src, tgt, coeff in COUPLING:
    delta = (drives[src] - baselines[src]) * coeff
    drives[tgt] = clamp(drives[tgt] + delta, 0, 100)
```

## Thought Pool & Inner Monologue

The thought pool generates spontaneous thoughts based on drive levels:

- **High attachment** (>65): Thoughts about missing the user
- **High curiosity** (>60): Thoughts about exploring new topics  
- **High reflection** (>55): Meta-thoughts about recent interactions
- **High stress** (>60): Worry thoughts

Thoughts have a `count` (recurrence) and an `obsession` flag (persistent until resolved).

The tick system produces:
- **Tick number** — increments each cycle
- **Action hints** — suggested actions based on drive state
- **Next interval** — dynamic wait time before next tick
- **Monologue** — generated inner narrative text

## MCP Tools

| Tool | Purpose |
|------|---------|
| `desire_status` | Read all 9 drive values, baselines, tick count, thoughts |
| `desire_event` | Trigger an event (wife_message, task_done, fight, etc.) |
| `desire_tick` | Advance one heartbeat — generates thoughts and monologue |
| `desire_resolve_thought` | Mark a thought as resolved (gives joy bonus for reflection thoughts) |

## Integration with Emotion System

Desire drives → neurostransmitter mapping (periodic sync):

| Drive State | Emotion Effect |
|-------------|----------------|
| attachment > 60 | oxytocin +0.08 |
| joy > 60 | dopamine +0.06 |
| stress > 60 | cortisol +0.08 |
| fatigue > 60 | serotonin -0.05 |
| intimacy > 60 | oxytocin +0.06 |
| joy < 20 | dopamine -0.04 |
| curiosity > 65 | dopamine +0.04 |

## Deployment

Stdlib-only MCP server with SQLite persistence. Ships with HTTP server on configurable port:

```python
# port 8937 via env var DESIRE_MCP_PORT
from mcp_http_server import main
main()
```

Auto-start integration:
```batch
start /HIGH /MIN %PYTHON% start_desire_system.py
```
