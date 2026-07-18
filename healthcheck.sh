#!/bin/bash
# MCP 云服务健康检查
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  MCP 云服务 — 健康检查"
echo "   $(date)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

SERVICES=(
  "8934:Emotion MCP"
  "8935:Web MCP"
  "8936:Search MCP"
  "8937:Desire System"
  "8939:Firecrawl MCP"
  "8933:Unified Gateway"
  "8931:CloudMusic MCP"
  "8940:Skills Repository"
  "9224:Chrome Bridge"
)

OK=0
FAIL=0
for entry in "${SERVICES[@]}"; do
  PORT="${entry%%:*}"
  NAME="${entry##*:}"
  if curl -sf "http://127.0.0.1:$PORT/" -o /dev/null 2>/dev/null; then
    echo "  ✓ $NAME (:$PORT)"
    ((OK++))
  else
    echo "  ✗ $NAME (:$PORT) — ✕ NO RESPONSE"
    ((FAIL++))
  fi
done

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  $OK 正常 / $FAIL 异常"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
