# K03.1 多 Ubuntu 源码基线与统一 DKMS 结果

日期：2026-12-07（Asia/Shanghai）。**K03_1_STATUS：PASS；K04_READY：YES。**
这是独立兼容性扩展。K03 已通过的完整验收和 `docs/K03_RESULTS.md` 保持原样；
本轮未重新运行完整 K03 矩阵，没有切换运行内核、重启或进入 K04。

## 最终输出

| 输出项 | 最终结果 |
| --- | --- |
| BASELINE_COMMIT | `8c17f148bd8736c12d4ffdf910c1675487566abb` |
| UPSTREAM_BASELINES | Jammy linux 5.15.0-208.218；Jammy linux-hwe-6.8 6.8.0-151.151~22.04.1；Noble linux 6.8.0-124.124、6.8.0-155.155；Noble linux-hwe-7.0 7.0.0-30.30~24.04.1 |
| SOURCE_PROVENANCE | PASS：官方源码归档 SHA256 对照 HTTPS DSC、官方 Git tag/API commit、逐文件 manifest；DSC 签名公钥缺失和 Git blob 逐文件对照限制仍保留，见下文 |
| SOURCE_SELECTOR_STATUS | PASS：精确目标 release + 真实 Headers + Ubuntu 源版本签名 + 源码包 changelog + 系列/ABI/flavor/架构；离线、不选最近 ABI、不回退原生 WireGuard |
| BRANDING_PATCH_SUMMARY | 6.8 三条目复用原补丁；7.0 逐字复用 K01 补丁；5.15 仅调整 main.c 的 mod_init/mod_exit 与 peer.c 行号上下文。每个补丁只改原有六文件的构建/产品/缓存命名 |
| CORE_DATAPATH_UNCHANGED | YES：每个官方快照只应用命名和外部构建补丁；加密、握手、报文、密钥轮换、AllowedIPs 算法、Namespace/RTNL/RCU 和核心数据面未手改 |
| SDK_UNCHANGED | YES：sdk/、cmd/ 相对 BASELINE 逐字不变；29 个 SDK 实际使用的 UAPI 常量在五快照均一致；原有 SDK/CLI 测试通过 |
| JAMMY_5_15_BUILD | BUILD_PASS：5.15.0-208-generic，真实官方 Headers |
| JAMMY_HWE_6_8_BUILD | BUILD_PASS：6.8.0-151-generic，真实官方 Headers |
| NOBLE_6_8_124_BUILD | BUILD_PASS：6.8.0-124-generic，测试机现存真实 Headers |
| NOBLE_6_8_155_BUILD | BUILD_PASS：6.8.0-155-generic，真实官方 Headers |
| NOBLE_HWE_7_0_BUILD | BUILD_PASS：7.0.0-30-generic，开发机现存真实 Headers |
| DKMS_MATRIX | DKMS_PASS：五个目标均从最终 rc4 DEB 解包，在独立 sourcetree/dkmstree/installtree 实际 add/build，状态 built；155 另完成正式包升级安装，7.0 完成正式安装及卸载 |
| UNKNOWN_KERNEL_HANDLING | PASS：真实 7.0.0-44 Headers 被拒绝；直接 DKMS build=77；隔离 autoinstall=0 且明确 skipped；现有五个构建不变；开发机真实 APT 同时安装当前 30、明确跳过 44 并成功配置 |
| PACKAGE_VERSION | `0.3.0~rc4` |
| PACKAGE_BUILD_STATUS | PASS：两个最终 DEB，真实 dpkg-buildpackage 和 verify-package；构建来源 `f9be108a454b7c9e997b89f6b8e1a43337dab305`，git_dirty=false |
| RC3_TO_RC4_UPGRADE | PASS：测试机原有真实 rc3→最终 rc4，标准 APT/dh_dkms；没有重造 rc3、降级或重跑完整 K03 |
| HOST_155_RUNTIME | RUNTIME_PASS：已安装 DKMS 模块/CLI，明确维护重载后验收；最终保留 rc4、155 installed、模块引用 0 |
| HOST_124_RUNTIME | NOT_TESTED：image/modules/headers 均保留；本轮只构建和 DKMS，不切换或重启。运行验收若要切换，仍需单独授权 |
| HOST_7_0_RUNTIME | RUNTIME_PASS：正常 sudo 可用后，安装最终 rc4、选择 7.0 官方快照、最小加密通信；完成后 purge 本轮包、移除新增模块，恢复原无 TRISENSE 安装状态 |
| ENCRYPTED_CONNECTIVITY | PASS：155 和 7.0 各双向 3/3 Ping、0% 丢包，真实新密钥握手，双端 RX/TX 非零且继续增长；原生 WireGuard 并存且 CLI 拒绝修改其接口 |
| KERNEL_HEALTH | PASS：两机日志增量无实际 Warning/Oops/Panic 等异常；taint 均为基线 12288→12288，没有新增异常 taint |
| RESOURCE_CLEANUP | PASS：实验 Namespace/接口、临时密钥清除；宿主地址和 IPv4/IPv6 全表路由与基线完全一致；独立 DKMS 注册清理；开发机包/源码/模块无残留，测试机只保留授权安装与交付包 |
| REMAINING_RISKS | Jammy 运行 NOT_TESTED；124 运行 NOT_TESTED 且旧 ABI 缺少后续系统安全修复；未知未来 ABI 不支持；Secure Boot 强制签名、长期稳定性、跨内核重启未测试；DSC 签名和 Git blob 来源核验限制；rc3 直接 dpkg 升级的旧 prerm 顺序限制 |
| COMMIT_ID | 最终结果提交由 `git log -1 --format=%H -- docs/K03_1_RESULTS.md` 获取；软件包来源固定为上述 f9be108，不随结果记录提交重建 |
| K03_1_STATUS | **PASS**：全部必要构建、DKMS、155 升级及有权限的 7.0 最小运行已通过；未要求的运行环境未冒报 |
| K04_READY | **YES**：保留既有就绪标识；未执行 K04 |

## 官方来源与固定快照

| Ubuntu / 源码包版本 | 官方 Git Tag | Commit SHA | 文件与来源记录 |
| --- | --- | --- | --- |
| Jammy linux 5.15.0-208.218 | Ubuntu-5.15.0-208.218 | e0fc2dd84047c26bdbd2ebf50772aac2ab38bd79 | kernel/baselines/jammy-515/{UPSTREAM_VERSION.json,SOURCES.sha256,source.dsc} |
| Jammy linux-hwe-6.8 6.8.0-151.151~22.04.1 | Ubuntu-hwe-6.8-6.8.0-151.151_22.04.1 | 6545870c85a076e2113079d64f31b8737e058341 | kernel/baselines/jammy-68/{UPSTREAM_VERSION.json,SOURCES.sha256,source.dsc} |
| Noble linux 6.8.0-124.124 | Ubuntu-6.8.0-124.124 | 97d6d07ae111bd2656537f792bae578399e75c7a | kernel/baselines/noble-124/{UPSTREAM_VERSION.json,SOURCES.sha256,source.dsc} |
| Noble linux 6.8.0-155.155 | Ubuntu-6.8.0-155.155 | b8921e0f3aeddc157c710f8a5e4132173a6a7687 | 原 UPSTREAM_VERSION、kernel/SOURCES.sha256，原目录逐字保留 |
| Noble linux-hwe-7.0 7.0.0-30.30~24.04.1 | Ubuntu-hwe-7.0-7.0.0-30.30_24.04.1 | b44290cc0ccc40ae4cd2b736453a66b821021150 | kernel/baselines/noble-70/{UPSTREAM_VERSION.json,SOURCES.sha256}，原 K01 记录仍在 docs/upstream/ |

Jammy 两基线来自当前官方 Published 源码（5.15 sourcepub/19016837；6.8 HWE
sourcepub/18957994），对应 Headers 可获取。新增源码只提取 WireGuard、UAPI、COPYING 和
两份许可；三次官方 orig + 发行 diff 重建均以 DSC SHA256 校验。7.0 快照另逐文件与
实际历史 Git Commit 中的 K01 导入对照一致。总共 177 份源码/许可文件通过 manifest。
未将完整 Linux 树、源码归档或 Headers 加入仓库，下载与解包均在忽略的 build/。

证据：[下载](validation/k03.1/source-fetch.log)、[范围重建](validation/k03.1/source-import.log)、
[Noble Git tag](validation/k03.1/noble-124-git-tag.log)、[Jammy Git tags](validation/k03.1/jammy-git-tags.log)、
[最终逐字检查](validation/k03.1/source-identity-final.log)。
新增 DSC 的 gpgv 均因缺少签名者公钥返回 2，未声称 GPG 验签成功；完整
[验签输出](validation/k03.1/dsc-signatures.log)保留。155/7.0 的既有来源限制保持原记录，
本轮也没有完成新增快照的 Git blob 逐文件对照。此来源完整性结果不等于正式供应链签名认证。

## 真实 Headers、静态检查与独立 DKMS

| 目标 | Kbuild/静态验证 | 最终 DEB 独立 DKMS | 本轮运行 |
| --- | --- | --- | --- |
| 5.15.0-208-generic / Jammy | [BUILD_PASS](validation/k03.1/jammy-515-build.log) | [DKMS_PASS](validation/k03.1/jammy-515-dkms.log) | NOT_TESTED：无 Jammy 环境 |
| 6.8.0-151-generic / Jammy HWE | [BUILD_PASS](validation/k03.1/jammy-68-build.log) | [DKMS_PASS](validation/k03.1/jammy-68-dkms.log) | NOT_TESTED：无 Jammy 环境 |
| 6.8.0-124-generic / Noble | [BUILD_PASS](validation/k03.1/noble-124-build.log) | [DKMS_PASS](validation/k03.1/noble-124-dkms.log) | NOT_TESTED：不切换/重启 |
| 6.8.0-155-generic / Noble | [BUILD_PASS](validation/k03.1/noble-155-build.log) | [DKMS_PASS](validation/k03.1/noble-155-dkms.log) | RUNTIME_PASS |
| 7.0.0-30-generic / Noble HWE | [BUILD_PASS](validation/k03.1/noble-70-build.log) | [DKMS_PASS](validation/k03.1/noble-70-dkms.log) | RUNTIME_PASS |

每行均实际检查源码选择、六文件补丁范围、模块名、两个 aliases、目标 vermagic、目标
Module.symvers 对应的全部导入符号、没有意外符号导出，以及本地 UAPI 的强制包含。
五项最终 DEB 源码 DKMS 均使用 `--kernelsourcedir` 指定真实 Headers，JOBS=2；
完整编译输出分别在相邻的 `*-dkms-make.log`，汇总见
[最终 DKMS 矩阵](validation/k03.1/dkms-matrix-final.log)。
DKMS 对 7.0 使用原生压缩约定 `.ko.zst`，验证先用 modinfo 读取，再解压检查导入符号。

124 Headers 来自测试机现存安装的只读复制；155 来自已保留的官方解包；7.0 来自开发机
已安装 Headers；Jammy Headers 通过官方 Ubuntu archive 获取并记录
[SHA256](validation/k03.1/headers-fetch.log)。没有使用模拟 Headers 或伪造构建结果。
Jammy 6.8 HWE 要求 GCC 12，本机原先缺少，已通过 APT 下载并仅解包到 build/，
[工具链记录](validation/k03.1/toolchain-download.log)保留；没有系统安装编译器。
5.15 在本机 GCC 13 下编译，真实编译器差异警告保留，不将它作为 Jammy 运行证据。
上游栈帧警告、缺 vmlinux 跳过 BTF 同样保留，不与运行内核 Warning 混淆。

[UAPI 检查](validation/k03.1/uapi.log)通过编译每快照的 C 枚举/宏，与 SDK 实际依赖的
Go unix 常量逐个比较，29 项完全一致，Version=1、KeyLen=32。
[SDK/CLI 既有测试](validation/k03.1/tools-tests.log)通过，源码未修改。

初次 5.15 复用 6.8 补丁因 mod_init/mod_exit 上下文不同而拒绝；随后只增加对应命名补丁。
初次验证器遇到 patch 的 `.orig` 备份文件，已使用精确行号与禁止备份选项解决。
初次独立 DKMS runner 把 7.0 的产物固定当 `.ko` 导致断言失败，实际 DKMS 已 built；
改为检查真实 `.ko.zst` 后，对最终包重新完成全部五项矩阵。
历史尝试记录保留，最终判断取各行最终日志，不把 runner 的失败写成 PASS。

## Selector、未知 ABI 与 APT

清单只允许五个精确目标。当前构建机器的内核只用于默认 KDIR，选择依据是目标 Headers，
DKMS 传入 release 必须与 UTS_RELEASE 一致；还检查 Ubuntu CONFIG_VERSION_SIGNATURE、
X86_64/64BIT/MODULES 和 Headers changelog 的源包名/版本/Ubuntu series。
不依据 LINUX_VERSION_CODE、不下载源码、不开发兼容插件或 Namespace/RCU 兼容层。
[真实 Headers 正负检查](validation/k03.1/selector.log)验证五目标、release 不匹配拒绝和真实
7.0.0-44 拒绝。[最终 preinst 同源代码检查](validation/k03.1/package-preinst-selector.log)
也用真实 30/44 Headers 验证接受/拒绝，没有伪造运行内核。

[未知 DKMS build](validation/k03.1/unknown-dkms-build.log)返回 77，明确报无验证快照；
[真实隔离 autoinstall](validation/k03.1/unknown-dkms-autoinstall.log)输出 skipped 并返回 0，
未知模块未产生、已有五个 built 状态完全不变。之后正常 DKMS remove 清理隔离注册，
[清理记录](validation/k03.1/dkms-isolated-cleanup.log)保留。
开发机真实 APT 安装同时处理当前 30 和已安装的最新 44：30 安装成功，44 明确报告
SOURCE_SELECTOR=UNSUPPORTED、BUILD_EXCLUSIVE、Skipped，APT 仍配置成功。
这验证了实际 dh_dkms/common.postinst 跳过路径；没有另外安装/升级 44 内核包。
未知内核可以正常完成系统内核包的 DKMS 钩子，但没有 TRISENSE 模块；不等于 TRISENSE 安装成功，
客户启动未知内核前必须取得新的兼容包。已知目标的实际编译失败仍使包配置失败并保留日志。

安装入口在 APT 前解包新包，运行新 selector；当前未知时直接拒绝，尚未调用旧 prerm。
rc4 的 preinst 检查目标，prerm 在未来升级删除旧模块前再核对当前内核。
rc3 的旧 prerm 会先于新 preinst 执行，因此直接 dpkg 升级 rc3 无法追溯保护；本轮真实升级
使用交付的安装入口。不会自动替换原生 WireGuard、忽略未知构建或自动更改启动内核。
详细支持边界见 [KERNEL_SUPPORT](KERNEL_SUPPORT.md)。

## 固定软件包与交付目录

| 最终软件包 | SHA256 |
| --- | --- |
| trisense-kernel-dkms_0.3.0~rc4_all.deb | b01f4f0da5dac8028e1a9db817024534ac95e42ead074943eac605885ecb1041 |
| trisense-tools_0.3.0~rc4_amd64.deb | 0fd448bcd57aa030e6fa09dfb750ccde16b5d0bb53190a24f647d240b26a0be4 |

最终 [构建](validation/k03.1/package-final-build.log)、[检查](validation/k03.1/package-final-verify.log)、
[BUILD_INFO](validation/k03.1/BUILD_INFO_rc4.json)对应同一批实际运行和五项 DKMS 验证的产物。
软件包源码提交 f9be108 的 Git 状态干净；之后的提交仅记录结果和支持状态，不重建这两个包。
前次 preliminary 包构建日志中的 git_dirty=true 不属于最终产物；最终记录为 false。
独立交付目录是 `build/k03.1/delivery/`，仅含两 DEB、BUILD_INFO、SHA256SUMS 及原有安装/卸载入口。
`build/packages/` 也保留最终包和原 rc3/rc2，旧包未改动。正式安装/构建不下载上游源码。
SDK/CLI 仅产品版本元数据变化，核心仍保持 K02。

测试机逐文件 [传输校验](validation/k03.1/host155-transfer.log)通过，最终保留可信交付目录
`/home/ts1/trisense-k031-rc4/`。源码、全部快照/补丁/来源、GPLv2/syscall exception
随 DKMS 包保留；工具包继续保留 SDK/CLI、wgctrl-go 和实际链接 Go 依赖许可证。

## 两机最小运行、健康与最终状态

[155 预检](validation/k03.1/host155-preflight.log)确认原 rc3 及 DKMS installed，模块引用 0，
124 的 image/modules/headers 仍保留。使用测试机原有正常 sudo，执行新 K03.1 最小 harness，
只复用旧 harness 的连通性/现场核对函数，没有调用旧 K03 main 或完整矩阵。
[155 完整日志](validation/k03.1/host155-runtime.log)记录真实 rc3→rc4、APT/dh_dkms、
磁盘/内存版本区别、显式 modprobe -r/modprobe、实际源码选择 noble-155、模块和 CLI。
升级安装不会自行加载或重载模块；明确重载后才验证 rc4。
[已安装 DKMS make.log](validation/k03.1/host155-installed-dkms-make.log)确认实际选择155；
[最终现场](validation/k03.1/host155-final-state.log)确认 rc4 两包 installed、155 DKMS installed、
模块引用 0、无接口/Namespace 残留。

开发机初次 sudo -n 无凭据，随后正常 sudo 可用，未绕过认证。
[7.0 完整日志](validation/k03.1/host70-runtime.log)记录最终 DEB 的真实安装，选择 noble-70，
本机 44 未知 ABI 跳过，以及最小加密通信、原生共存和正常 purge。
[最终现场](validation/k03.1/host70-final-state.log)确认无项目包/CLI/安装源码/DKMS/磁盘模块或
加载模块残留，运行内核仍为 7.0.0-30。独立 harness 初次拷贝漏 VERSION 在导入时即失败，
尚无安装或网络变更；补齐真实 VERSION 后完成上述正式运行，前次日志保留。

两机都只在 `tri-k031-a/b` 内创建临时 veth 和 tri-sec0，Underlay 为 192.0.2.0/30，
加密隧道为 198.18.0.0/30，不修改宿主路由/防火墙/DNS。
155 首次握手为 2026-12-07 12:15:00 +08:00；7.0 为 12:14:59 +08:00。
各双向 3 个 Ping 全部成功，之后再各 1 个 Ping 验证增长；两机结果均为
A RX 860→1116、TX 948→1204，B RX 948→1204、TX 860→1116 Bytes。
原生 WireGuard Family 与 trisense ID 独立、trisense Version=1，原生接口/磁盘模块哈希不变。
临时私钥只保存在 0700/0600 临时位置，未进入 Git、产物、日志，结束已清除。

两机前后完整地址、IPv4/IPv6 全路由表逐项相等，模块集合按保留策略恢复，slab 活动引用核对通过。
内核日志增量只有正常模块信息，没有 Warning/Oops/Panic；两机 taint 均为已存在的 O/E 12288，
没有降低 Secure Boot、Lockdown 或签名机制。临时远端 harness 与 Headers 传输副本已
[清理](validation/k03.1/host155-harness-cleanup.log)。开发机没有访问或修改 Proj。

## 保留风险与阶段边界

Jammy 当前没有运行环境，运行结果严格为 NOT_TESTED；124 不切换/不重启，运行也为 NOT_TESTED，
若要求执行该运行门禁则因缺少相应启动授权而 BLOCKED。没有缺失 Headers 项。
124 为旧 ABI，155 官方 changelog 记录了其后的 KVM 等安全修复，见
[旧 ABI 核查](validation/k03.1/old-abi-security.log)。本项目不修补整个旧运行内核，
不把 BUILD_PASS/DKMS_PASS 描述为满足当前生产安全要求。
未知未来 ABI、Secure Boot 强制签名、长期稳定性、跨内核重启仍不承诺；
来源签名限制、rc3 直接 dpkg 顺序限制以及 K03 已记录的测试机持久默认路由差异继续保留。
本轮未改变持久网络配置，也没有重启网络服务。

完成 Git 记录后停止于 K03.1；K03_STATUS 继续 PASS，K04_READY 继续 YES，未执行 K04、
生产部署、其他发行版/Flavor/架构或 GRE/OVS 业务功能。
