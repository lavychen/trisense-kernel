# 运行验收

仅在明确授权的独立 Linux 测试虚拟机中手动执行。默认构建命令不运行
以下步骤。需要 root、CAP_SYS_MODULE、CAP_NET_ADMIN，内核版本必须匹配；
Secure Boot / lockdown 启用时须按虚拟机的正常信任流程签名，不关闭安全机制。

1. 保留测试前内核日志和模块列表；确认 `tri-sec0`、`wg-k01` 均不存在，
   没有其他测试进程使用这两个名字或模块。记录内核日志起始时间。
2. 使用正常 `modprobe wireguard` 加载原生模块；确认依赖正常加载。
   使用 `modprobe -a udp_tunnel ip6_udp_tunnel libcurve25519` 加载目标依赖，
   再 `insmod build/module/trisense.ko`。具体依赖以 `modinfo -F depends` 为准。
3. `ip link add tri-sec0 type trisense`；`ip link add wg-k01 type wireguard`。
   用 `ip -d link show` 确认两种 Link Type 同时存在。
4. `genl ctrl list` 确认同时存在 `trisense`、`wireguard` Family，记录其版本。
5. `ip link del tri-sec0`；`ip link del wg-k01`；`rmmod trisense`。
   仅卸载本次新加载且无其他使用者的原生模块/依赖。
6. 比较测试前后内核日志、接口、Family 和模块；确认没有新增 Warning、
   Oops、接口/Family/模块或异常资源残留。保留真实输出后才能标记 PASS。

这组步骤验证注册、生命周期和共存，不代表吞吐、互通或长期稳定性测试。
当前实际验收状态见 `docs/K01_RESULTS.md`。

`k01-runtime.py` 是上述步骤的显式运行入口，另含重载、日志差分及失败清理；
仅在明确授权且已获得 root 权限的测试虚拟机运行 `python3 lab/k01-runtime.py`，
并将 stdout/stderr 保存为验收日志。它不被任何 make 目标调用，不自动提权、安装、
配置密钥/地址/路由或启用接口。已有模块及接口会被保留；测试接口名字被占用时拒绝运行。
完整前后内核日志保存在本地 `build/k01-runtime/`；输出记录 SHA256 和实际日志增量。
资源检查区分 SLUB 保留的 sysfs 别名与活动缓存，并核对共享缓存活动引用数恢复基线。
