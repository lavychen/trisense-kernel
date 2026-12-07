# TRISENSE Kernel Access

独立的 Linux 内核加密接入组件与 Go SDK / CLI。模块 `trisense.ko`、RTNL kind
及 Generic Netlink Family 均为 `trisense`；默认接口约定为 `tri-sec0`，加载模块
不创建接口。CLI 为 `trisense-ctl`，不依赖 wg/wg-quick，不配置系统路由或服务。

K03 已在独立 155 VM 完成验收（[历史结果](docs/K03_RESULTS.md)）。K03.1 使用
多个固定 Ubuntu 官方 WireGuard 源码快照及最小命名补丁，交付统一 rc4 DKMS/工具包。
目标为 Ubuntu 22.04 的 5.15 GA / 6.8 HWE、24.04 的 6.8 GA / 7.0 HWE；
只接受[已验证的精确 ABI 清单](docs/KERNEL_SUPPORT.md)，不承诺未知未来内核。
构建、DKMS 及运行状态分别见 [K03.1 结果](docs/K03_1_RESULTS.md)。

```sh
# KDIR 指向匹配的、完整配置且具有 Module.symvers 的 6.8 headers：
make preflight KDIR=/usr/src/linux-headers-6.8.0-155-generic
make build KDIR=/usr/src/linux-headers-6.8.0-155-generic JOBS=2
make verify KDIR=/usr/src/linux-headers-6.8.0-155-generic
make info
make clean
make tools
make test-tools
make package
make verify-package
```

保留原 Make 入口行为：KDIR 默认当前内核 build，JOBS 默认 2、允许 1–4；
preflight/build/verify/info/clean 及 package 目标均不安装包、不加载模块、不改网络。
KDIR 选择目标 Headers，selector 同时检查 Ubuntu 签名和源码包来源。不会自动更换运行内核。
构建模块依赖 Make、目标工具链和 headers、Python 3、patch、kmod、binutils、
sha256sum、ripgrep。SDK/CLI 构建使用 Go >=1.22；首次下载固定版本依赖。

K03.1 开发候选包 `trisense-kernel-dkms` / `trisense-tools` 输出至 `build/packages/`，
由 VERSION 统一产品版本。模块保留上游 `WIREGUARD_VERSION=1.0.0`，映射见
BUILD_INFO，不代表产品 V1.0。模块包使用标准 Kbuild、DKMS、debhelper、dh_dkms；
CLI 安装到 `/usr/bin/trisense-ctl`，没有后台服务或自动业务配置。
详见 [安装、升级、卸载](packaging/README.md)、[K03 结果](docs/K03_RESULTS.md)。
SDK 继续通过 [固定 K02 Git Commit](docs/SDK_UPSTREAM.md) 提供，不单独制作 DEB。

原始源码、GPLv2 及最小六文件命名补丁见 [UPSTREAM_VERSION](UPSTREAM_VERSION)、
[COPYING](COPYING)；SDK、wgctrl-go 及 CLI MIT 和依赖许可随源码/工具包保留。
`kernel/upstream/` 与 `kernel/baselines/*/upstream/` 保持各次官方导入原样，构建补丁只应用至 `build/module/`。
完成后停止于 K03.1，不进入 K04、Proj、管理面或生产部署。
