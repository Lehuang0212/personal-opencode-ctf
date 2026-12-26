# CTF Agent Workspace

基于 OpenCode `1.19.4` 和 `h1kibi/Opencode-for-CTF` 的交互式 CTF 工作区。默认 DeepSeek Flash 解题，GLM-5.4 在干净会话中破局，DeepSeek Pro 用于备用复核。

## 能力

- 每题独立目录、独立会话和证据文件
- Fast / Expert / GLM 分阶段执行与重试上限
- Web、Pwn、Reverse、Crypto、Forensics、Misc、AI 安全工具链
- 本地 Markdown + SQLite FTS5 RAG，无需 Ollama
- Flag 独立验证、中文攻击链和人工复现文档
- 父子会话原始 JSON 导出、Token/成本报告和 Windows D 盘交付
- 可重复的本地安装脚本，不需要修改系统软件包

## 推荐环境

- Windows + WSL2 Kali Rolling，或原生 Kali Linux
- Node.js `>=22.20.0`
- Python 3.13（当前脚本按 Kali Rolling 验证）
- Git、curl、网络连接
- Docker Desktop WSL Integration（容器题推荐）
- 队员自己的 DeepSeek / Z.ai API 账号

## 安装

```bash
# 安装固定版本 OpenCode
npm install -g opencode-ai@1.19.4

# 安装 CTF 插件
git clone https://github.com/h1kibi/Opencode-for-CTF.git ~/Opencode-for-CTF
cd ~/Opencode-for-CTF
npm install
npm run ctf:install
npm run ctf:status -- --strict

# 获取本工作区
git clone <你的仓库地址> ~/ctf
cd ~/ctf
./scripts/bootstrap.sh
```

`bootstrap.sh` 把 Python 依赖、Kali 工具和 Ruby 工具安装在项目目录内。首次下载内容较多。其他 Linux 发行版需要调整 apt 包名。

## 配置模型

使用队员自己的账号：

```bash
opencode auth login
```

分别配置 DeepSeek 和 Z.ai。默认模型由 `opencode.jsonc` 固定为 `deepseek/deepseek-flash`，破局模型为 `zai/glm-5.4`。API Key 由 OpenCode 本地认证管理，不写入仓库。

## 验证

```bash
cd ~/ctf
./ctf doctor
./ctf rag build
./ctf rag stats
./ctf rag search 'ECDSA 确定性 nonce'
docker run --rm hello-world
```

创建并验收一道题：

```bash
./ctf new 01 示例 --category misc --target local
cd ~/ctf/challenges/01-示例
# 将附件放入 attachments/，填写 TASK.md
../../ctf web
```

完整搭建和 AI 验收可直接使用 `搭建验收Prompt.md`。

## 常用命令

```bash
./ctf new <题号> <题名> --category auto --target <目标>
./ctf doctor
./ctf rag build
./ctf rag search '<2–4 个技术锚点>'
./ctf batch '<题目目录glob>' --workers 2
./ctf report '<题目目录glob>'
./ctf export <题目目录>
./ctf export <题目目录> --full
./ctf backup --message '更新工作区'
```

详细操作见 `操作指南.md`。使用 Kimi Code CLI/Web 或 OpenCode CLI/Web 作为上层调度与审计主控时，将 `主控Prompt.md` 粘贴到新的主控会话。

## 题目交付

```text
attachments/       原始附件
work/              分析副本和完整大输出
solve_scripts/     最终 EXP
Evidence.md        事实、路线、实验与验证
FLAG.txt           独立验证后的 Flag
攻击链解析.md
人工复现详细步骤.md
logs/              原始父子会话 JSON
```

`challenge.json` 使用 `in_progress`、`solved`、`local_proof`、`core_solved`、`blocked`、`not_solved` 管理状态。没有线上 oracle 时明确记录本地证明，不伪造 Flag。

## 公开发布边界

`.gitignore` 默认排除真实附件、Flag、日志、API 密钥、原始备赛对话和本地依赖。推送前检查：

```bash
git status --short
git ls-files
```

`logs/`、`challenges/` 和原始对话不会进入公开仓库。插件及定制 Agent 的上游许可证明见 `licenses/`。
