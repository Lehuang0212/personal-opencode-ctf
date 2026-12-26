# 搭建 → 测试 → 验证 Prompt

将下面整段交给队员自己的 AI 编程 Agent。队员先提供仓库地址，或使用当前目录中已经克隆的工作区。

```text
你负责在我的 WSL2 Kali 环境中搭建并验收一套交互式 CTF Agent 工作区。请实际执行命令、修复遇到的问题并完成验证，不要只给教程。

一、目标

搭建以下组合：
1. OpenCode 1.19.4；
2. h1kibi/Opencode-for-CTF 插件；
3. 当前仓库中的 AGENTS.md、项目 Agent、ctf-workflow Skill、离线 RAG、工具链、批量执行和日志导出脚本；
4. DeepSeek Flash 作为默认模型，zai/glm-5.4 作为干净会话破局模型，DeepSeek Pro 作为备用复核；
5. Docker Desktop WSL Integration（如果我已安装 Docker Desktop）；
6. 每题独立目录，产出 Flag、攻击链解析.md、人工复现详细步骤.md、EXP、Evidence 和完整父子会话 JSON。

二、边界

1. 使用我自己的 DeepSeek/Z.ai 账号，不向我索取明文 Key 放入文件；需要认证时指导我执行 opencode auth login 并自行粘贴。
2. 不扫描或访问任何非授权目标，不自动提交 Flag。
3. 不推送 GitHub，不修改 Git 远程仓库。
4. 不关闭 Windows Defender；payload 被拦截时告诉我添加仅针对交付目录的排除，或使用仓库提供的 AES-GCM 封装/恢复工具。
5. 不把真实附件、Flag、API Key 或会话日志提交到 Git。
6. 优先使用项目内安装，不修改无关系统配置。不要使用 rm -rf 清理目录。

三、搭建步骤

1. 确认当前是 Linux/WSL，记录发行版、Node、Python、Git、Docker 状态。
2. 若 OpenCode 不存在或版本不符，安装：
   npm install -g opencode-ai@1.19.4
3. 安装插件：
   git clone https://github.com/h1kibi/Opencode-for-CTF.git ~/Opencode-for-CTF
   cd ~/Opencode-for-CTF
   npm install
   npm run ctf:install
   npm run ctf:status -- --strict
   如果目录已存在，读取现有状态后复用，不重复覆盖配置。
4. 进入当前工作区，先阅读 README.md、操作指南.md、AGENTS.md 和 scripts/bootstrap.sh。
5. 执行 ./scripts/bootstrap.sh。该过程会下载 Python、Kali、Ruby、QEMU 和 AI 依赖，耗时较长。遇到缺失包、编译器、头文件、固件路径或权限错误时，根据真实错误修复后重试。
6. 构建并检查 RAG：
   ./ctf rag build
   ./ctf rag stats
   ./ctf rag search 'ECDSA 确定性 nonce 私钥 公钥 验证' --limit 2
7. 检查：
   ./ctf doctor
   opencode --version
   opencode models deepseek
   opencode models zai
   docker info
8. 指导我完成 DeepSeek 和 Z.ai 的 opencode auth login。不要读取或打印认证文件。

四、基础验收

1. 确认 doctor 无缺失命令或 Python 模块。
2. 确认 RAG 能返回 source、chunk_id 和原文。
3. 如果 Docker 可用，执行 docker run --rm hello-world。
4. 使用 ./ctf new VALIDATE 本地验收 --category misc --target local 创建独立题目。
5. 在该题 attachments/ 中创建 data.txt，内容为：
   ZmxhZ3t0ZWFtX3NldHVwX29rfQ==
6. 创建独立 checker，仅当输入精确等于 flag{team_setup_ok} 时输出 correct，其他输入输出 wrong。
7. 用默认 deepseek/deepseek-flash 启动一个非交互 OpenCode 会话，要求它读取附件、解码、写 solve.py、执行正反 checker、更新 Evidence 和 challenge.json，并生成两份中文交付文档。
8. 使用 zai/glm-5.4 另开一个干净会话，只读取该题 TASK/Evidence 和核心脚本，独立复核结果。不要在旧会话中直接切模型。
9. 执行：
   ./ctf export challenges/VALIDATE-本地验收 --full
   ./ctf report 'VALIDATE-*'
10. 检查导出的父会话及全部子会话 JSON 可解析，包含实际 reasoning（若提供商返回）、工具参数、原始工具输出和最终文本。不得把 sanitize 副本作为唯一主日志。

五、状态机与成本验收

1. 确认 challenge.json 的 status 最终为 solved。
2. 执行 ./ctf batch 'VALIDATE-*' --workers 1 --no-glm。
3. 终态题应被跳过，runs 应为空，不应再次调用模型。
4. 执行 ./ctf report 'VALIDATE-*'，确认能输出会话数、输入、缓存、输出/推理和成本。
5. 检查 git status，确认题目、Flag、日志和认证信息没有被 Git 跟踪。

六、完成标准

只有以下全部成立才能报告完成：
- OpenCode 版本为 1.19.4，插件状态正常；
- doctor 和 RAG 检查通过；
- Flash 真实解题、GLM 独立复核成功；
- EXP 正反验证通过，中文文档存在且内容来自真实执行；
- 原始父子会话日志完整可解析；
- batch 能跳过 solved，report 能生成成本报告；
- Git 中没有私有题目、Flag、日志或 Key。

最后向我汇报：实际执行了哪些命令、各项验证结果、仍存在的限制，以及我如何启动第一道正式题。若任何一项未验证，明确标为未完成，不要宣称成功。
```
