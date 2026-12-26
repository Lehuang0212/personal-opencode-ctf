# SQLite 盲注与 Java Connector/J 反序列化

## SQLite 反斜杠转义误区

SQLite 不把反斜杠当作字符串转义。服务端若把单引号替换为 `\'`，反斜杠成为普通字符，单引号仍可闭合字符串。先用内存 SQLite 验证精确 SQL，再构造闭合与注释。

禁用小字符串字面量时，可利用布尔错误差分：`CASE WHEN cond THEN abs(-9223372036854775808) ELSE 0 END` 在真分支产生 integer overflow。字符提取可用 `CAST(hex(hex(substr(x,i,1))) AS INTEGER)` 生成数值比较。提取凭据后重新走真实登录和授权路径，不把注入本身当作 Flag 闭环。

## Java getObject 反序列化链

审计 JDBC 参数拼接时同时检查连接 Properties。若用户 Map 被写入连接属性，关注 `autoDeserialize=true` 与查询返回 blob 的 `getObject`。SQL 注入 UNION 可控制 blob，但还需满足列数、类型和认证。

常见 gadget 链：Jackson `POJONode.toString` 序列化被 Spring `JdkDynamicAopProxy` 代理的 `Templates`，进而调用 `TemplatesImpl.newTransformer` 触发 translet。JDK 版本和 SecurityManager 决定可用性，必须实际编译、序列化和触发。

代理响应限制可结合 Range 头读取大对象；heapdump 每次是否重新生成、GC live 参数和快照偏移稳定性都要实测。RCE 后通过真实目标文件和独立回读完成闭环，本地合成 Flag 只算 proof。
