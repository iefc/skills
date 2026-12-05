#!/usr/bin/env bash
# alarm-tracking skill 多端同步脚本
#
# 以本脚本所在目录为唯一源（推荐源：~/.claude/skills/alarm-tracking），
# 把 Prometheus 告警追踪引擎分发到豆包 / WorkBuddy / 千问 / Claude 各端 skill 目录。
# 本 skill 从未有 Hermes Kanban 脚本，不做归档。
#
# 用法：
#   bash sync_to_clients.sh           # 分发（覆盖引擎文件）
#   bash sync_to_clients.sh --check   # 只列差异，不写任何文件
#
# 安全设计：
#   - 只覆盖固定白名单内的 8 个文件，绝不整体 rsync/删除；
#   - 各端独有文件（_user_meta.json 等）原样保留；
#   - 首次覆盖前把旧 SKILL.md / alarm_main.py 快照到 deprecated_kanban/legacy_<日期>/；
#   - 不触碰其他仓库内的发版副本（独立发版流程）。

set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
STAMP="$(date +%Y%m%d)"
CHECK=0
[ "${1:-}" = "--check" ] && CHECK=1

# 同步白名单：引擎 + 文档 + 安装脚本（无 alarm_token_fetcher.py）
FILES=(
  SKILL.md
  setup.sh
  alarm_main.py
  alarm_fetcher.py
  alarm_analyzer.py
  alarm_fix_suggestions.py
  alarm_report.py
  alarm_ai_handoff.py
)

TARGETS=(
  "$HOME/.claude/skills/alarm-tracking"
  "$HOME/.workbuddy/skills/alarm-tracking"
  "$HOME/Library/Application Support/Doubao/Default/.doubao/agent_mode/workspace/.user_skills/alarm-tracking"
  "$HOME/Library/Application Support/magpie-doubao-work/profile/Default/.doubao/agent_mode/workspace/.user_skills/alarm-tracking"
  "$HOME/.qwenworkcn/skills/alarm-tracking"
)

GREEN='\033[0;32m'; YELLOW='\033[0;33m'; RED='\033[0;31m'; NC='\033[0m'
ok(){ echo -e "${GREEN}[OK]${NC} $*"; }
warn(){ echo -e "${YELLOW}[WARN]${NC} $*"; }
fail(){ echo -e "${RED}[FAIL]${NC} $*"; }

echo "源目录: $SRC"
echo "模式  : $([ $CHECK -eq 1 ] && echo '仅检查(--check)' || echo '同步写入')"
echo

problems=0

for dst in "${TARGETS[@]}"; do
  echo "── $dst"

  if [ ! -d "$dst" ]; then
    fail "目标不存在，跳过（需要时先手动创建并拷贝一份）"
    problems=$((problems+1)); continue
  fi

  if [ "$(cd "$dst" && pwd -P)" = "$(cd "$SRC" && pwd -P)" ]; then
    ok "与源目录相同（本端），无需同步"
    continue
  fi

  # 1. 逐文件比对 / 覆盖
  for f in "${FILES[@]}"; do
    src_f="$SRC/$f"; dst_f="$dst/$f"
    if [ ! -f "$src_f" ]; then
      fail "源缺少 $f"; problems=$((problems+1)); continue
    fi
    if [ -f "$dst_f" ] && cmp -s "$src_f" "$dst_f"; then
      continue
    fi
    if [ $CHECK -eq 1 ]; then
      warn "有差异: $f"
      continue
    fi
    # 首次覆盖前快照旧版（仅文档与主入口，避免目录膨胀）
    if { [ "$f" = "SKILL.md" ] || [ "$f" = "alarm_main.py" ]; } && [ -f "$dst_f" ]; then
      snap_dir="$dst/deprecated_kanban/legacy_$STAMP"
      mkdir -p "$snap_dir"
      [ -f "$snap_dir/$f" ] || cp -p "$dst_f" "$snap_dir/$f"
    fi
    cp "$src_f" "$dst_f"
    ok "更新 $f"
  done

  # 本 skill 从未有 Kanban scripts/，不做归档。

  # 3. 脚本可执行位
  if [ $CHECK -eq 0 ]; then
    chmod +x "$dst/setup.sh" 2>/dev/null || true
    chmod +x "$dst/sync_to_clients.sh" 2>/dev/null || true
  fi

  echo
done

# 同步本脚本自身到各端，方便任一端发起同步
if [ $CHECK -eq 0 ]; then
  for dst in "${TARGETS[@]}"; do
    [ -d "$dst" ] || continue
    [ "$(cd "$dst" && pwd -P)" = "$(cd "$SRC" && pwd -P)" ] && continue
    cp "$SRC/sync_to_clients.sh" "$dst/sync_to_clients.sh"
    chmod +x "$dst/sync_to_clients.sh"
  done
  ok "sync_to_clients.sh 已分发到各端"
fi

echo
if [ "$problems" -gt 0 ]; then
  fail "完成，但有 $problems 处问题需人工处理"
  exit 1
fi
[ $CHECK -eq 1 ] && ok "检查完成（未写入任何文件）" || ok "全部副本已同步"
