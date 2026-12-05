#!/usr/bin/env bash
# alarm-tracking skill 安装脚本
# 检测 Python 版本、验证 skill 模块导入
# 仅依赖 Python 标准库，无 requests / playwright / Keychain

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m'

echo "=== alarm-tracking skill 安装 ==="
echo ""

# 1. 检测 Python（优先用户目录下的 miniconda，再退回 PATH 上的 python3 / python）
PYTHON=""
for cmd in "$HOME/miniconda3/bin/python3" python3 python; do
    if [ -x "$cmd" ] || command -v "$cmd" &>/dev/null; then
        ver=$($cmd -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
        major=$(echo "$ver" | cut -d. -f1)
        minor=$(echo "$ver" | cut -d. -f2)
        if [ "$major" -ge 3 ] && [ "$minor" -ge 10 ]; then
            PYTHON="$cmd"
            echo -e "${GREEN}[OK]${NC} 找到 Python $ver ($cmd)"
            break
        else
            echo -e "${YELLOW}[WARN]${NC} $cmd 版本 $ver < 3.10，不满足要求"
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo -e "${RED}[FAIL]${NC} 未找到 Python 3.10+"
    echo ""
    echo "请安装 Python 3.10 或更高版本："
    echo "  macOS:   brew install python@3.12"
    echo "  Ubuntu:  sudo apt install python3.12"
    echo "  Windows: https://www.python.org/downloads/"
    exit 1
fi

# 2. 验证 skill 脚本（标准库 + 复用模块）
echo ""
echo "验证 skill 脚本..."
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$SCRIPT_DIR/alarm_main.py" ]; then
    $PYTHON -c "
import sys
sys.path.insert(0, '$SCRIPT_DIR')
from alarm_main import main
from alarm_fetcher import fetch_all_events
from alarm_analyzer import analyze
from alarm_report import generate_report
from alarm_ai_handoff import build_ai_payload
print('all imports OK')
" 2>/dev/null
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}[OK]${NC} skill 脚本验证通过"
    else
        echo -e "${RED}[FAIL]${NC} skill 脚本导入失败"
        exit 1
    fi
else
    echo -e "${RED}[FAIL]${NC} 未找到 alarm_main.py"
    exit 1
fi

echo ""
echo -e "${GREEN}=== 安装完成 ===${NC}"
echo ""
echo "使用方法（默认 Prometheus: http://127.0.0.1:9090，保留 1 周，仅标准库）："
echo "  $PYTHON $SCRIPT_DIR/alarm_main.py --days 7"
