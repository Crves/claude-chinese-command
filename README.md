# command-translator

Claude Code 插件 — 在执行 Bash 命令前，自动将命令翻译为中文解释，按风险等级（HIGH/MEDIUM/LOW）分类展示，帮助中文用户理解每条命令的意图和风险。

## 功能

- 每当 Claude Code 准备执行 Bash 命令时，自动调用 LLM 生成中文解释
- 三级风险分类：🚨 高风险 / ⚡ 中风险 / 📋 低风险
- 本地正则匹配 + LLM 双重风险识别，本地检测可覆盖 LLM 判断（只升不降）
- 可配置的确认弹窗：达到设定风险等级的命令强制弹出带翻译的确认弹窗
- 风险规则完全可配置：用户可自定义高风险命令正则和风险等级描述
- 翻译结果缓存到本地，相同命令不重复调用 API
- 支持多种 LLM 后端：智谱（GLM）、DeepSeek、OpenAI 及任何 OpenAI 兼容 API
- 跨平台：macOS / Linux / Windows (Git Bash)
- 无需额外依赖，纯 Python 标准库

## 安装

### 方式一：Marketplace 安装（推荐）

```bash
# 1. 添加 marketplace
claude plugin marketplace add Crves/claude-marketplace

# 2. 安装插件
claude plugin install command-translator
```

### 方式二：手动安装

```bash
git clone https://github.com/Crves/claude-chinese-command.git
cd claude-chinese-command
./install.sh
```

### 方式三：开发模式（软链接，修改即生效）

```bash
./install.sh --symlink
```

### 启用插件

在 `~/.claude/settings.json` 中添加：

```json
{
  "enabledPlugins": {
    "command-translator@command-translator": true
  }
}
```

## 配置

### 环境变量

在 `~/.claude/settings.json` 的 `env` 字段中设置：

```json
{
  "env": {
    "CMD_TRANSLATOR_PROVIDER": "auto"
  }
}
```

| 变量 | 默认值 | 说明 |
|---|---|---|
| `CMD_TRANSLATOR_PROVIDER` | `auto` | LLM 后端：`auto` / `zhipu` / `deepseek` / `openai` / `custom` |
| `CMD_TRANSLATOR_API_KEY` | 复用 `ANTHROPIC_AUTH_TOKEN` | API Key |
| `CMD_TRANSLATOR_BASE_URL` | 按 provider 自动选择 | API Base URL |
| `CMD_TRANSLATOR_MODEL` | 按 provider 自动选择 | 模型名 |
| `CMD_TRANSLATOR_WARN_LEVEL` | `medium` | 触发强制确认弹窗的最低风险等级（见下文） |
| `CMD_TRANSLATOR_QUIET` | 关闭 | 设为 `1` 则无 Key 时静默 |

### 确认弹窗（WARN_LEVEL）

插件可在确认弹窗中直接展示命令翻译，让用户在确认前看到中文解释。

通过 `CMD_TRANSLATOR_WARN_LEVEL` 控制哪些风险等级触发弹窗：

| 设定值 | HIGH | MEDIUM | LOW | 说明 |
|---|---|---|---|---|
| `none` | 日志 | 日志 | 日志 | 不干预权限，翻译只在日志显示 |
| `high` | **弹窗** | 日志 | 日志 | 只有高风险命令强制确认 |
| `medium`（默认） | **弹窗** | **弹窗** | 日志 | 中高风险强制确认 |
| `low` | **弹窗** | **弹窗** | **弹窗** | 所有命令都弹窗确认 |

- **弹窗**：翻译显示在确认弹窗中，用户确认前可见
- **日志**：翻译显示在对话日志中，不干预原有权限流程

### 风险规则配置

高风险命令的匹配规则和风险等级的定义支持自定义配置。

**配置文件位置：**
- 默认规则：插件目录下的 `scripts/rules.json`
- 用户自定义：`~/.claude/command-translator/rules.json`（覆盖默认）

**配置格式：**
```json
{
  "high": [
    "rm\\s+(-[a-zA-Z]*f[a-zA-Z]*\\s+|-r\\s+|--force\\s+)",
    "sudo\\b",
    "git\\s+push\\s+.*--force"
  ],
  "descriptions": {
    "HIGH": "不可逆操作：删除文件、强制覆盖、格式化、强制推送等",
    "MEDIUM": "有影响的操作：安装/卸载软件、修改文件、网络请求等",
    "LOW": "只读无害操作：查看信息、搜索、统计等"
  }
}
```

- `high`：正则表达式数组，匹配到的命令本地判定为高风险（不依赖 LLM）
- `descriptions`：三个风险等级的文字定义，用于引导 LLM 分类

**默认高风险规则（19 条）：**

覆盖以下危险操作：`rm -rf`、`git push --force`、`git reset --hard`、`git clean -f`、`chmod 777`、`sudo`、`dd of=`、`mkfs`、`shutdown`、`reboot`、`docker rm/prune`、`kubectl delete`、`systemctl restart/stop/disable`、`iptables -F`、`npm publish`、`drop database`、`curl | sh`、`wget | sh`

### Provider 自动检测

`auto` 模式下，插件根据 `ANTHROPIC_BASE_URL` 自动识别后端：

- URL 含 `bigmodel` / `zhipu` → 智谱 GLM (`glm-4-flash`)
- URL 含 `deepseek` → DeepSeek (`deepseek-chat`)
- URL 含 `openai` → OpenAI (`gpt-4o-mini`)
- 其他 → 默认智谱

### 各 Provider 快捷配置

**智谱 GLM（推荐，免费额度）：**
```json
{
  "env": {
    "CMD_TRANSLATOR_API_KEY": "你的智谱 API Key"
  }
}
```

**DeepSeek：**
```json
{
  "env": {
    "CMD_TRANSLATOR_PROVIDER": "deepseek",
    "CMD_TRANSLATOR_API_KEY": "你的 DeepSeek API Key"
  }
}
```

**OpenAI：**
```json
{
  "env": {
    "CMD_TRANSLATOR_PROVIDER": "openai",
    "CMD_TRANSLATOR_API_KEY": "你的 OpenAI API Key"
  }
}
```

**自定义 OpenAI 兼容 API：**
```json
{
  "env": {
    "CMD_TRANSLATOR_PROVIDER": "custom",
    "CMD_TRANSLATOR_BASE_URL": "https://your-api.com/v1",
    "CMD_TRANSLATOR_API_KEY": "你的 Key",
    "CMD_TRANSLATOR_MODEL": "your-model"
  }
}
```

## 效果示例

**高风险命令（弹窗确认）：**
```
🚨 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│ ⚠️  高风险命令
│ 强制递归删除 /tmp/data 目录及所有子文件，不可恢复
│ ⛔ 此操作不可逆，请仔细确认后再执行！
🚨 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**中风险命令（弹窗确认）：**
```
⚡ ──────────────────────────────────────────
│ 命令解读
│ 安装 express 模块并添加到开发依赖
⚡ ──────────────────────────────────────────
```

**低风险命令（日志显示）：**
```
📋 ──────────────────────────────────────────
│ 查看当前目录下的文件列表
📋 ──────────────────────────────────────────
```

## 工作原理

```
Claude Code 准备执行 Bash 命令
  → PreToolUse hook 触发
  → translate.py 读取 stdin 中的命令 JSON
  → 加载规则配置（默认 + 用户自定义）
  → 本地正则匹配高风险命令 + 查缓存
  → 缓存未命中 → 调用 LLM API 获取翻译和风险等级
  → 本地高风险检测可覆盖 LLM 判断（只升不降）
  → 根据 WARN_LEVEL 决定展示方式：
      达到阈值 → 弹窗确认（带翻译）
      未达阈值 → 日志展示（带翻译）
```

## 卸载

1. 从 `~/.claude/settings.json` 的 `enabledPlugins` 中移除 `"command-translator@command-translator": true`
2. 删除 `~/.claude/plugins/cache/command-translator/`
3. 从 `~/.claude/plugins/installed_plugins.json` 中移除对应条目
4. （可选）删除用户自定义规则 `~/.claude/command-translator/`

## License

MIT
