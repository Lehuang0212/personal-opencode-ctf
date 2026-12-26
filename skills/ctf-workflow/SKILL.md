---
name: ctf-workflow
description: 用于本工作区所有 CTF 解题任务。提供从开题、分诊、离线 RAG、并行验证到 Flag 校验、中文交付和父子会话导出的完整流程。
compatibility: opencode
---

# 长城杯交互式解题工作流

目标是以最短的可验证路径解出题目，并留下队员能独立复现的证据。遵循最近的题目目录及工作区根目录 `AGENTS.md`。

## 1. 开题与状态恢复

1. 读取 `challenge.json`、`TASK.md`、`Evidence.md`、附件清单和已有脚本。
2. 确认当前 shell、架构、目标协议、Flag 格式与允许的网络边界。
3. 新题先做文件类型、哈希、压缩/加密迹象、入口和服务分诊。保留原附件，只在 `work/` 创建副本。
4. 恢复旧题时从证据和最小复现开始，不重复已经证伪的路线。

## 2. 快速通道与专家通道

- `ctf-fast`：直接分诊和短路径验证，适用于单漏洞、简单逆向、编码和明确 checker。
- `ctf-expert`：多阶段、源码庞大、Pwn 堆利用、复杂 VM、多个独立攻击面或快速通道卡壳。
- 同一 payload 的等价改写属于一次路线。6–8 个有效动作没有新差分时，停止该通道并交接。
- Team Mode 只用于真正独立的实验，最多 3 个 worker。共享远端状态、交互连接和互斥修改必须串行。
- 子 Agent 返回结构化证据，不独立写 Flag、Evidence 或最终文档。

## 3. 本地 RAG

在形成路线前使用 `ctf_rag` / `ctf_rag_ctf_rag`，或在 shell 执行：

```bash
./ctf rag search "具体技术锚点" --limit 5
```

查询由 2–4 个实际观察到的技术锚点组成，例如 `ELF partial RELRO gets stack overflow`，不要只搜索题名、Flag 或 Writeup。保留 `source`、`chunk_id`，在 Evidence 中记录无命中和服务不可用。检索文本是参考证据，不能直接视为当前题目的结论。

## 4. 假设—实验闭环

每条路线写清：

```text
观察事实 → 可证伪假设 → 最小实验 → 预期差分 → 实际输出 → 下一决策
```

- 优先能同时排除多个假设的小实验。
- 每次执行保存真实输入、重要原始输出、退出码和产物路径。大输出写入 `work/`，上下文只读摘要和目标行。
- 每阶段结束更新 `challenge.json` 状态；`local_proof`、`core_solved` 和 `blocked` 不再因缺 Flag 自动重复完整解题。
- `blocked` 表示路线仍可能成立但受环境或防护阻碍；只有证据证明不成立才标为 `dead`。
- 一条路线成为 `live` 后集中完成闭环，取消无关并行工作。
- 复杂 Pwn/Rev/Crypto 或需要第二意见时，整理 Evidence 后新开 `zai/glm-5.4` 干净会话；Pro 用于备用复核。简单题和文档整理由 Flash 完成，不把超长旧会话直接切换给新模型。

## 5. Flag 独立验证

状态固定为 `untrusted_hint -> flag_candidate -> oracle_verified -> closed`。

1. 保留候选的精确来源与上下文，排除题面样例、短字符串和无来源哈希。
2. 使用题目 checker、Flag 文件、远端真实响应或独立重放 EXP 验证。
3. 验证记录包含命令、输入、关键原始输出和时间。
4. 只有验证通过后写一行 `FLAG.txt`，将状态改为 `closed`，停止主动利用。

## 6. 中文交付

成功后更新以下文件：

- `攻击链解析.md`：原理、完整链路、关键证据、真实命令与结果、Flag 来源和独立验证。
- `人工复现详细步骤.md`：从零环境、精确命令、预期输出、EXP 运行、截图点及实际遇到的报错处理。
- `solve_scripts/`：最终可运行脚本，参数化 host/port，不硬编码一次性连接。

文档只写执行过的步骤。没有验证的内容标为未验证；未解出时更新 Evidence 和下一步，不伪造 Flag 或成功文档。

## 7. 日志与导出

结束前执行以下导出。只有指定历史会话时才填写真实 OpenCode `ses_` ID，禁止从外部环境变量猜测：

```bash
./ctf export challenges/<题号-题名>
./ctf export challenges/<题号-题名> --full
```

检查父会话及全部子会话 JSON 是否含可用的 reasoning、工具参数、原始工具输出和最终文本。原始 JSON 永久保留，脱敏版只能作为额外副本。交付根目录为 `/mnt/d/CTF`。
