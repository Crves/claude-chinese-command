#!/bin/sh
# 跨平台 Python 启动器
# 通过实际执行测试来检测可用 Python，避免 Windows python3 误判
DIR="$(cd "$(dirname "$0")" && pwd)"
if python3 -c "pass" 2>/dev/null; then
    python3 "$DIR/translate.py"
else
    python "$DIR/translate.py"
fi
