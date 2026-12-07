# TRISENSE Kernel Access 1.0.0-rc1

独立 Linux 内核加密接入组件、Go SDK 和 `trisense-ctl`。产品版本 `1.0.0-rc1`，
Debian/DKMS/CLI 版本 `1.0.0~rc1`，本地 Git Tag `v1.0.0-rc1`。
这是集成交付候选；不表示所有 ABI 已完成生产运行认证。

K01–K05 通过，K05 已验证共享接入、重叠租户隔离、防认证绕过、撤销及真实跨设备 GRE/OVS
内核转发。K06 只封装交付和最小发布验收，保持 rc4 内核模块、官方快照、命名补丁、selector、
SDK/CLI 公共接口及已验证架构不变，不修改 Proj。结果见 [K06_RESULTS](docs/K06_RESULTS.md)。

模块 `trisense.ko`、RTNL kind 和 Generic Netlink Family 为 `trisense`，默认接口约定
`tri-sec0`。安装不自动加载模块或创建接口；CLI 不配置系统路由、DNS、防火墙或后台服务，
不依赖 wg/wg-quick，不回退原生 WireGuard。模块内部 `WIREGUARD_VERSION=1.0.0`
是冻结上游标识，不代表软件包/产品版本；映射由 VERSION、BUILD_INFO 和包构建 Commit 提供。

```sh
make preflight KDIR=/usr/src/linux-headers-6.8.0-155-generic
make build KDIR=/usr/src/linux-headers-6.8.0-155-generic JOBS=2
make verify KDIR=/usr/src/linux-headers-6.8.0-155-generic
make info
make clean
make tools
make test-tools
make package
make verify-package
make release  # 干净提交+对应构建产物，输出 build/release/1.0.0-rc1/
```

默认 JOBS=2、最大 4、DKMS 固定 2；支持 KDIR，Make 不安装/加载/改网络。
构建需要匹配工具链、Headers/Module.symvers、Python 3、patch、kmod、binutils；
userspace 需要 Go >=1.22，DEB 复用 debhelper/dh-dkms。

交付包括统一 DKMS DEB、tools DEB、独立 CLI、Go SDK、对应源码/固定依赖与许可证、
SHA256SUMS、Release Notes、支持矩阵和集成指南。DEB 包含固定源码与最小补丁，
安装不实时下载上游 Git；不为每个 ABI 单独发包。原 rc4 包和验收报告继续保留。

- [Release Notes](docs/RELEASE_NOTES.md)、[安装/升级/卸载](packaging/README.md)。
- [Kernel Support Matrix](docs/KERNEL_SUPPORT.md)：仅五个精确 x86_64 generic ABI，未知 ABI 明确拒绝/安全跳过。
- [Proj Integration Guide](docs/PROJ_INTEGRATION.md)：Router/POP/Manager 合同、K05 OVS 安全边界与监控职责。
- [SDK](sdk/README.md)、[CLI](cmd/README.md)、[上游及认证](docs/UPSTREAM.md)。
- 历史 [K01](docs/K01_RESULTS.md)、[K02](docs/K02_RESULTS.md)、[K03](docs/K03_RESULTS.md)、
  [K03.1](docs/K03_1_RESULTS.md)、[K04](docs/K04_RESULTS.md)、[K05](docs/K05_RESULTS.md)。

原始源码与版权逐字保留：模块 GPLv2、UAPI syscall exception、SDK/CLI/wgctrl MIT、
Go 及固定依赖的原许可证。对应源码与二进制通过同一可信渠道一起提供；SHA256 仅保证完整性。
Jammy/124 未做真实运行，Jammy HWE 151 来自官方 proposed；Secure Boot/强制签名需管理员
可信签名配置和独立验收，当前安装器拒绝尚未验证的强制环境。保留 Ubuntu 安全更新能力，
不冻结系统内核，不强制加载、不切换运行内核、不重启。明文 GRE Backbone 仅适用于可信网络。
完成 K06 后停止，不进入下一阶段；未发布远端 Tag 或公开 Release。
