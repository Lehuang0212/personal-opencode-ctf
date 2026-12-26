# WASM、Godot 与 RISC-V 逆向要点

## WASM source map

优先检查 `.wasm.map` 的 `sources` 与 `sourcesContent`，可能直接恢复 AssemblyScript 源码。对比原始 WASM 运行输出与重实现，确认非标准 Base64、HMAC 或时间戳细节。若登录依赖 `Date.now()`，附件构建时间可缩小时间戳扫描范围；最终以原始 WASM 和页面校验函数验证。

## Godot 嵌入式 PCK

EXE 内嵌 PCK 时，解析包目录并逐项验证 MD5。GDSC 可按 token/opcode 恢复关键常量与调用，不必完整重建脚本语言。游戏分数或状态修改可能改变 AES key；结合场景逻辑推导运行时 key。用题目密文重新加密比对，并区分程序接受的原始 payload 与外层 `flag{}` 包装。

## RISC-V 与 VM

先确认 ISA、压缩指令和入口。UPX 脱壳后若出现自定义 VM，优先恢复 opcode、虚拟寄存器、输入长度和校验常量的关系。静态逆推出的输入应通过原程序或高忠实模拟器验证；`Good` 输出和 Flag 必须来自真实 checker 路径。
