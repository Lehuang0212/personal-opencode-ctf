# Pwn 运行环境、代理与 initrd 陷阱

## 代理二进制协议

含地址的堆/libc 泄露常含 NUL。代理若用 `strlen` 计算响应长度，会在 NUL 截断，导致通过代理与直连结果不同。先对同一请求做直连/代理差分，再检查代理 framing、编码和长度字段。不要在被截断的地址上继续计算利用偏移。

## glibc 版本固定

题目 libc、动态 loader、libstdc++/libcrypto 必须匹配。GDB 的 libthread_db 也不能混用宿主机与题目 glibc。出现 `GLIBC_x not found`、`_dl_call_libc_early_init` 或 SIGSYS 时，先检查 loader 和全部依赖，而不是修改 EXP。Docker 可固定用户态环境。

## 内核 initrd 复现

普通用户解包包含 `/dev/null`、`/dev/console` 的 cpio 时会出现 `mknod: Operation not permitted`。题目 init 若挂载 devtmpfs，可保留警告并验证 init/busybox 存在后继续；一键脚本不能因 set -e 直接退出。每次使用唯一目录，避免递归删除。

内核 EXP 应从非 root 用户启动，记录 uid/euid、漏洞原语、提权后的 root 证明和真实 Flag 来源。仅 root shell 中读取 Flag 不算利用成功。
