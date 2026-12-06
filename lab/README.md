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
