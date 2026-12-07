# 源码来源与最小派生修改

K03 于 2026-12-07 根据用户明确授权，将原 K01 的 Ubuntu 7.0 基线切换为
Ubuntu 24.04 的成熟 6.8 GA。当前原始源码不再等同 K01；没有声称 K01 的运行
PASS 能覆盖新基线。旧版本、校验清单、命名补丁及说明保存在 `docs/upstream/K01_*`，
完整旧源码可由项目 Commit `46906590083ae2998fb106543f548a769fe4edf5` 获取。

当前上游：Ubuntu Kernel Team `linux 6.8.0-155.155`。

- Git：<https://git.launchpad.net/~ubuntu-kernel/ubuntu/+source/linux/+git/noble>
- Tag：`Ubuntu-6.8.0-155.155`
- Tag object：`be6aa0d1436dc89187ac35f99edd6ea1cfdc2271`
- Commit：`b8921e0f3aeddc157c710f8a5e4132173a6a7687`
- 目标：Ubuntu 24.04 / amd64 / `6.8.0-155-generic`，运行验收尚未完成。

Commit 通过 Git peeled tag 和 Launchpad API 双重核对：
<https://api.launchpad.net/devel/~ubuntu-kernel/ubuntu/+source/linux/+git/noble/+ref/refs/tags/Ubuntu-6.8.0-155.155>

使用官方 HTTPS sourcefiles 下载 `.dsc`、`.orig.tar.gz`、`.diff.gz`：
<https://launchpad.net/ubuntu/+archive/primary/+sourcefiles/linux/6.8.0-155.155/>
具体文件大小、SHA256、来源和发行补丁路径见 `UPSTREAM_VERSION`。
两个归档 SHA256 与官方 HTTPS `.dsc` 完全一致；本地无签名者公钥，尚未完成
`.dsc` OpenPGP 签名验证，也未逐 Git blob 对照。正式发布前须补足来源验证。

只从 orig 归档提取 `drivers/net/wireguard/**`、UAPI、COPYING、GPL-2.0 和
Linux-syscall-note，再从发行 diff 选择 `distribution_diff_scope` 列出的七个文件段，
使用 `patch --batch --fuzz=0 -p1` 应用。这些是官方发行修复，原样保留；不自行
更改其中的密码学、报文、握手、密钥轮换、AllowedIPs 或数据面。
仅提取上述范围，仓库没有完整 Linux 内核树。35 个原始文件逐字由
`kernel/SOURCES.sha256` 校验；6.8 版本没有后来的 generated/netlink 源文件。

`kernel/upstream/` 在本次授权导入后保持原样。产品修改只通过
`kernel/patches/0001-trisense-identity-and-external-build.patch` 表达，应用到
`build/module/`，只改变以下六个文件：

| 文件 | TRISENSE 修改 |
| --- | --- |
| Makefile | 复用原 wireguard-y 对象列表，输出 trisense.ko，强制预包含固定 UAPI |
| main.c | 产品日志、描述，保留原作者、GPLv2 及模块版本 |
| include/uapi/linux/wireguard.h | Family 字符串改为 trisense |
| peer.c | 缓存名增加 trisense 前缀 |
| allowedips.c | 缓存名增加 trisense 前缀 |
| ratelimiter.c | 缓存名增加 trisense 前缀 |

缓存展开仍使用相同 sizeof、alignof、flags=0、ctor=NULL。内部 wg_* 标识保留；
KBUILD_MODNAME 自然提供 RTNL kind、type、查找和 alias。命令、属性编号及行为
与官方 6.8 上游一致；SDK 使用的 UAPI 子集已核对，无需修改 SDK 核心。
新的原始源码对旧 K01 的差异全部来自官方基线切换，不是手工移植密码学 API。

6.8 真实 ELF 编译及静态检查已通过，详见 `docs/K03_RESULTS.md`；这些结果不能
代替独立 6.8 VM 的模块加载、原生共存、加密通信和软件包生命周期验收。
