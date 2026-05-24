class CommandTranslator < Formula
  desc "Claude Code plugin that translates Bash commands into Chinese explanations with risk classification"
  homepage "https://github.com/jingshan/claude-chinese-command"
  url "https://github.com/jingshan/claude-chinese-command/archive/refs/tags/v1.0.0.tar.gz"
  sha256 "PLACEHOLDER_REPLACE_WITH_ACTUAL_SHA256"
  version "1.0.0"
  license "MIT"

  on_macos do
    depends_on "python@3"
  end

  on_linux do
    depends_on "python@3"
  end

  def install
    # 安装插件核心文件
    share_dir = share/"command-translator"
    share_dir.install ".claude-plugin"
    share_dir.install "hooks"
    share_dir.install "scripts"

    # 安装 setup 命令到 bin
    bin.install "scripts/setup.sh" => "command-translator-setup"
  end

  def caveats
    <<~EOS
      command-translator 已安装！运行以下命令注册到 Claude Code：

        command-translator-setup

      然后在 ~/.claude/settings.json 中启用插件：

        "enabledPlugins": {
          "command-translator@command-translator": true
        }

      API Key 默认复用 ANTHROPIC_AUTH_TOKEN（无需额外配置）。
      如需使用其他 LLM 后端，设置 CMD_TRANSLATOR_PROVIDER 环境变量。

      支持的后端: zhipu (默认) / deepseek / openai / custom
    EOS
  end

  test do
    assert_match "command-translator", (share/"command-translator/.claude-plugin/plugin.json").read
  end
end
