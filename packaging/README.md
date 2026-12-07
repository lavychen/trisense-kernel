# K03 软件包交付

rc4 交付多个固定的 Ubuntu 官方源码快照，通过目标 Headers 和精确 ABI 清单选择。
支持目标、BUILD/DKMS/RUNTIME 的区别及未知内核处理见 `docs/KERNEL_SUPPORT.md`；
实际证据见 `docs/K03_1_RESULTS.md`。K03 rc3 的完整历史通过记录不变。
这是 `0.3.0~rcN` 开发候选包，不是 V1.0 或生产部署声明。

## 构建

需要 Go >=1.22、Python 3、patch、dpkg-dev、debhelper、dh-dkms。
依赖安装是显式操作，Make 不安装依赖：

```sh
sudo apt-get install --no-install-recommends debhelper dh-dkms dkms mokutil
make package
make verify-package
make package-kernel  # all 源码包，不需要 Go
make package-tools   # amd64 CLI
```

默认 JOBS=2，允许 1–4；DKMS 编译固定 JOBS=2，避免按 CPU 数无限扩大并发。
K01 入口及 KDIR 行为不变。输出 `build/packages/`：DEB、SHA256SUMS、
BUILD_INFO、独立安装/卸载脚本、本文档。该目录可整体复制，不依赖 Git/开发机路径。
SHA256 只保证完整性，交付文件须通过可信渠道获取。

`VERSION` 为默认唯一版本来源。升级验收可显式使用
`make package PACKAGE_VERSION=0.3.0~rc2` 构建旧候选；源包 VERSION、DKMS、
Debian、CLI、BUILD_INFO 同步采用覆盖值。经用户授权采用 6.8 官方源码，保留上游模块版本 `1.0.0`，
不是产品 V1.0；映射见 BUILD_INFO、Git Commit、来源清单。同源码候选的内核
srcversion 可以相同，不人为改动核心制造版本差异。K01 7.0 来源已按原 manifest 恢复为独立快照，
其运行 PASS 不适用于新 6.8 源码。已有 rc2 旧候选保留原始构建记录，
不得临时改版本制造旧包或将同版本重装视为升级。SDK 继续通过固定 K02 Commit
`46906590083ae2998fb106543f548a769fe4edf5` 提供，不另发 DEB。

## 安装

先安装并记录缺少的依赖，不全量升级、更换内核或 autoremove：

```sh
sudo env NEEDRESTART_MODE=l apt-get install --no-install-recommends dkms build-essential python3 patch kmod iproute2 util-linux mokutil linux-headers-$(uname -r)
sudo scripts/install.sh build/packages --version 0.3.0~rc4
# 独立交付目录中：sudo scripts/install.sh . --version 0.3.0~rc4
```

依赖安装使用 `NEEDRESTART_MODE=l` 只列出待重启服务，避免 needrestart 自动重启
networkd 等服务并重新应用现有网络配置；安装前后仍须核对网络基线。

脚本检查 OS、架构、目标内核、headers、依赖、SHA256、签名限制，通过 apt 与
dh_dkms 安装。失败返回非零；保留 apt/dpkg 错误及
`/var/lib/dkms/trisense/<version>/build/make.log`。当前内核 DKMS 必须 installed，
`modinfo trisense` 必须选择 updates/dkms；解包不等于安装成功。
不加载模块、创建接口、配置 Peer、生成业务密钥或修改路由、防火墙、DNS。
需要时在授权环境显式 `sudo modprobe trisense`。
检查 `/usr/bin/trisense-ctl version`；最小 CLI 文档安装在
`/usr/share/doc/trisense-tools/CLI.md`，不依赖 wg/wg-quick，无独立服务。

DKMS 使用同一 source selector 核对目标 release、真实 Headers、Ubuntu 版本签名、
源码包来源、series/ABI/flavor。没有匹配时报告原因并用 BUILD_EXCLUSIVE 标准 77 跳过；
直接 dkms build/install 返回非零，内核包 autoinstall 明确报告跳过且不会卡住 APT。
已有可用 ABI 的模块不因另一个未知 ABI 的 autoinstall 被删除。未知内核没有 trisense，
管理员不得把内核包配置成功等同于 TRISENSE 可用，不应在确认模块前启动新内核。
项目安装器在调用 APT 前检查候选，当前内核不支持即拒绝，保留已有模块。
rc3→rc4 使用本交付入口；直接 dpkg 的旧 rc3 prerm 先于新 preinst 执行，不能追溯保护。
rc4 后续升级还由 prerm 在删除旧版本前再次核查当前内核。
已知目标编译失败仍保留真实错误，不能复制 ko、强制加载或忽略错误。
本阶段不切换内核、不修改启动配置、不重启；需要这些操作须另行授权。

## 升级及恢复

更高版本使用同一安装入口。脚本及内核包 maintainer scripts 检查宿主、进程及
命名 network namespace；发现任何 trisense 接口（包括 DOWN）即拒绝升级/删除。
请在维护窗口由管理员保存客户配置、停止业务、清理接口；包不会代为删除接口/Peer。
直接 apt/dpkg 操作亦受保护。检查至 apt 完成期间避免并发创建接口。

没有接口但模块仍加载时允许更新磁盘。输出分别记录 dpkg 磁盘版本、modinfo
磁盘 version/srcversion、sysfs 内存 version/srcversion。冻结模块不暴露精确包来源，
不能凭相同 srcversion 宣称运行包已更新。模块加载时始终报告需要维护窗口
reload/reboot；包不会自动卸载/重载。确认无接口后显式执行：

```sh
sudo modprobe -r trisense
sudo modprobe trisense
```

DKMS 构建失败会保留真实失败与未配置状态；修复 headers/依赖后
`sudo dpkg --configure -a`，确认 DKMS installed 才恢复业务。
回退时先停用业务、显式卸载 trisense，再安装可信旧包：

```sh
sudo apt-get install --allow-downgrades ./trisense-kernel-dkms_<old>_all.deb ./trisense-tools_<old>_amd64.deb
dkms status -m trisense
modinfo trisense
```

生命周期交给 dh_dkms，不手动删除其他 DKMS 注册或覆盖模块文件。

## 卸载

```sh
sudo scripts/uninstall.sh          # apt remove
sudo scripts/uninstall.sh --purge  # apt purge
```

有接口或 trisense 模块仍加载时拒绝卸载；管理员先在维护窗口处理接口并卸载模块。
remove 删除包，purge 额外清除 dpkg 管理的配置记录。当前无 conffiles，二者均
不清除客户文件、业务接口、公共依赖或其他 DKMS 模块。dh_dkms 精确清理本项目
注册和磁盘模块并执行 depmod。不操作原生 wireguard，无不受约束的目录递归删除。

## 签名及来源

复用系统 DKMS 签名；系统可能在 `/var/lib/shim-signed/mok/` 生成本地密钥。
私钥不进入 Git、源码、DEB 或交付目录，不自动登记 MOK，不改变安全策略。
不同 ABI 模块仅用于对应目标。Secure Boot/Lockdown/强制签名需管理员先配置可信系统
DKMS 证书，再独立验收；安装器拒绝尚未验证的强制环境，不绕过策略。
155 测试机无签名强制，未签名外部模块产生预期 taint 12288；
Secure Boot 与长期稳定性为 NOT_TESTED。

全部固定模块原始源码、最小补丁、清单、manifest、Ubuntu 来源、GPLv2 与 syscall exception
安装于 `/usr/src/trisense-<version>/`；tools 附 wgctrl-go MIT、SDK/CLI 和 Go 依赖许可。
Ubuntu 源码归档 SHA256 已核对，最终来源范围与正式发布前要求见仓库
`docs/UPSTREAM.md` 和 `docs/K03_RESULTS.md`。
