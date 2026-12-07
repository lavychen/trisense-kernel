# TRISENSE Kernel Access

`trisense-kernel` 是独立开发的 Linux 内核加密接入组件，后续可与 TRISENSE
SD-WAN 的 QUIC Access 并存。K01 基于 Linux 原生 WireGuard，使用原有协议、
密码学与数据处理实现；已完成 K01 内核验收与 K02 Linux Go SDK / CLI 管理及最小加密通信验收。

| 名称 | 值 |
| --- | --- |
| 内核模块 | `trisense.ko` / `trisense` |
| RTNL Link Type | `trisense` |
| Generic Netlink Family | `trisense`（版本 1） |
| 默认接口约定 | `tri-sec0` |
| 管理工具 | `trisense-ctl` |
| 后续软件包 | `trisense-kernel-dkms` |

模块加载时不自动创建接口。`tri-sec0` 是后续管理工具及实验的默认名称约定。
现有 WireGuard 用户工具默认选择 `wireguard` Family，不能直接管理本模块；
使用本项目 SDK 或 `trisense-ctl`。

```sh
make preflight
make build
make verify
make info
make clean

# 指定已配置且具有 Module.symvers 的目标内核构建目录：
make build KDIR=/usr/src/linux-headers-7.0.0-30-generic JOBS=2
make verify KDIR=/usr/src/linux-headers-7.0.0-30-generic
```

依赖 Make、目标内核匹配的 C 工具链、Python 3、patch、kmod、binutils、
sha256sum 和 ripgrep；Go 不参与 K01 构建。默认并发 2，`JOBS` 允许 1–4。
这些入口不安装/加载模块、不修改网络、不提权、不联网下载依赖。
`make build` 重建可丢弃的源码工作副本；`make verify` 检查已有产物，不隐式编译。
产物为 `build/module/trisense.ko`，未签名且不纳入 Git；`make clean` 只删除该构建目录。

固定源码版本为 Ubuntu `linux-hwe-7.0 7.0.0-30.30~24.04.1`，首个验证目标是
`7.0.0-30-generic` / x86_64。`KDIR` 支持更换构建目录，但不代表其他内核 API
已获得兼容性或运行验证。源代码、来源及许可见
[UPSTREAM_VERSION](UPSTREAM_VERSION)、[源码说明](docs/UPSTREAM.md)、
[COPYING](COPYING)；原始版权声明保留在源码和模块日志中。

`kernel/upstream/` 保持上游发行源码原样，`kernel/patches/` 仅改变构建/运行命名，
补丁应用至 `build/module/`。RTNL 命名沿用上游 `KBUILD_MODNAME`；固定 UAPI 的
Family 名称及其 alias 均为 `trisense`。三处 slab 缓存名称带模块前缀，避免与原生
WireGuard 重名，分配参数及内部标识不变。

当前 K01 构建、静态及授权 VM 运行验收均 PASS，详见
[真实验收记录](docs/K01_RESULTS.md)及 [VM 运行步骤](lab/README.md)。

K02 交付独立 [Linux Go SDK](sdk/README.md)（包名 `trisense`）与
[trisense-ctl](cmd/README.md)，可用 `make tools` / `make test-tools` 构建和测试。
产物为 `build/bin/trisense-ctl`，默认并发 2、最大 4；首次由 Go 下载固定版本依赖。
构建和默认测试不提权、不加载模块、不修改网络。内核源码和 K01 入口保持不变。
SDK/CLI 的源码许可与固定上游见 [SDK 来源](docs/SDK_UPSTREAM.md)。

[K02 结果](docs/K02_RESULTS.md)记录真实设备、Peer、增量/替换、隔离与双 Namespace
加密通信验收。

K03 增加 `make package/package-kernel/package-tools/verify-package`，输出到
`build/packages/`；构建不安装包、不加载模块、不修改网络。交付开发候选
`trisense-kernel-dkms` 与 `trisense-tools`，使用 VERSION 统一包与 CLI 版本；
冻结内核仍保留上游版本 1.0.0。独立安装、维护窗口升级、remove/purge、签名及
兼容范围见 [软件包说明](packaging/README.md)，真实验收见 [K03 结果](docs/K03_RESULTS.md)。
DKMS 仅自动构建 `7.0.0-30-generic` / x86_64；其他内核须另行验证。
完成后停止于 K03，不进入 K04、管理面或生产部署。
