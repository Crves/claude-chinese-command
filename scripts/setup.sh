#!/bin/sh
# command-translator-setup — 将插件注册到 Claude Code
# 运行方式: command-translator-setup

set -e

PLUGIN_NAME="command-translator"
PLUGIN_SOURCE="command-translator"
PLUGIN_ID="${PLUGIN_NAME}@${PLUGIN_SOURCE}"
VERSION="1.0.0"

# 找到 brew 安装路径
SHARE_DIR="$(dirname "$0")/../share/command-translator"
SHARE_DIR="$(cd "$SHARE_DIR" 2>/dev/null && pwd)" || {
    echo "❌ 找不到插件文件，请确认已通过 brew 安装"
    exit 1
}

CACHE_DIR="${HOME}/.claude/plugins/cache/${PLUGIN_NAME}"
INSTALL_PATH="${CACHE_DIR}/${PLUGIN_NAME}"
MANIFEST="${HOME}/.claude/plugins/installed_plugins.json"

echo "==> 注册 command-translator 插件到 Claude Code..."

# ── 复制插件文件 ──────────────────────────────────────
mkdir -p "$INSTALL_PATH"
cp -r "$SHARE_DIR/.claude-plugin" "$INSTALL_PATH/"
cp -r "$SHARE_DIR/hooks" "$INSTALL_PATH/"
cp -r "$SHARE_DIR/scripts" "$INSTALL_PATH/"
echo "   → 已安装到: $INSTALL_PATH"

# ── 注册到 installed_plugins.json ─────────────────────
NOW="$(date -u +%Y-%m-%dT%H:%M:%S.000Z)"
PYTHON_CMD=""
for cmd in python3 python; do
    command -v "$cmd" >/dev/null 2>&1 && { PYTHON_CMD="$cmd"; break; }
done

if [ -z "$PYTHON_CMD" ]; then
    echo "❌ 需要 Python，请先安装 python3"
    exit 1
fi

[ ! -f "$MANIFEST" ] && echo '{"version":2,"plugins":{}}' > "$MANIFEST"

"$PYTHON_CMD" -c "
import json, os
manifest = os.path.expanduser('$MANIFEST')
install_path = '$INSTALL_PATH'
with open(manifest) as f:
    data = json.load(f)
data.setdefault('plugins', {})['$PLUGIN_ID'] = [{
    'scope': 'user',
    'installPath': install_path,
    'version': '$VERSION',
    'installedAt': '$NOW',
    'lastUpdated': '$NOW',
}]
with open(manifest, 'w') as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
    f.write('\n')
"
echo "   → 已注册到 installed_plugins.json"

# ── 检查 enabledPlugins ──────────────────────────────
SETTINGS="${HOME}/.claude/settings.json"
if [ -f "$SETTINGS" ]; then
    if grep -q '"command-translator@command-translator"' "$SETTINGS"; then
        echo "   → 已在 settings.json 中启用"
    else
        echo ""
        echo "⚠️  还需要手动启用！在 ~/.claude/settings.json 中添加："
        echo ""
        echo '  "enabledPlugins": {'
        echo '    "command-translator@command-translator": true'
        echo '  }'
    fi
else
    echo ""
    echo "⚠️  未找到 ~/.claude/settings.json，请确认 Claude Code 已安装"
fi

echo ""
echo "✅ 安装完成！API Key 默认复用 ANTHROPIC_AUTH_TOKEN，无需额外配置。"
