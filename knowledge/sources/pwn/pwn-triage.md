# Pwn 分诊与稳定利用

## 环境固定

识别 ELF 架构、位数、动态链接器、libc、Dockerfile 和运行用户。checksec 记录 NX、PIE、RELRO、Canary、Fortify 和 Stripped。优先使用题目容器；远端与本地偏移、libc、stdout 缓冲和环境变量可能不同。

## 最短路径

运行程序建立输入输出状态机，再检查栈溢出、格式化字符串、整数错误、UAF、double free、越界和菜单生命周期。ret2win、直接 Flag 函数和已有 shell 路径优先于复杂 ROP。对输入长度、分隔符、EOF 和交互提示建立精确模型。

## 栈利用

用循环模式或调试器确认覆盖偏移，不依赖估算。泄漏与写入分开验证。ret2libc 先稳定控制 RIP，再泄漏可识别 libc 地址，最后计算 system/execve 和字符串地址。注意栈对齐，必要时插入 ret。SROP 需要可控 rax、sigreturn 和足够长的 frame。

## 格式化字符串

先确认可控参数位置和输入回显，再选择任意读、任意写或 GOT 劫持。每次 payload 都验证地址、长度和字节计数。远端无回显时不要沿用依赖输出的同一脚本。

## 堆利用

记录每次分配、释放和编辑后的 chunk 状态。glibc 版本决定 tcache、safe-linking 和 hooks 可用性。UAF/double free 需要对象生命周期证据，不能只看菜单名称。泄露 heap/libc 与写原语分开闭环。

## 远端适配

本地成功后只改变必要参数。保留远程指纹、libc 偏移和超时设置。pwntools 脚本参数化 HOST/PORT，使用明确的 sendafter/sendlineafter，输出候选及原始上下文，并独立重放一次。
