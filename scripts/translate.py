#!/usr/bin/env python3
"""
PreToolUse hook: 将 Bash 命令翻译为中文解释，按风险等级分类展示。

支持多种 LLM 后端（均使用 OpenAI 兼容接口）：
  - 智谱 (ZhiPu/GLM)    — 默认，自动复用 ANTHROPIC_AUTH_TOKEN
  - DeepSeek
  - OpenAI
  - 任何 OpenAI 兼容 API

配置（环境变量，在 settings.json 的 env 字段中设置）:
  CMD_TRANSLATOR_PROVIDER — 后端: zhipu / deepseek / openai / custom（默认 auto）
  CMD_TRANSLATOR_API_KEY  — API Key（默认复用 ANTHROPIC_AUTH_TOKEN）
  CMD_TRANSLATOR_BASE_URL — API Base URL（auto 模式下自动推断）
  CMD_TRANSLATOR_MODEL    — 模型名（auto 模式下按 provider 选默认模型）
  CMD_TRANSLATOR_WARN_LEVEL — 触发强制确认的最低风险等级: none / low / medium / high（默认 medium）
  CMD_TRANSLATOR_QUIET    — 设为 1 则无 API Key 时静默
"""

import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

# ── Provider 预设 ─────────────────────────────────────
PROVIDERS = {
    "zhipu": {
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4-flash",
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
    },
}

RISK_LEVELS = {"low": 0, "medium": 1, "high": 2}


def detect_provider():
    base = os.environ.get("ANTHROPIC_BASE_URL", "")
    if "bigmodel" in base or "zhipu" in base:
        return "zhipu"
    if "deepseek" in base:
        return "deepseek"
    if "openai" in base:
        return "openai"
    return "zhipu"


PROVIDER = os.environ.get("CMD_TRANSLATOR_PROVIDER", "auto").lower()
if PROVIDER == "auto":
    PROVIDER = detect_provider()

_preset = PROVIDERS.get(PROVIDER, {})

API_KEY = (
    os.environ.get("CMD_TRANSLATOR_API_KEY", "")
    or os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
)
BASE_URL = os.environ.get("CMD_TRANSLATOR_BASE_URL", _preset.get("base_url", ""))
MODEL = os.environ.get("CMD_TRANSLATOR_MODEL", _preset.get("model", "glm-4-flash"))
QUIET = os.environ.get("CMD_TRANSLATOR_QUIET", "") == "1"
WARN_LEVEL = os.environ.get("CMD_TRANSLATOR_WARN_LEVEL", "medium").lower()

# ── 规则配置 ─────────────────────────────────────────
SCRIPT_DIR = Path(__file__).parent
USER_RULES_PATH = Path.home() / ".claude" / "command-translator" / "rules.json"
DEFAULT_RULES_PATH = SCRIPT_DIR / "rules.json"


def load_rules() -> dict:
    """加载规则配置：用户配置覆盖默认配置"""
    data = {}
    for path in [DEFAULT_RULES_PATH, USER_RULES_PATH]:
        if path.exists():
            try:
                with open(path, encoding="utf-8") as f:
                    user_data = json.load(f)
                data.update(user_data)
            except (json.JSONDecodeError, OSError):
                pass
    return data


RULES = load_rules()

HIGH_RISK_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in RULES.get("high", [])
]

RISK_DESCRIPTIONS = RULES.get("descriptions", {
    "HIGH": "删除文件/目录、强制覆盖、修改权限、修改系统配置、格式化、删除容器/卷、强制推送等不可逆操作",
    "MEDIUM": "安装/卸载软件、修改用户文件、网络请求、重启服务、数据库操作等有影响的操作",
    "LOW": "查看信息、搜索、统计等只读无害操作",
})

PROMPT = """你是命令行翻译助手。分析以下 Shell 命令：

命令: {command}
描述: {description}

请严格按以下格式回复（不要加任何其他内容）：
风险等级|中文解释

风险等级只能是以下之一：
- HIGH: {high_desc}
- MEDIUM: {medium_desc}
- LOW: {low_desc}

中文解释规则：
1. 一句话概括命令意图（≤50字）
2. 如有破坏性操作请明确指出
3. 只输出解释文本

示例回复：
HIGH|强制递归删除 /tmp/data 目录及所有子文件，不可恢复
LOW|查看当前目录下的文件列表
MEDIUM|安装 express 模块并添加到开发依赖"""

CACHE_DIR = Path(tempfile.gettempdir()) / "cmd-translator-cache"
try:
    CACHE_DIR.mkdir(exist_ok=True)
except OSError:
    pass


def cache_path(command: str) -> Path:
    key = hashlib.sha256(command.encode()).hexdigest()[:32]
    return CACHE_DIR / key


def read_cache(command: str) -> dict | None:
    cp = cache_path(command)
    if cp.exists():
        try:
            text = cp.read_text(encoding="utf-8").strip()
            if text.startswith("{"):
                return json.loads(text)
        except (OSError, json.JSONDecodeError):
            pass
    return None


def write_cache(command: str, data: dict) -> None:
    try:
        cache_path(command).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def classify_risk(command: str) -> str:
    """本地高风险模式匹配，不依赖 LLM"""
    for p in HIGH_RISK_PATTERNS:
        if p.search(command):
            return "high"
    return ""


def call_llm(command: str, description: str) -> dict:
    """调用 LLM 获取翻译和风险等级"""
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": PROMPT.format(
                    command=command,
                    description=description or "无描述",
                    high_desc=RISK_DESCRIPTIONS.get("HIGH", ""),
                    medium_desc=RISK_DESCRIPTIONS.get("MEDIUM", ""),
                    low_desc=RISK_DESCRIPTIONS.get("LOW", ""),
                ),
            }
        ],
        "temperature": 0.1,
        "max_tokens": 200,
    }

    url = f"{BASE_URL.rstrip('/')}/chat/completions"

    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {API_KEY}",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            raw = body["choices"][0]["message"]["content"].strip()
    except urllib.error.HTTPError as e:
        err = e.read().decode(errors="replace")
        return {"risk": "medium", "text": f"[API 错误 {e.code}]: {err[:200]}"}
    except Exception as e:
        return {"risk": "medium", "text": f"[翻译请求失败: {e}]"}

    # 解析 "RISK|text" 格式
    m = re.match(r"^(HIGH|MEDIUM|LOW)\s*[|｜]\s*(.+)$", raw, re.DOTALL | re.IGNORECASE)
    if m:
        risk = m.group(1).lower()
        text = m.group(2).strip()
    else:
        # 解析失败，降级为中等风险
        risk = "medium"
        text = raw

    return {"risk": risk, "text": text}


def translate(command: str, description: str) -> dict:
    """返回 {"risk": "high/medium/low", "text": "中文翻译"}"""
    if not API_KEY:
        if QUIET:
            return {}
        return {"risk": "medium", "text": "⚠️ 未配置 API Key（设置 CMD_TRANSLATOR_API_KEY 环境变量）"}

    if not BASE_URL:
        if QUIET:
            return {}
        return {"risk": "medium", "text": f"⚠️ 未配置 API Base URL（未知 provider: {PROVIDER}）"}

    # 查缓存
    cached = read_cache(command)
    if cached is not None:
        return cached

    result = call_llm(command, description)

    # 本地高风险检测可以覆盖 LLM 的判断（只升不降）
    local_risk = classify_risk(command)
    if local_risk == "high" and result.get("risk") != "high":
        result["risk"] = "high"

    write_cache(command, result)
    return result


def format_message(risk: str, text: str) -> str:
    if risk == "high":
        sep = "━" * 44
        return (
            f"🚨 {sep}\n"
            f"│ ⚠️  高风险命令\n"
            f"│ {text}\n"
            f"│ ⛔ 此操作不可逆，请仔细确认后再执行！\n"
            f"🚨 {sep}"
        )
    elif risk == "medium":
        sep = "─" * 44
        return (
            f"⚡ {sep}\n"
            f"│ 命令解读\n"
            f"│ {text}\n"
            f"⚡ {sep}"
        )
    else:
        sep = "─" * 44
        return (
            f"📋 {sep}\n"
            f"│ {text}\n"
            f"📋 {sep}"
        )


def main() -> None:
    try:
        raw = sys.stdin.buffer.read()
        input_data = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        json.dump({}, sys.stdout)
        sys.exit(0)

    tool_input = input_data.get("tool_input", {})
    command = tool_input.get("command", "")
    description = tool_input.get("description", "")

    if not command.strip():
        json.dump({}, sys.stdout)
        sys.exit(0)

    result = translate(command, description)

    if not result:
        json.dump({}, sys.stdout)
        sys.exit(0)

    risk = result.get("risk", "medium")
    text = result.get("text", "")
    msg = format_message(risk, text)

    # 根据配置决定展示位置：弹窗 or 日志
    force_dialog = False
    if WARN_LEVEL != "none":
        risk_threshold = RISK_LEVELS.get(WARN_LEVEL, 99)
        if RISK_LEVELS.get(risk, 1) >= risk_threshold:
            force_dialog = True

    if force_dialog:
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": msg,
            },
        }
    else:
        output = {
            "systemMessage": msg,
        }

    json.dump(output, sys.stdout)
    sys.exit(0)


if __name__ == "__main__":
    main()
