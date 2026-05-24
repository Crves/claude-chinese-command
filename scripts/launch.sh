#!/bin/sh
# 跨平台 Python 启动器
# macOS/Linux: python3 优先
# Windows (Git Bash): python 优先
DIR="$(cd "$(dirname "$0")" && pwd)"
python3 "$DIR/translate.py" 2>/dev/null || python "$DIR/translate.py"
