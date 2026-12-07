# K06 V1.0 集成交付结果

日期：2026-12-07（Asia/Shanghai）。**K06_STATUS：PASS；RELEASE_CANDIDATE_READY：YES；
PROJ_INTEGRATION_READY：YES（集成准备，不是生产部署/认证）**。

## 最终输出

| 输出项 | 结论 |
| --- | --- |
| BASELINE_COMMIT | `78e396b6e908bdf9e16cf9dfdb626248e2c8e704` |
| RELEASE_VERSION | `1.0.0-rc1`，保持候选状态 |
| PACKAGE_VERSION | `1.0.0~rc1`，DKMS 注册版本与 CLI version 同步 |
| RELEASE_BUILD_STATUS | PASS：两种统一 DEB、独立 CLI、SDK、对应源码、许可证及交付文件；包由干净输入 Commit `e1bd9ca4ffd1121301694e96f348421ef30f559b` 构建 |
| PACKAGE_SHA256_STATUS | PASS：本地/155 传输逐文件核对；rc4 原包 SHA256 保持不变 |
| SOURCE_PROVENANCE | PASS：系统可信 Ubuntu Archive 签名 InRelease→Sources.xz→五基线精确 DSC/orig/diff→导入范围逐字重建；上传者 DSC 签名未单独验签 |
| LICENSE_STATUS | PASS：GPLv2、syscall exception、SDK/CLI/wgctrl MIT、Go 及依赖版权/许可证保留，随二进制提供对应源码及固定 vendor 依赖 |
| KERNEL_SUPPORT_MATRIX | 五精确 x86_64 generic ABI；历史 BUILD/DKMS 均 PASS；历史 155/7.0 RUNTIME_PASS，Jammy/124 RUNTIME NOT_TESTED；最终 RC 仅 155 本次 RUNTIME_PASS，详见下表 |
| CORE_DATAPATH_UNCHANGED | YES：全部 kernel/快照/补丁、source selector、prepare.py 与基线逐字相同；不修改密码学/报文/握手/AllowedIPs/转发 |
| SDK_API_STATUS | FROZEN / PASS：sdk、cmd、go.mod/go.sum 与基线无差异；既有测试通过，独立 SDK/vendor 离线测试通过 |
| CLI_STATUS | PASS：`trisense-ctl 1.0.0~rc1 (e1bd9ca4ffd1121301694e96f348421ef30f559b)`，已安装 CLI 与交付二进制一致；对应源码离线重建逐字一致 |
| RC4_TO_RELEASE_UPGRADE | PASS：155 正常 sudo、真实 APT 0.3.0~rc4→1.0.0~rc1；两包 installed、旧 DKMS 注册删除、新 DKMS installed |
| FINAL_RUNTIME_STATUS | PASS：155 显式卸载旧内存模块，核对最终 DKMS/磁盘 SHA256 与实际内存 ELF build ID 后运行 |
| ENCRYPTED_CONNECTIVITY | PASS：复用 K02/K03 双 Namespace 最小通信，双向加密 Ping 各 3/3、0% 丢包、真实新密钥握手和双端 RX/TX 增长，原生 WireGuard 共存且未被 CLI 修改 |
| PROJ_INTEGRATION_GUIDE | COMPLETE：docs/PROJ_INTEGRATION.md；Router/POP/Manager 字段、SDK/系统职责、监控及 MTU/性能口径 |
| OVS_SECURITY_CONTRACT | COMPLETE：直接记录 K05 Namespace 解密入口、netdev ingress 防明文绕过、Access/Backbone 分离、Peer /32+Key+业务源授权、租户 reg0、MAC/ARP/路由、缓存撤销和默认拒绝 |
| KERNEL_HEALTH | PASS：运行增量无新增异常；taint 12288→12288；没有关闭安全机制、强制加载或重启 |
| RESOURCE_CLEANUP | PASS：实验 Namespace/接口/Peer/密钥及本次新增模块清理，宿主地址/MTU/全路由/防火墙/forwarding 保持基线；155 保留新包和零引用 trisense 模块；开发机未安装/加载 |
| RELEASE_ARTIFACTS | `build/release/1.0.0-rc1/`，完整 SHA256SUMS；独立安装器、Release Notes、矩阵、集成指南、许可证、对应源码、最终验收补充一起交付 |
| REMAINING_RISKS | Jammy/124 未运行、151 proposed、强制签名/Secure Boot 未验收、未来 ABI 不自动兼容、可信明文骨干、静态 IPv4/有限 VMware 样本；未完成生产支持认证 |
| COMMIT_ID | 本文件所属最终验收 Git Commit（`git rev-parse v1.0.0-rc1^{commit}`）；包输入 Commit 独立记录于 BUILD_INFO，不伪造自引用 |
| RELEASE_TAG | `v1.0.0-rc1`，全部必要验收后创建的本地 annotated Tag；不推送远端、不创建公开 Release |
| K06_STATUS | **PASS**：本阶段要求完成；未重复 K01–K05 全矩阵，未扩大范围 |
| RELEASE_CANDIDATE_READY | **YES**，保留 RC，不冒报全面生产认证 |
| PROJ_INTEGRATION_READY | **YES**，交付合同及候选可用于后续集成；本轮未修改 Proj |

## 版本与冻结范围

`VERSION` 是 Debian/DKMS/CLI 默认版本源，`1.0.0~rc1` 映射产品 `1.0.0-rc1` 和
本地 Tag `v1.0.0-rc1`。内核内部 `WIREGUARD_VERSION=1.0.0` 保留上游定义，
既不是新的产品补丁，也不能据此区分 rc4/本候选；相同 srcversion 不作为重载证据。
包 BUILD_INFO 的 `git_dirty=false`、输入 Commit、五来源目录/版本/补丁和并发均保留。

包输入 Commit 为 `e1bd9ca4ffd1121301694e96f348421ef30f559b`，最终 Tag 的后续提交
仅修正独立验收 harness 的环境假设并附加验收证据/文档，不改变已经构建和验收的包。
对应源码归档固定在实际包输入，不以新的文档 Commit 重建或悄悄替换已验收产物。
最终验收脚本和本报告以 acceptance 补充随包提供；源码归档内的预验收报告应以此补充为准。

必要封装修复仅包括：允许 1.0.0 RC 的版本校验，BUILD_INFO 的产品版本映射、发行说明，
补充 Go 原许可证，交付汇集与对应源码/vendor；冻结 SDK/CLI 实现及公共接口不变。
不修改 Proj、模块、官方快照、命名补丁、selector、核心数据面或已验证 GRE+OVS 架构。
[冻结范围证据](validation/k06/frozen-and-history.log) 对比稳定基线并核对 rc4 原始哈希。

## 来源与许可证

[provenance.log](validation/k06/provenance.log) 与
[RESULTS.json](validation/k06/provenance/RESULTS.json) 保留五基线认证及逐字重建。
系统可信 Ubuntu Archive Automatic Signing Key (2018)
`F6ECB3762474EDA9D21B7022871920D1991BC93C` 验证五份 InRelease；
再按其 SHA256/大小验证 Sources.xz，按精确 Package/Version 验证 DSC/orig/diff，
只重建 WireGuard/UAPI/COPYING/许可证导入范围，177 个文件与快照/manifest 逐字一致。
官方历史快照签名仅证明当时固定版本来源，不声称当前安全新鲜度或 Git Commit 已签名。
上传者 DSC 签名仍未单独验签；已用用户要求的可信官方签名仓库元数据补足来源认证。
原始来源 JSON、Tag/Commit、版权、历史签名失败记录原样保留。

Jammy HWE 151 来自 **jammy-proposed**，明确限制生产支持，不描述为 updates/security 正式基线。
源码/工具许可证检查通过，工具包新增 Go LICENSE；对应源码附完整本项目/模块源、最小补丁、
构建/安装脚本、SDK/CLI 与固定依赖 vendor。源码与二进制必须同渠道一起提供，
不能以仓库可访问代替向接收方提供源码。[离线重建证据](validation/k06/artifact-check.log)
确认交付 CLI 从对应源码重建逐字一致，独立 SDK 不依赖开发机路径即可测试。

## 内核支持矩阵

| Ubuntu / 精确 ABI | rc4 历史构建 | rc4 独立 DEB DKMS | rc4 历史运行 | K06 最终 RC |
| --- | --- | --- | --- | --- |
| Jammy 5.15.0-208-generic | BUILD_PASS | DKMS_PASS | NOT_TESTED | NOT_TESTED |
| Jammy HWE 6.8.0-151-generic | BUILD_PASS | DKMS_PASS | NOT_TESTED | NOT_TESTED；官方 proposed 来源 |
| Noble 6.8.0-124-generic | BUILD_PASS | DKMS_PASS | NOT_TESTED | NOT_TESTED |
| Noble 6.8.0-155-generic | BUILD_PASS | DKMS_PASS | RUNTIME_PASS | BUILD/DKMS/RUNTIME_PASS；真实 rc4→RC |
| Noble HWE 7.0.0-30-generic | BUILD_PASS | DKMS_PASS | RUNTIME_PASS | NOT_TESTED；沿用 rc4 历史兼容证据 |

历史编译/运行证据继续指向 [K03.1](K03_1_RESULTS.md)，不在本阶段重复。
未知 ABI、其他架构/flavor 不自动选最近快照、不回退原生模块；selector 和安全跳过机制未改。
APT 可正常更新 Ubuntu 安全内核，不设置 hold/冻结内核；未知 ABI DKMS 跳过不等于新内核运行
TRISENSE 可用。Secure Boot/Lockdown/强制签名环境需管理员配置信任链和独立验收，
当前安装器保留拒绝未验证强制环境的行为，不关闭安全策略。生产认证保持未完成。

## 最小发布验收及实际中断

测试机 `ts1@10.10.11.214`，VMware、Noble `6.8.0-155-generic`，原两包 rc4、
trisense 零引用，正常既有 SSH 身份和 sudo；未安装新依赖，未切内核或重启。
[传输校验](validation/k06/host155-transfer.log)核对完整交付 SHA256。
[真实升级日志](validation/k06/host155-upgrade-and-harness-attempt.log)记录 APT 升级、
dh_dkms 自动选择 noble-155、构建/安装、两包 installed，CLI 版本及磁盘/内存区别。
[最终 DKMS make.log](validation/k06/host155-dkms-make.log)记录最终版本在当前 Headers 构建。

未隐藏两次 harness 问题：首次部署漏传导入所需 VERSION，升级前退出，见
[preflight attempt](validation/k06/host155-harness-preflight-attempt.log)。补齐后 APT 升级成功，
脚本将 DKMS 的 `.ko.zst` 误当 `.ko`，因此在卸载旧模块后中断；同次 nft 只读查询触发
nf_tables 自动加载，cleanup 候选未覆盖它。恢复已安装最终模块、确认空规则后正常清理
本次新增 nf_tables，见 [recovery](validation/k06/host155-harness-recovery.log)。
仅修正独立 harness 的压缩产物识别/检查顺序/可恢复运行入口，不改包或数据面、不降级重做升级。

[最终运行日志](validation/k06/host155-runtime.log)使用 `--resume-runtime` 验证已经升级的包：
显式再次卸载旧内存模块，再将磁盘压缩模块与最终 DKMS 产品逐字比对；解压 ELF 后取
`.note.gnu.build-id`，加载模块并与 `/sys/module/trisense/notes/.note.gnu.build-id` 比较。
最终压缩模块 SHA256：
`c2ffda694451cae9dc0514bdd10bc796459f95a505cba7aab7ad0e93b437ba82`；
内存 Build ID：`275efc0c634dd5ea649458c24fbb1d625707c932`。
因此运行 PASS 对应本候选包实际 DKMS 产物，而非仅检查同版本号或沿用升级前模块。

复用 `k03.connectivity` / `k02.verify_connectivity` 一次最小通信：
`tri-k06-a/b` 各一接口/Peer，随机新私钥，私钥只在 root 临时 0700 目录、0600 文件。
双向加密 Ping 各 3/3，握手为 2026-12-07 16:29:13 +08:00；
A RX/TX 860/948→1116/1204 B，B 948/860→1204/1116 B。
同时核对原生 WireGuard 文件不变、CLI 拒绝修改其接口、Family ID 不冲突。
没有重复跨设备性能压测或完整 K05 OVS 实验，也不将此双 Namespace 测试描述为跨设备测试。

最终清理自有 Namespace/接口/Peer/私钥及本次新增 wireguard/veth/nf_tables 等模块，
保留原有模块与已验收 trisense，引用 0，CLI 全接口状态 `[]`。
检查宿主地址/MTU/全路由、nft 规则、IP forwarding 和 Namespace 与基线一致。
锚定 dmesg 运行增量仅正常加载/版权日志，无新增异常，taint 保持 12288。
[最终现场](validation/k06/host155-final-state.log)确认两包和 DKMS installed，内核仍155。
历史启动错误/K05 tcpdump AppArmor 拒绝在日志基线中，不冒称本阶段新增模块缺陷。
开发机仅构建，不 sudo 安装/加载，不访问 Proj。

## 交付与剩余限制

交付目录 `build/release/1.0.0-rc1/`（Git 忽略的本地正式产物），SHA256SUMS 覆盖全部文件；
对应源码/SDK/DEB/CLI 固定不变，最终报告/修正后的独立验收脚本及证据通过 acceptance 补充。
[构建](validation/k06/package-build.log)、[包验证](validation/k06/package-verify.log)、
[离线归档检查](validation/k06/artifact-check.log)及
[交付哈希](validation/k06/RELEASE_SHA256SUMS)保留。

| 固定产物 | SHA256 |
| --- | --- |
| trisense-kernel-dkms_1.0.0~rc1_all.deb | `c33fd71f8d633a38fab3a0a5dc3464851c37a5bc103920890cc6a3653f5ae099` |
| trisense-tools_1.0.0~rc1_amd64.deb | `b326fe98511acff38f94ca6f7ad429f85cb6d5cc351d22bd16c98cc93e52f275` |
| trisense-ctl | `bbcf25917603c875438af109e05492bc409bc393f3d5afca0b185ef29b2b8e0c` |
| trisense-kernel-1.0.0-rc1-source.tar.gz | `d2b541f2a6019bce4d2aca8179a28c048928579d85d155c38d11fba447db9e0e` |
| trisense-sdk-1.0.0-rc1.tar.gz | `df56661f290c4bbd1dfdede5810d5be61f8f1e825a0397a1ccbf5cfc76725b0c` |

[Proj 集成合同](PROJ_INTEGRATION.md)记录实际 K05 实现与监控职责；
明文 Backbone 仅限可信网络、Key/IP 不构成骨干认证；静态 IPv4/MAC/邻居、OVS 正常缓存
重验证不承诺零时延撤销，最近握手不等于在线。K04/K05 性能和 MTU 为特定 VMware 环境
历史实测，不是 SLA，业务 MTU 推荐1360/MSS1320，1398 上界不泛化到所有路径。
无新增控制面、Manager API/DB、生产部署、HA 或新审计阶段。完成 K06 后停止。
