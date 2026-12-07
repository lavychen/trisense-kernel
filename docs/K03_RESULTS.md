# K03 交付与验收结果

日期：2026-12-07（Asia/Shanghai）。**K03_STATUS：BLOCKED；K04_READY：NO。**
用户在本轮明确将目标改为 Ubuntu 24.04 的 6.8 GA，并授权更换原 K01 的官方
上游源码基线；同时要求不自动更换当前 VM 内核。因此当前 7.0 VM 的历史验收
不能代表最终 6.8 候选包的真实运行通过，所需独立 6.8 运行环境尚未提供。

| 输出项 | 当前结果 |
| --- | --- |
| BASELINE_COMMIT | `46906590083ae2998fb106543f548a769fe4edf5` |
| PACKAGE_VERSION | `0.3.0~rc3`；升级验收旧候选为同一 6.8 源码的 `0.3.0~rc2` |
| KERNEL_PACKAGE_BUILD | PASS：真实 all DEB；源码独立 DKMS build、Kbuild 与静态检查均通过 |
| TOOLS_PACKAGE_BUILD | PASS：真实 amd64 DEB；解包 CLI 版本执行与 SDK/CLI 单元测试通过 |
| PACKAGE_ARTIFACTS | `build/packages/`，最终候选及旧候选、SHA256SUMS、BUILD_INFO、独立安装/卸载脚本 |
| CHECKSUM_STATUS | PASS：四个 DEB 及交付文件的 SHA256 校验通过 |
| SOURCE_PROVENANCE | PASS（限定范围）：官方 HTTPS dsc 归档哈希、35 项重建一致性、Git tag 与 Launchpad API；dsc 签名和 Git blob 对照未完成 |
| DKMS_REGISTER_STATUS | 隔离 DKMS 注册 PASS 并已清理；真实 6.8 系统注册 BLOCKED |
| DKMS_BUILD_STATUS | PASS（构建限定）：从 rc3 DEB 解出的源码，经 DKMS 对 6.8 headers 实际 build 成功，未安装或加载 |
| DKMS_INSTALL_STATUS | BLOCKED：没有运行 6.8 的授权 VM |
| MODULE_LOAD_STATUS | BLOCKED：不在当前 7.0 内核加载 6.8 模块 |
| INSTALLED_CLI_STATUS | BLOCKED：最终包尚未在 6.8 VM 安装；解包执行将单独验证 |
| ENCRYPTED_CONNECTIVITY | BLOCKED：最终 6.8 模块尚未真实运行 |
| REINSTALL_STATUS | BLOCKED：最终 6.8 软件包需运行环境 |
| UPGRADE_STATUS | BLOCKED：需在 6.8 VM 完成 rc2→rc3 真实升级 |
| ACTIVE_INTERFACE_PROTECTION | 代码已实现；最终 6.8 运行验证 BLOCKED。旧 7.0 命名空间保护曾实际通过 |
| DKMS_REBUILD_STATUS | 最终 6.8 当前内核清理重建验收 BLOCKED；隔离构建单独记录 |
| CROSS_KERNEL_UPGRADE_STATUS | NOT_TESTED；不自动安装其他内核或重启 |
| MODULE_SIGNING_STATUS | 标准 DKMS 报本机缺 update-secureboot-policy，构建模块未签名；无私钥生成/入包，6.8 Secure Boot/MOK 部署 NOT_TESTED |
| UNINSTALL_STATUS | 最终 6.8 生命周期 BLOCKED；旧 7.0 remove 成功，重复 purge 缺陷已修复，幂等 purge 验证 PASS |
| NATIVE_ISOLATION | 最终 6.8 共存验收 BLOCKED；原 VM 模块/网络资源已恢复基线 |
| KERNEL_HEALTH | 当前 VM 旧测试日志增量无实际 Warning/Oops/Panic，taint 12288 未变；6.8 NOT_TESTED |
| RESOURCE_CLEANUP | PASS：原 trisense 包、模块及 DKMS 均不存在；宿主接口、模块集合、命名空间和 taint 恢复原状 |
| KERNEL_SOURCE_UNCHANGED | NO（相对 BASELINE，用户授权改为官方 6.8）；新导入 35 项原始文件校验 PASS，项目差异仍只在六文件补丁 |
| SDK_CORE_UNCHANGED | PASS：整个 sdk/ 与 BASELINE 逐字无差异；CLI 只调整构建版本元数据 |
| TEST_RESULTS | 见下文，构建/静态与真实运行分别记录 |
| REMAINING_RISKS | 6.8 全部必要运行验收未完成；来源签名、跨内核升级、Secure Boot、长期稳定性未完成 |
| COMMIT_ID | 本交付结果所属提交：`git log -1 --format=%H -- docs/K03_RESULTS.md`；产物另有 BUILD_INFO 中的源码提交映射 |
| K03_STATUS | **BLOCKED** |
| K04_READY | **NO** |

## 已完成的开发

标准 debhelper/dh_dkms 管理模块包生命周期，未维护另一套 DKMS 注册/删除逻辑。
`/usr/src/trisense-<version>/` 内含完整所需官方源码、最小补丁、独立 Makefile、
dkms.conf、来源及 GPLv2；DKMS 使用其指定的目标 headers，编译固定并发 2。
候选范围是 6.8 GA generic / x86_64，未绑定单个 ABI，也不要求升级到 7.0。
其他 6.8 ABI 的自动重建不构成正式运行支持声明。

tools 包安装 `/usr/bin/trisense-ctl`、最小文档、版本和所有实际链接 Go 依赖的
版权许可证，包括 wgctrl-go MIT。SDK 不另打包，核心源码保持 K02 原样。
VERSION 统一 Debian/DKMS/CLI/产物版本；保留上游模块版本 1.0.0，通过
BUILD_INFO 和 Git Commit 映射，不将其作为产品正式 V1.0。

新增四个 Make 打包入口，原有入口不安装、不加载、不改网络；默认并发 2、最大 4。
修正 preflight 在 pipefail 下使用 `head -1` 产生的偶发 SIGPIPE，行为仍为打印首行。
静态验证兼容 6.8 没有 generated/netlink 的布局，没有降低其余检查。

一键安装检查系统、架构、headers、依赖、哈希和签名限制；默认不加载模块、创建
接口或配置业务。升级/卸载保护覆盖宿主、命名及进程网络命名空间，拒绝任何现存
trisense 接口，不强制删除接口/Peer 或卸载正在使用的模块。磁盘和内存版本分别
报告；模块仍加载时始终要求显式维护窗口重载/重启，不凭同 srcversion 宣称已切换。
remove/purge 交给 apt/dpkg；保留客户文件、公共依赖和其他 DKMS/原生 WireGuard。
最小使用、降级恢复和签名部署边界见 [packaging/README.md](../packaging/README.md)。

## 源码切换与构建证据

原 K01 的 Ubuntu 7.0 源码在 6.8 headers 上因 sockaddr_inet、BLAKE2s API 和
UAPI guard 不同而失败：[原基线兼容探测](validation/k03-compat-6.8.log)。用户明确
授权改用 6.8 官方对应源码，没有手工添加密码学或数据面兼容层。
原 K01 版本、hash manifest、补丁及来源说明均保留在 [docs/upstream](upstream/)。

新固定上游为 `Ubuntu-6.8.0-155.155`，Commit
`b8921e0f3aeddc157c710f8a5e4132173a6a7687`。仅提取 35 个模块/UAPI/许可文件，
未在仓库复制完整 Linux 树。官方 orig 与发行 diff SHA256、Git tag/API 及逐文件
重建对照证据：[6.8 来源](validation/k03-provenance-6.8.log)。本机缺少签名者公钥，
dsc 签名仍未验证，Git blob 逐文件核对也未完成；正式发布前保留这两项来源要求。

6.8 headers 只下载并解包到忽略目录，没有安装 headers、kernel image 或切换内核。
`make build KDIR=<extracted-6.8-headers> JOBS=2` 成功，
[构建日志](validation/k03-build-6.8.log)保留上游编译器 frame-size 警告及缺少 vmlinux
跳过 BTF 的实际输出，未隐藏警告。[静态验证](validation/k03-verify-6.8.log)检查来源、
六文件补丁范围、ELF、189 个导入符号、模块名/alias、Family、缓存名、许可证和
`6.8.0-155-generic SMP preempt mod_unload modversions` vermagic。没有该目标的
原生模块可作完整 vermagic 对照，此限制在日志中明确记录。

[SDK/CLI 测试](validation/k03-tools-6.8-source.log)退出 0，SDK 使用的 6.8 UAPI
子集一致。未重复完整 K02 真实运行验收，也未将这些单元测试作为 6.8 运行证据。

## 最终 DEB 与独立 DKMS 构建

两个候选均来自干净源码提交 `1ae610db36cd18091b4573ddf217c5d13ca556be`，
BUILD_INFO 中 `git_dirty=false`。此提交包含所有最终模块、CLI 与打包实现；
后续提交只记录结果并完善未满足环境时的验收脚本输出。产品版本 rc3，旧升级候选
rc2 也使用相同官方 6.8 源码，未人为修改模块核心制造差异。

| 最终候选 | SHA256 |
| --- | --- |
| trisense-kernel-dkms_0.3.0~rc3_all.deb | `8e1ed730fa44608f74db3e2456049a9fc1f1b896829a9ac1b83e6ba7db1474a3` |
| trisense-tools_0.3.0~rc3_amd64.deb | `06120d1af2b497f567815ff466cee04f5d4312c9ecb45eedd1e5951329e8074d` |

交付目录 `build/packages/` 包含上述最终包、rc2 同源旧候选、SHA256SUMS、两个
BUILD_INFO、独立 scripts/install.sh / uninstall.sh、其 Python 实现和说明。
旧 7.0 候选保留在忽略目录 `build/k03-legacy-packages-7.0/`，不与当前交付混放。
[完整校验清单](validation/k03-package-SHA256SUMS.txt)。

[rc2 构建](validation/k03-package-build-6.8-rc2.log)、
[rc3 构建](validation/k03-package-build-6.8-rc3.log)均为真实 dpkg-buildpackage。
另外单独执行 [package-kernel](validation/k03-package-kernel-6.8.log) 和
[package-tools](validation/k03-package-tools-6.8.log)成功，验证新增入口。
[最终 verify-package](validation/k03-package-verify-6.8.log)通过 SHA256、元数据、
原始源码清单、补丁可应用性、GPL/MIT/链接依赖许可、maintainer guard 顺序、
解包 CLI version，并确认 DEB 无私钥、临时构建文件或开发机绝对路径。
CLI 实际输出 `trisense-ctl 0.3.0~rc3 (1ae610db36cd18091b4573ddf217c5d13ca556be)`。

从 rc3 DEB 解出 `/usr/src/trisense-0.3.0~rc3/` 后，用独立的 dkms tree、source
和 installtree，指定仅解包的 6.8 headers，执行真实 dkms add/build，结果为
`trisense/0.3.0~rc3, 6.8.0-155-generic, x86_64: built`。
[DKMS 命令记录](validation/k03-dkms-build-6.8.log)与
[make.log](validation/k03-dkms-make-6.8.log)保留。这验证软件包源码独立于 Git
工作目录完成构建；没有执行系统安装或加载，也不能替代当前运行 6.8 的 DKMS
安装/重构建验收。隔离注册已用 DKMS 正常 remove 清理，系统 DKMS 没有新注册。

标准 DKMS 在本机报告缺少 update-secureboot-policy，因此构建模块未签名；
未为此安装签名设施、生成/导入 MOK、提交私钥或降低安全策略。当前未签名候选
不能宣称通过 Secure Boot 部署。安装器及验收脚本在当前 7.0 VM 上均明确拒绝，
[目标保护检查](validation/k03-target-protection-6.8.log)确认无包安装或模块加载。

## 旧 7.0 候选的历史尝试与修复

这些证据只用于解释本轮过程，**不计为最终 6.8 候选运行 PASS**。

首次包安装触发发行版 DKMS 同时尝试当前 7.0.0-30 和最新已安装的 7.0.0-44；
后者 UDP tunnel API 已变化，构建真实失败，apt 和安装器均返回失败，没有把已解包
视为通过：[安装失败](validation/k03-install-attempt1.log)、
[DKMS 原始日志](validation/k03-dkms-unsupported-kernel.log)。

[旧运行尝试](validation/k03-runtime.log)使用独立 `/var/tmp` 交付目录、实际安装的
CLI 和 updates/dkms 模块，完成当前内核注册/构建/安装、重复安装、双 namespace
双向各 3 个 ping（0% 丢包、真实握手和 RX/TX）、活动接口保护、rc1→rc2 升级、
加载中磁盘版本提示、显式重载、DKMS 清理重构建和 remove。
随后发现：两个未在 apt 源发布的包 remove 后再次 purge，apt 报找不到包，导致
该次脚本整体 FAIL 且 finally 提前停止。未将该失败改写为 PASS。

修复为仅向 apt 传递仍有 dpkg 记录的项目包；已不存在时幂等完成，
[重复 purge 验证](validation/k03-repeat-purge.log)退出 0。随后人工执行仅本次新增
模块的正常卸载，并核对 [最终清理](validation/k03-final-cleanup.log)：模块集合、
宿主稳定接口、命名空间和 taint 全部恢复原状，包/DKMS/安装源码/模块文件、实验
密钥和独立交付目录均无残留。未清理公共依赖或操作原生 WireGuard 配置。

首次打包因枚举未下载的非链接 Go module 许可证失败，已改为收集实际链接依赖，
保留 [首次失败](validation/k03-build-attempt1.log)。无私钥进入日志或交付目录。

## 环境与剩余工作

当前明确授权的 VMware 始终运行 `7.0.0-30-generic`，未 sudo 强制加载、修改
安全策略、安装其他内核、重启或更改业务网络。新增公共依赖共 21 项，见
[完整版本清单](validation/k03-added-dependencies.log)，主要为 debhelper、dh-dkms、
dkms、mokutil 及其构建依赖；未执行 autoremove，未自动删除任何公共依赖。

要结束 K03，需要另一个明确授权且运行 6.8 的独立测试 VM，执行
[显式验收脚本](../lab/k03-runtime.py)，补齐最终包真实安装、加载、最小加密通信、
重复安装、rc2→rc3 升级与保护、当前内核 DKMS 重构建、卸载和环境恢复。
不自动将本 VM 切换到 6.8。当前交付是可审查的候选成果，停止于 K03；
跨内核升级、Secure Boot 和长期稳定性继续为 NOT_TESTED，不进入 K04。
