# K03 交付与验收结果

日期：2026-12-07（Asia/Shanghai）。**K03_STATUS：PASS；K04_READY：YES。**
本次在用户明确授权的独立 VMware `wg-test` 完成最终 DEB 的真实安装、模块加载、
双 Namespace 加密通信、重复安装、真实 rc2→rc3 升级、卸载与最终重新安装。
先发现 6.8.0-124 的实际 ABI 不兼容；用户随后单独授权测试机安装官方 155 内核及正常重启，
最终全部适用门禁在 `6.8.0-155-generic` 真实通过。开发机仍运行 7.0，未重启或更换内核。

| 输出项 | 最终结果 |
| --- | --- |
| BASELINE_COMMIT | `bfab207eb107b8ce3a580f3a116c7b6ec92a7e3d` |
| SSH_CONNECTIVITY | PASS：现有 `id_ed25519_devbox` 密钥认证，正常 `sudo -n`；未改 SSH 配置 |
| TEST_HOST | `ts1@10.10.11.214` / `wg-test` / VMware / x86_64 |
| TEST_HOST_OS | Ubuntu 24.04.3 LTS |
| RUNNING_KERNEL | `6.8.0-155-generic`；初始为 `6.8.0-124-generic` |
| TARGET_KERNEL | `6.8.0-155-generic`，Ubuntu GA；未扩大内核系列或发行版支持 |
| PACKAGE_VERSION | `0.3.0~rc3`；升级来源是本轮开始前已存在的真实 `0.3.0~rc2` DEB |
| PACKAGE_SHA256_STATUS | PASS：开发机与测试机均验证原始 SHA256SUMS；两个正式 rc3 DEB 未重建、未改动 |
| PACKAGE_INSTALL_STATUS | PASS：APT/DPKG 安装两个 rc3 DEB，依赖满足；124 的失败尝试单独保留 |
| DKMS_BUILD_STATUS | PASS：软件包自动对实际运行 155 内核构建，并从已安装源码清理重构建成功 |
| DKMS_INSTALL_STATUS | PASS：`trisense/0.3.0~rc3, 6.8.0-155-generic, x86_64: installed`，depmod 正常 |
| MODULE_LOAD_STATUS | PASS：正常 `modprobe trisense`；选中 `updates/dkms/trisense.ko.zst`，vermagic 与运行内核及原生模块一致 |
| RTNL_LINK_TYPE_STATUS | PASS：接口 `info_kind=trisense` |
| NETLINK_FAMILY_STATUS | PASS：Family `trisense`，Version 1；首次查询 ID 39，原生 `wireguard` ID 38 |
| CLI_RUNTIME_STATUS | PASS：安装的 `/usr/bin/trisense-ctl` 完成创建、查询、启停、删除、Peer 配置/更新/回读；不使用 wg/wg-quick |
| NATIVE_COEXISTENCE | PASS：原生 WireGuard 同时创建，Family 独立；CLI 对原生接口的 up/down/delete 均拒绝，接口及原生模块磁盘哈希未变 |
| ENCRYPTED_CONNECTIVITY | PASS：旧包、升级后、rc3 重装后、最终重新安装后均双向真实 Ping，分别 3/3、0% 丢包 |
| HANDSHAKE_STATUS | PASS：每轮新密钥完成真实握手；最终为 `2026-12-07 11:53:30 +08:00` |
| TRAFFIC_COUNTER_STATUS | PASS：双端 RX/TX 均非零并增长；最终 A RX 860→1116、TX 948→1204，B RX 948→1204、TX 860→1116（Bytes） |
| PACKAGE_REINSTALL_STATUS | PASS：真实 APT `--reinstall`，rc2 与 rc3 均无 DKMS 冲突；rc3 重装后加载及加密通信通过 |
| PACKAGE_UPGRADE_STATUS | PASS：现有 rc2→rc3 的真实 DPKG 版本升级；旧 DKMS 注销，新版本构建/安装成功，显式重载后通信通过 |
| PACKAGE_UNINSTALL_STATUS | PASS：remove/purge、幂等 purge；包、DKMS 注册、安装源码、模块文件及 CLI 均移除，原生 WireGuard 不受影响 |
| FINAL_INSTALL_STATUS | PASS：卸载后重新安装最终 rc3，再次 DKMS 构建/安装、modprobe、CLI 与最小通信均通过；最终保留安装 |
| KERNEL_HEALTH | PASS：运行前后日志增量无实际 Warning/Oops/Panic；taint 0→12288，仅外部模块 O(4096) 与未信任签名 E(8192) |
| RESOURCE_CLEANUP | PASS：无实验接口、Namespace、业务路由、临时密钥/配置；宿主地址/路由恢复基线；最终模块引用数 0 |
| REMAINING_RISKS | 124 ABI 已知不兼容；Secure Boot/MOK 强制签名、跨内核升级、长期稳定性未验收；原持久默认路由与初始运行路由不同，见下文；既有来源签名核验事项仍保留 |
| COMMIT_ID | 本结果所属提交用 `git log -1 --format=%H -- docs/K03_RESULTS.md` 获取；DEB 来源映射保持原 BUILD_INFO |
| K03_STATUS | **PASS** |
| K04_READY | **YES**（仅就绪标识，本轮未进入 K04） |

## 独立测试机与最终运行证据

[预检](validation/k03-final-preflight-6.8.0-155.log)：4 vCPU（Xeon E5-2690 v3）、
3.8 GiB RAM、约 39 GiB 可用根磁盘；当前内核 Headers、DKMS 3.0.11、GCC 13、Make 4.3 可用。
正常 sudo 具备 CAP_SYS_MODULE 与 CAP_NET_ADMIN；modules_disabled=0；Lockdown 为
`[none] integrity confidentiality`，无 CONFIG_MODULE_SIG_FORCE。mokutil 报 EFI variables
不受支持，未启用或验收 Secure Boot/MOK 强制签名，未关闭安全机制。

[传输与逐文件校验](validation/k03-final-transfer.log)记录 SCP 独立目录、包名、版本、架构和
全部 SHA256。复用现有有效 DEB，不依赖开发机源码、Go、wg 或 wg-quick。
原产物 BUILD_INFO 的 `runtime_validated_target=null` 是构建时状态，保持原样；本文件及本次日志
提供之后的真实运行映射，软件包源码提交仍为 `1ae610db36cd18091b4573ddf217c5d13ca556be`。
本轮没有修改 kernel/、sdk/、cmd/、打包实现、Makefile 或 VERSION，没有重建 DEB。

[完整 155 运行日志](validation/k03-final-runtime-6.8.0-155.log)真实退出 0，19 项脚本结果均 PASS。
自动安装、同版本重装、rc2→rc3 升级、维护窗口显式重载、已安装源码 DKMS remove/build/install、
remove/purge 和卸载后最终重新安装均执行真实命令。没有手工 insmod 或复制 ko。
活动 Namespace 内 trisense 接口使安装器、卸载器及直接 dpkg 删除均返回拒绝；这是预期保护，
日志中的这几条失败不是验收失败。模块仍加载时升级只更新磁盘并报告 RELOAD_REQUIRED；
之后显式卸载/加载才验收新包运行，不凭同 srcversion 宣称已更新内存模块。
rc2 是前次交付已真实构建的 6.8 旧候选，与 rc3 内核源码相同；本轮没有制造旧包或改版本冒充升级。

每轮只使用 `tri-k03-a/b`，临时 veth Underlay `192.0.2.0/30`、隧道 `198.18.0.0/30`；
正式安装的 CLI 生成密钥、配置 Peer/Endpoint/AllowedIPs 并完成更新与查询。
最终 Endpoint 为 `192.0.2.2:43202` / `192.0.2.1:43201`，AllowedIPs 分别为
`198.18.0.2/32` / `198.18.0.1/32`。每轮双向各 3 个隧道 Ping 全部成功，随后各 1 个 Ping
验证计数继续增长。只记录公钥和公开状态，临时私钥只写入 0700 目录的 0600 文件，完成后清除。

运行前后 dmesg SHA256：`e891378841bfb8bf803feff99294f3c04880d0e5f0cf483c8c2e448b74968ecf` →
`cbc6542ab3b016f883208afd9d6fe4244c6153c04de5454c3164a694c38edc45`。
日志完整增量保留于上述运行记录；只出现正常模块加载信息、外部/未信任签名 taint。
上游 frame-size 编译警告和缺 vmlinux 跳过 BTF 保留于最终 DKMS make.log，不与运行 Warning 混淆。
卸载阶段确认模块集合、Family、宿主接口、Namespace 和 slab 活动引用恢复原状；SLUB 的惰性别名元数据
不视为活动资源泄漏。最终重新安装并复查通信后清理全部实验资源，保留 trisense 及必要依赖，模块引用为 0。

## 实际问题、环境切换与恢复

初始运行 `6.8.0-124-generic`。真实 rc2 安装自动 DKMS 构建失败；又独立尝试正式 rc3，
[完整 rc3 安装及 make.log](validation/k03-final-rc3-install-6.8.0-124.log)证明
`device.c:436: struct pernet_operations has no member named exit_rtnl`。
124 headers 只提供 exit_batch_rtnl，与冻结的官方 155 源码不兼容。
[124 首次尝试](validation/k03-final-runtime-6.8.0-124.log)与
[失败安装清理](validation/k03-final-cleanup-6.8.0-124.log)保留；未加载模块，taint 为 0，dmesg 增量为空。
没有手工修改上游、命名空间退出逻辑或数据面来适配 124。124 不计为运行支持或 PASS。

用户在明确列出内核切换/重启影响后，单独答复“授权测试机安装 155 并正常重启，继续 K03”。
[APT 安装](validation/k03-final-authorized-kernel-install.log)官方 155 image/modules/headers，保留 124，
使用默认启动项正常重启，未手改启动配置；[重连证据](validation/k03-final-authorized-reboot.log)
记录 boot ID 从 `9deefab0-9dca-4379-b4d5-06d1890b621b` 变为
`4135399b-5c47-42a9-9f9b-7f22655f747e`，运行内核确为 155。没有重启开发机。

依赖安装首次因旧 APT 索引的镜像 404 失败，刷新索引后正常安装，保留
[初次输出](validation/k03-final-dependencies.log)及[重试](validation/k03-final-dependencies-retry.log)。
该次安装触发系统 needrestart 重启 networkd，使已有持久配置重新应用默认路由
`ens192 → 2.2.2.1`；系统同时报告 fwupd-refresh 服务启动失败，与 trisense 构建失败不同。
已明确记录这一副作用，并仅恢复最初观察到的默认路由 `ens160 → 10.10.11.220`，没有改物理地址、
防火墙或持久网络配置。正常重启也会应用原持久配置，重启后再次恢复初始运行路由再建立验收基线；
[恢复与网关 Ping](validation/k03-final-route-restoration.log)保留。后续安装均使用 NEEDRESTART_MODE=l，
只列出待重启服务。155 验收期间宿主地址和 IPv4/IPv6 全表路由均逐项与基线一致。
原有持久网络配置仍未更改，今后管理员重启网络服务/测试机时需要知晓这一既有差异。

## 最终保留与阶段边界

测试机最终保留 rc3 两个包、155 的 DKMS installed 状态和已加载且引用为 0 的 trisense；
可信交付文件保留在 `/home/ts1/trisense-k03-packages-0.3.0-rc3/`，含原 SHA256SUMS、BUILD_INFO、
安装/卸载入口及真实旧 rc2 升级来源。临时交付副本、验收 harness、Namespace、接口和业务密钥清理。
[最终现场记录](validation/k03-final-installed-state.log)与
[最终 DKMS 构建日志](validation/k03-final-dkms-make-6.8.0-155.log)提供安装与清理证据。

正式验证范围为 Ubuntu 24.04 / x86_64 / `6.8.0-155-generic`；124 已知不兼容，其他 ABI 不由本次结果推定。
Secure Boot/强制签名、跨内核升级、长期稳定性保持 NOT_TESTED；已有 dsc 签名和 Git blob 来源核验限制
保留在下文，未新增审计门禁或宣称生产部署通过。完成并停止于 K03，未运行 K04 吞吐/PPS、未访问 Proj。

## 前次交付的开发与构建记录（保留历史证据）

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
未为此安装签名设施、生成/导入 MOK、提交私钥或降低安全策略。开发机当时生成的未签名模块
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

## 开发机隔离边界

开发机保持 `7.0.0-30-generic`，本轮只进行源码/产物读取、SSH/SCP 和验收记录；
未安装 trisense、加载模块、切换内核、重启或修改开发机网络。SDK 核心与本轮 BASELINE 逐字一致。
前次开发阶段的公共依赖记录仍见 [历史清单](validation/k03-added-dependencies.log)。
