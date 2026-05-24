#!/bin/bash
# 安装 command-translator 插件到本地 Claude Code
# 用法: ./install.sh [--symlink]  (默认复制, --symlink 用于开发)
#
# 推荐安装方式: claude plugin install github:<user>/claude-chinese-command
# 本脚本作为离线/手动安装的备选方案

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PLUGIN_NAME="command-translator"
PLUGIN_SOURCE="command-translator"
PLUGIN_ID="${PLUGIN_NAME}@${PLUGIN_SOURCE}"
VERSION="1.0.0"
CACHE_DIR="${HOME}/.claude/plugins/cache/${PLUGIN_NAME}"
INSTALL_PATH="${CACHE_DIR}/${PLUGIN_NAME}"
MANIFEST="${HOME}/.claude/plugins/installed_plugins.json"
MODE="${1:-copy}"

# 需要安装的文件/目录（不包含 .git、.claude 等无关文件）
INSTALL_FILES=(
    ".claude-plugin"
    "hooks"
    "scripts"
    "LICENSE"
    "README.md"
)

echo "==> 安装 command-translator 插件 v${VERSION}..."

# ── 检测可用的 Python（实际执行测试，避免 Windows python3 误判）──
PYTHON_CMD=""
for cmd in python3 python; do
    if "$cmd" -c "print(1)" &>/dev/null; then
        PYTHON_CMD="$cmd"
        break
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo "❌ 未找到可用的 Python，请先安装 Python 3"
    exit 1
fi

echo "   → 使用 Python: $PYTHON_CMD"

# ── 备份 manifest ───────────────────────────────────
if [ -f "$MANIFEST" ]; then
    cp "$MANIFEST" "${MANIFEST}.bak"
fi

# ── 安装文件（只复制必要文件）────────────────────────
mkdir -p "$INSTALL_PATH"

if [ "$MODE" = "--symlink" ]; then
    rm -rf "$INSTALL_PATH" 2>/dev/null || true
    ln -s "$SCRIPT_DIR" "$INSTALL_PATH"
    echo "   → 软链接: $SCRIPT_DIR → $INSTALL_PATH"
else
    # 清理旧安装
    rm -rf "$INSTALL_PATH" 2>/dev/null || true
    mkdir -p "$INSTALL_PATH"

    for item in "${INSTALL_FILES[@]}"; do
        src="$SCRIPT_DIR/$item"
        if [ -e "$src" ]; then
            cp -r "$src" "$INSTALL_PATH/"
            echo "   → 复制: $item"
        fi
    done
fi

# ── 注册到 installed_plugins.json ──────────────────
NOW="$(date -u +%Y-%m-%dT%H:%M:%S.000Z)"

if [ ! -f "$MANIFEST" ]; then
    echo '{"version":2,"plugins":{}}' > "$MANIFEST"
fi

# 使用正斜杠路径（兼容 Windows）
INSTALL_PATH_FWD="${INSTALL_PATH//\\//}"

"$PYTHON_CMD" -c "
import json, sys

manifest_path = sys.argv[1]
plugin_id = sys.argv[2]
install_path = sys.argv[3]
version = sys.argv[4]
now = sys.argv[5]

with open(manifest_path) as f:
    data = json.load(f)

entry = {
    'scope': 'user',
    'installPath': install_path,
    'version': version,
    'installedAt': now,
    'lastUpdated': now,
}

data.setdefault('plugins', {})[plugin_id] = [entry]

with open(manifest_path, 'w') as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
    f.write('\n')
" "$MANIFEST" "$PLUGIN_ID" "$INSTALL_PATH_FWD" "$VERSION" "$NOW"

echo "   → 已注册到 installed_plugins.json"

echo ""
echo "✅ 插件安装完成！"
echo ""
echo "下一步 —— 在 ~/.claude/settings.json 中添加："
echo ""
echo '  "enabledPlugins": {'
echo '    "command-translator@command-translator": true'
echo '  }'
echo ""
echo "API Key 默认复用 ANTHROPIC_AUTH_TOKEN（无需额外配置）。"
echo "如需使用其他 LLM 后端，设置 CMD_TRANSLATOR_PROVIDER 环境变量。"
