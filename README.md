# command-translator

Claude Code 插件 — 在执行 Bash 命令前，自动将命令翻译为中文解释，按风险等级（HIGH/MEDIUM/LOW）分类展示。

## 功能

- 每当 Claude Code 准备执行 Bash 命令时，自动调用 LLM 生成中文解释
- 三级风险分类：🚨 高风险 / ⚡ 中风险 / 📋 低风险
- 高风险命令（rm -rf、git push --force、sudo 等）本地模式匹配 + LLM 双重识别
- 破坏性操作明确标注不可逆警告
- 翻译结果缓存到本地，相同命令不重复调用 API
- 支持多种 LLM 后端：智谱（GLM）、DeepSeek、OpenAI 及任何 OpenAI 兼容 API
- 跨平台：macOS / Linux / Windows (Git Bash)
- 无需额外依赖，纯 Python 标准库

## 安装

### 方式一：Homebrew（推荐，macOS / Linux）

```bash
brew tap jingshan/tap
brew install command-translator
command-translator-setup
```

### 方式二：Claude Code CLI

```bash
claude plugin install github:jingshan/claude-chinese-command
```

### 方式三：手动安装

```bash
git clone https://github.com/jingshan/claude-chinese-command.git
cd claude-chinese-command
./install.sh
```

### 方式四：开发模式（软链接，修改即生效）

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

所有配置通过环境变量控制，在 `~/.claude/settings.json` 的 `env` 字段中设置：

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
| `CMD_TRANSLATOR_QUIET` | 关闭 | 设为 `1` 则无 Key 时静默 |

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

**高风险命令：**
```
🚨 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│ ⚠️  高风险命令
│ 强制递归删除 /tmp/data 目录及所有子文件，不可恢复
│ ⛔ 此操作不可逆，请仔细确认后再执行！
🚨 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

**中风险命令：**
```
⚡ ──────────────────────────────────────────
│ 命令解读
│ 安装 express 模块并添加到开发依赖
⚡ ──────────────────────────────────────────
```

**低风险命令：**
```
📋 ──────────────────────────────────────────
│ 查看当前目录下的文件列表
📋 ──────────────────────────────────────────
```

## 工作原理

```
Claude Code 准备执行 Bash 命令
  → PreToolUse hook 触发
  → launch.sh 找到 Python（python3 || python）
  → translate.py 读取 stdin 中的命令 JSON
  → 本地高风险模式匹配 + 查缓存 → 调用 LLM API → 缓存结果
  → 返回 systemMessage（中文翻译 + 风险等级）+ permissionDecision: ask
  → 用户看到翻译后决定是否执行
```

## 发布 Homebrew 新版本

1. 更新 `.claude-plugin/plugin.json` 中的 `version`
2. 更新 `Formula/command-translator.rb` 中的 `version` 和 `url`
3. 计算新 tarball 的 SHA256 并更新 `sha256` 字段
4. 打 Git tag：`git tag v1.x.x && git push --tags`
5. 在 GitHub 创建 Release，上传 tarball

## 卸载

**Homebrew：**
```bash
brew uninstall command-translator
# 手动清理 ~/.claude/plugins/cache/command-translator/
```

**手动：**
1. 从 `~/.claude/settings.json` 的 `enabledPlugins` 中移除 `"command-translator@command-translator": true`
2. 删除 `~/.claude/plugins/cache/command-translator/`
3. 从 `~/.claude/plugins/installed_plugins.json` 中移除对应条目

## License

MIT
