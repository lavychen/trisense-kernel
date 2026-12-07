# 源码来源与差异

源码仓库：<https://git.launchpad.net/~ubuntu-kernel/ubuntu/+source/linux/+git/noble>

- 标签：`Ubuntu-hwe-7.0-7.0.0-30.30_24.04.1`
- 标签对象：`51d49916f3a395a57eb2c1beac04618bd06875cc`
- Commit：`b44290cc0ccc40ae4cd2b736453a66b821021150`
- 基础 Linux 版本：7.0；发行源码包：`linux-hwe-7.0 7.0.0-30.30~24.04.1`
- 首个目标：Ubuntu `7.0.0-30-generic`，x86_64。

Commit 通过 `git ls-remote --tags` 的 peeled 引用和以下官方 API 双重核对：

<https://api.launchpad.net/devel/~ubuntu-kernel/ubuntu/+source/linux/+git/noble/+ref/refs/tags/Ubuntu-hwe-7.0-7.0.0-30.30_24.04.1>

实际获取使用对应版本的 Ubuntu 官方源码包（Git 部分克隆不受服务端支持，
文件 HTTP 接口返回 403，Git 获取超时）。发布记录：

<https://api.launchpad.net/devel/ubuntu/+archive/primary/+sourcepub/18688519>

通过该记录的 `sourceFileUrls` 操作取得 `.dsc`、`.orig.tar.gz`、`.diff.gz` 地址。
完整 URL 前缀、文件大小和 SHA256 见 `UPSTREAM_VERSION`。
两个归档均实际下载到项目外的临时目录，并与官方 HTTPS `.dsc` 的 SHA256 一致。
未验证 `.dsc` 的 OpenPGP 签名，未完成 Git blob 逐文件对照。

重建提取内容的方法：

1. 下载 `UPSTREAM_VERSION` 列出的 `.dsc` 和两个归档，核对 SHA256。
2. 从 `.orig.tar.gz` 的 `linux-7.0/` 前缀下只提取 `source_scope` 中列出的路径。
3. 从 `.diff.gz` 的统一 diff 中选取这些路径的文件段，用 `patch --batch
   --fuzz=0 -p1` 应用。此版本只有 `device.c` 和 `send.c` 两个文件段。
4. 结果即 `kernel/upstream/`；逐文件校验 `kernel/SOURCES.sha256`。

这两处发行修复属于固定 Ubuntu 上游基线，分别涉及网络命名空间退出和发送
缓冲区处理顺序。本项目保留它们，避免误用未包含目标发行修复的 Linux v7.0
文件；TRISENSE 补丁不再改变这些处理逻辑。项目中没有完整 Linux 内核树。

`kernel/upstream/` 共 37 个文件：原生 WireGuard 目录（含 generated Netlink
定义及已有自测文件）、UAPI 定义、COPYING、GPL-2.0 及 syscall exception。
实际文件范围和内容摘要以 `kernel/SOURCES.sha256` 为准。原始版权、内部 `wg_*`
标识和生成源码注释全部保留。上游已有自测未新增，常规构建未启用 DEBUG 自测。

唯一 TRISENSE 补丁为 `kernel/patches/0001-trisense-identity-and-external-build.patch`：

| 文件 | 修改及生效路径 |
| --- | --- |
| `Makefile` | 复用 `wireguard-y` 对象列表，输出 `trisense.o`/`trisense.ko`；固定 UAPI 强制预包含 |
| `main.c` | 产品加载日志及模块描述，保留原始作者、许可证和版权日志 |
| `include/uapi/linux/wireguard.h` | 仅 `WG_GENL_NAME` 从 `wireguard` 改为 `trisense` |
| `peer.c` | 仅缓存名称从 `wg_peer` 改为 `trisense_wg_peer` |
| `allowedips.c` | 仅缓存名称从 `allowedips_node` 改为 `trisense_allowedips_node` |
| `ratelimiter.c` | 仅缓存名称从 `ratelimiter_entry` 改为 `trisense_ratelimiter_entry` |

三个缓存改用公开 `kmem_cache_create` API，展开参数与原 `KMEM_CACHE` 相同：
`sizeof(struct ...)`、`__alignof__(struct ...)`、flags=0、ctor=NULL。
固定名称在 `CONFIG_DEBUG_VM` 下可能触发 `mm/slab_common.c` 的重复名称 WARN，
在禁用合并的配置下也可能与 sysfs/debugfs 注册重名，因此名称单独加产品前缀。
不改结构体、分配/释放流程或 slab 合并策略。

Kbuild 为合并对象的所有编译单元设置 `KBUILD_MODNAME="trisense"`，因此无需改
`device.c` 和 `netlink.c`：设备类型、RTNL `.kind`、接口查找及 RTNL alias 都自然
使用 `trisense`。固定 UAPI 通过其现有 include guard 避免目标内核同名头覆盖，
确保 Family `.name` 与 `MODULE_ALIAS_GENL_FAMILY` 同时使用 `trisense`。
命令编号、属性编号/语义、握手、密钥轮换、报文、密码学及数据处理逻辑不变。

模块不导出符号，内部同名函数属于各自模块；实际 MODPOST 已通过，导入符号均在
目标 Module.symvers 中。注册命名的静态隔离已实现，原生模块共存仍须 VM 运行验收。
