# trisense-kernel

本仓库只实现 TRISENSE Kernel Access；不得修改或依赖 Proj、生产环境。

- `kernel/upstream/` 是固定 Commit 的原始源码，保持逐字不变；来源见
  `UPSTREAM_VERSION` 和 `kernel/SOURCES.sha256`。保留版权及许可证。
- 修改通过 `kernel/patches/` 的最小补丁表达，在 `build/module/` 应用。
- 只允许产品命名和外部模块构建所必需的修改；保留上游内部标识。
  不修改密码学、报文、握手、密钥轮换、AllowedIPs 或数据面逻辑。
- 不全局替换字符串，不复制完整 Linux 内核，不添加无关抽象或功能。
- `make preflight/build/verify/info/clean` 均不得安装、加载模块或修改网络。
  默认编译并发 2，最大 4，支持 `KDIR`。
- 运行验收只能在明确授权的独立 Linux 测试虚拟机执行；无权限则记录
  BLOCKED。不得 sudo 提权、强制加载、关闭安全机制或将编译等同运行通过。
- K01 不实现 SDK、CLI、DKMS/DEB、管理面或生产部署；完成 K01 后停止。

## K03 当前授权范围（2026-12-07）

用户明确授权 DKMS/DEB 与当前 VMware 的正常 sudo 验收，并在构建证实不兼容后
授权将上游从 K01 的 7.0 切换为 Ubuntu 24.04 官方 6.8 GA。旧来源与补丁已归档
在 docs/upstream/K01_*。新导入的 kernel/upstream 仍须逐字保留，产品修改仍只限
最小命名/外部构建补丁；不得手工改密码学或数据面。SDK 核心保持 K02 不变。
不得自动更换当前 VM 的运行内核或重启。6.8 运行验收缺少对应授权环境时记录
BLOCKED；不把历史 7.0 验收或 6.8 编译当作运行 PASS。完成 K03 后停止。

## K03.1 当前授权范围（2026-12-07）

K03 已 PASS，独立扩展 Ubuntu Jammy 5.15 GA/6.8 HWE、Noble 6.8 GA/7.0 HWE 的
x86_64 generic 精确源码基线与统一 rc4 DKMS。新增快照置于 kernel/baselines，逐字保留；
原 kernel/upstream 与 K03 历史保持不变。仅最小命名/外部构建补丁及离线 source selector。
授权当前测试机 155 的真实 rc3→rc4 升级及最小加密通信；开发机 7.0 仅在正常权限可用且
不影响 Proj 时做最小运行验收。不得切换运行内核或重启。无 Jammy 环境记录 NOT_TESTED，
无权限记录 BLOCKED，不修改 SDK/CLI 核心、密码学、Namespace/RTNL/RCU 或数据面逻辑。
完成 K03.1 后停止，不进入 K04。
