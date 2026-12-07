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

## K04 当前授权范围（2026-12-07）

用户明确授权当前开发机 A（7.0.0-30）与 ts1@10.10.11.214 B（6.8.0-155）的
跨设备真实性能验证、正常 sudo、最少工具安装及 A 临时安装现有正式 rc4。
冻结模块、官方快照、补丁、selector、SDK/CLI 和软件包架构，仅新增必要实验脚本与结果。
Router 使用独立 Namespace/密钥/Peer，POP 使用单共享加密接口；原生 WireGuard
与 TRISENSE 同条件对照。不得修改 Proj、宿主现有网络/默认路由、安全机制或内核，
不得重启、调优或进入 GRE/OVS。结束恢复 A 原包/模块状态，保留 B 正式 rc4；
缺失实测不得冒报 PASS，完成后停止，不进入 K05。

### K04 FINAL CLOSE

用户随后明确停止过载扩展及 iperf3 建流诊断，不再扩大矩阵或增加工具测试。
仅补完已验证的 8 Peer、合计 400 Mbps TRISENSE 约 30 分钟稳定性测试，
随后检查健康、清理恢复、记录和提交。保留失败样本为 INVALID/ENVIRONMENT_LIMITED；
极端过载 UDP 和未完成 PPS 不再是强制门禁。不得将错误确定归因于未经证明的缺陷。
