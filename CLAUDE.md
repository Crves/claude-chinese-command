# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**command-translator** — a Claude Code plugin that translates Bash commands into Chinese explanations via a `PreToolUse` hook. Before any Bash command executes, the hook calls an LLM API to produce a one-line Chinese summary with risk classification (HIGH/MEDIUM/LOW), displayed as a plain-text `systemMessage`.

## Architecture

```
.claude-plugin/plugin.json   → plugin manifest
hooks/hooks.json             → declares the PreToolUse hook matching "Bash"
scripts/launch.sh            → cross-platform Python launcher (python3 || python)
scripts/translate.py         → core hook handler (stdin JSON → LLM call → stdout JSON)
install.sh                   → manual install fallback (primary: claude plugin install)
```

**Hook flow**: Claude Code pipes `PreToolUse` input as JSON on stdin → `launch.sh` finds Python → `translate.py` reads command → checks cache → calls LLM API → returns `{ systemMessage, hookSpecificOutput: { permissionDecision: "ask", permissionDecisionReason } }` on stdout.

**Multi-provider**: Supports ZhiPu, DeepSeek, OpenAI, and any OpenAI-compatible API. Provider auto-detected from `ANTHROPIC_BASE_URL`. No external Python dependencies — stdlib only.

**Cross-platform**: Works on Windows (Git Bash), macOS, and Linux. `launch.sh` resolves the correct Python binary (`python3` on Unix, `python` on Windows). SAFE_COMMANDS covers both Unix and Windows commands.

## Development & Testing

Test the hook script directly by piping JSON:
```bash
echo '{"tool_input":{"command":"rm -rf /tmp/test","description":"Remove test dir"}}' | python scripts/translate.py
```

Expected output: JSON with `systemMessage` and `hookSpecificOutput` fields. Empty command, parse errors, or safe commands produce `{}`.

## Configuration (env vars)

| Variable | Default | Purpose |
|---|---|---|
| `CMD_TRANSLATOR_PROVIDER` | `auto` (detects from `ANTHROPIC_BASE_URL`) | `zhipu` / `deepseek` / `openai` / `custom` |
| `CMD_TRANSLATOR_API_KEY` | falls back to `ANTHROPIC_AUTH_TOKEN` | LLM API key |
| `CMD_TRANSLATOR_BASE_URL` | auto-selected per provider | API base URL (no trailing `/chat/completions`) |
| `CMD_TRANSLATOR_MODEL` | auto-selected per provider | model name |
| `CMD_TRANSLATOR_QUIET` | unset | set `1` to suppress missing-key warnings |

Provider defaults: zhipu=`glm-4-flash`, deepseek=`deepseek-chat`, openai=`gpt-4o-mini`.

## Installation

```bash
# Recommended (from GitHub)
claude plugin install github:<user>/claude-chinese-command

# Manual fallback
./install.sh            # copy mode
./install.sh --symlink  # symlink for development
```

Then enable in `~/.claude/settings.json`:
```json
"enabledPlugins": { "command-translator@command-translator": true }
```
