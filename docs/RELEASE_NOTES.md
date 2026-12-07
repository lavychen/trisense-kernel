# TRISENSE Kernel Access 1.0.0-rc1

日期：2026-12-07（Asia/Shanghai）。产品 `1.0.0-rc1`，Debian/DKMS/CLI `1.0.0~rc1`，
本地 Tag `v1.0.0-rc1`。稳定输入基线 `78e396b6e908bdf9e16cf9dfdb626248e2c8e704`，
包的确切构建 Commit 和 dirty 状态见交付 BUILD_INFO；最终验收文档 Commit 可晚于构建 Commit。
模块内部版本仍为冻结上游 `1.0.0`，不能据此区分 rc4 与本候选。

本候选完成版本封装、安装器候选版本识别和 Proj 集成文档，复用原 DEB/DKMS 体系。
交付统一 DKMS/tools DEB、独立 trisense-ctl、独立 Go SDK、完整相关源码和构建脚本、
固定 vendor 依赖、SHA256SUMS、许可证及交付指南。官方源码、最小命名补丁、selector、
加密/握手/AllowedIPs/数据面、Go SDK 和 CLI 公共接口均保持 rc4 不变。
不修改 Proj，不新增 SDK/CLI 功能，不扩大支持矩阵，不重新设计 GRE+OVS。

五基线 Ubuntu Archive 来源认证及逐字重建见 [UPSTREAM](UPSTREAM.md)。
DSC 上传者签名未单独验签；采用可信 Ubuntu Archive 签名元数据认证 DSC/归档。
Jammy 151 来自 proposed，保持候选/生产限制；历史原始来源记录和 rc4 SHA256 不变。

安装、rc4→RC APT 升级、维护窗口显式重载、卸载和回退见 [packaging/README](../packaging/README.md)。
不要仅凭升级后的磁盘包版本或相同 srcversion 宣称正在运行新包；K06 155 验收明确卸载旧模块，
核对最终 DKMS 产物/磁盘模块 SHA256 和加载 ELF build ID，再进行真实加密通信。
rc3 直接 dpkg 升级仍有旧 prerm 顺序限制，应使用交付安装器的 APT 流程。

[支持矩阵](KERNEL_SUPPORT.md)区分历史 BUILD_PASS、DKMS_PASS、RUNTIME_PASS 与 NOT_TESTED；
K06 最小发布验收仅在现有 155 VMware，不重复 K01–K05 全测试/性能矩阵。
未知 ABI 拒绝/安全跳过，无原生 fallback；APT 内核安全更新不受 hold 限制，但新 ABI 的
TRISENSE 可用性须另行确认。无内核切换、重启、物理网卡/默认路由/防火墙修改。

[Proj 集成合同](PROJ_INTEGRATION.md)记录 K05 真实 OVS 实现；明文 Backbone 仅用于可信网络，
静态 IPv4 路由/邻居、无 POP ICMP TTL 控制器/IPv6/HA/生产控制面。最近握手不是实时在线。
历史 VMware 数据：K04 单/16 Peer TCP 约 1.09/2.345 Gbps；K05 单/4/8 Peer TCP
526.62/1418.39/1761.37 Mbps，UDP 实收 396.98 Mbps、丢包 0.7368%，不是生产 SLA。
Underlay 1500 时纯接入实测 1440、GRE 业务上界实测 1398，推荐 1360/MSS1320，
实际受全路径限制，不能保证所有网络均支持上界。

仍未完成 Jammy/124 运行、强制签名/Secure Boot、长期生产认证和完整控制面集成。
整体保留 Release Candidate。最终实测结论、交付 SHA256 和剩余风险见 [K06_RESULTS](K06_RESULTS.md)。
没有推送远端 Tag，没有公开 GitHub Release。
