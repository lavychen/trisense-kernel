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
