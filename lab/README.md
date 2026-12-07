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


## K02 显式 VM 验收

仅在用户明确授权的独立 VMware 测试机中运行，需要正常 sudo 认证；不在任何 Make
目标中自动执行。当前用户已明确授权该 VMware 的本次 K02 运行，环境有可用免密 sudo。

```sh
make tools test-tools
GOMAXPROCS=2 go build -p 2 -trimpath -o build/bin/k02-sdk ./lab/k02-sdk
sudo -n python3 lab/k02-runtime.py > docs/validation/k02-runtime.log 2>&1
```

脚本复用 K01 已验收的现有 `build/module/trisense.ko`，加载前检查固定 SHA256；
不重建、不安装、不强制加载、不关闭安全机制。认证或环境不满足时记录 BLOCKED。
拒绝已有同名 `tri-k02-a` / `tri-k02-b` Namespace 或已有 trisense 模块。
仅创建这两个 Namespace 及其中的 `tri-sdk`、`tri-sec0`、`wg-k02`、veth。

SDK helper 验证生命周期、密钥、设备/Peer 配置、增量与全量替换、40 Peer 和
600 AllowedIPs 分批写入及 Multipart 回读、原生设备拒绝；CLI 验证其公开命令、
JSON apply 和只读状态，再进行真实双向加密 ping。先建立并验证完整 underlay，
再启动 responder（Keepalive=0）和 initiator（Keepalive=5）加密接口。
测试地址 `192.0.2.0/30` 和 `198.18.0.0/30` 仅存在于独立 Namespace；
地址及内核自动生成的直连路由由脚本管理，不改宿主默认路由、物理接口、防火墙、DNS 或转发。

生成的密钥只保存在内存和 `build/k02-runtime/secrets-*` 的 0700 临时目录内（文件0600）；
日志只记录公开状态。finally 清理全部本次 Namespace、接口、密钥文件及新加载模块，
检查宿主接口、模块、Family、Namespace 恢复基线，检查 slab 活动引用及内核日志增量。
沿用 K01 已解释的 SLUB 惰性 sysfs 别名判定，不删除内核管理的元数据。
`build/k02-runtime/dmesg-before.log` / `dmesg-after.log` 保留于本地忽略目录。
失败时保留非零退出和真实日志，不把模拟、编译或单项通过等同整体运行 PASS。

## K03 显式软件包验收

当前候选采用用户授权的 Ubuntu 24.04 6.8 GA 官方源码；仅在另外明确授权且
运行兼容的 6.8 GA 内核的独立 VMware 测试机执行，不由 Make 调用。
已知 `6.8.0-124-generic` 缺少候选所需 `pernet_operations.exit_rtnl`，实际 DKMS
安装失败；`6.8.0-155-generic` 已完成本次软件包真实运行验收，切换内核和重启须单独授权。
开发机 7.0 内核保持不变，不能在开发机运行真实安装验收。

```sh
# 使用已交付且 SHA256 验证的真实 rc2 / rc3 包；已有有效产物不重新构建
# 独立交付根目录包含 build/packages、VERSION 和 lab/k01/k02/k03-runtime.py
# scripts 指向 build/packages/scripts，无需开发机源码或 Go 工具链
sudo -n env NEEDRESTART_MODE=l python3 lab/k03-runtime.py > k03-runtime-6.8.log 2>&1
```

脚本拒绝已有 trisense 包、CLI 或已加载模块。将交付目录复制到独立
`/var/tmp/trisense-k03-delivery-*`，从 `/` 运行安装器，只使用 `/usr/bin/trisense-ctl`
及 modprobe 选择的 updates/dkms 模块。复用 K02 的 namespace transport、双向
ping、握手与计数函数，不重复完整 SDK 验收。实验只拥有 tri-k03-a/b namespace、
其中的接口和临时密钥。覆盖真实重复安装、rc2→rc3 升级、活动接口保护、加载中
磁盘更新提示、显式重载、已安装源码 DKMS 重构建、remove 与 purge。finally
清理本次资源。卸载后先核对初始模块、Family 与 slab 基线，再重新安装 rc3 并复查
最小加密通信；成功时保留已验证的软件包、DKMS 安装和无接口引用的 trisense 模块。
失败时正常清理本次安装，不将部分结果视为 PASS。每次通信都验证双向 ping、
真实握手、Endpoint/AllowedIPs 与 RX/TX 增长。核对宿主接口、地址、路由、
Namespace 与内核日志；仅允许外部/未签名模块 taint 位新增。
原始 dmesg 和失败 DKMS make.log 保存在忽略目录 build/k03-runtime。

旧 7.0 候选的 `docs/validation/k03-runtime.log` 是本次切换前的历史尝试，
不能作为 6.8 运行证据，其中重复 purge 缺陷已修复并补做幂等性核对。

## K04 两机真实性能实验

仅用于本轮明确授权的 A `10.10.11.11 / 7.0.0-30` 和 B
`ts1@10.10.11.214 / 6.8.0-155`，不由任何 Make 目标调用。
`k04-host.py` 通过正常 sudo 调用，复用 K01 的内核日志差分；
`k04-run.py` 仅编排 iperf3、ping、mpstat、tcpdump 和已安装的管理 CLI。
不是生产管理或通用压测平台，不安装软件包或调整系统参数。

两端先记录原状态、工具版本/CPU/网卡/背景负载，确认端口 46184–46215
和保留资源名无冲突。安装最少依赖 iperf3、wireguard-tools，缺少时补充
sysstat/tcpdump/ethtool。A 只安装 K03.1 正式 SHA256 匹配的 rc4，B 保留已有安装。
将 `k04-host.py` 和 `k01-runtime.py` 放在 B 的 `/home/ts1/`；SSH 使用本轮
既有 devbox 身份，私钥不复制、不进入日志。部署或主机变化时须核对路径/目标。

```sh
python3 lab/k04-run.py initialize
# 使用既有 delivery/scripts/install.sh 安装 A 的正式 rc4 后开始测量。
python3 lab/k04-run.py baseline
python3 lab/k04-run.py single
python3 lab/k04-run.py multi
python3 lab/k04-run.py pps --sustainable-mbps 500
python3 lab/k04-run.py mtu
python3 lab/k04-run.py interop
# 本轮 FINAL CLOSE 唯一剩余测试：8 Peer 合计 400 Mbps。
python3 lab/k04-run.py stability --stability-per-peer-mbps 50
python3 lab/k04-run.py cleanup
```

每个 Router 一个独立 Namespace/接口/密钥和 iperf3 进程，POP 一个 Namespace、
一个共享接口、一个 UDP 监听端口，每 Peer 一个独立 iperf3 server 端口。
接口在宿主创建（保留原 Namespace 的 UDP socket），随即移入实验 Namespace，
之后才设 IP、MTU 和 up。独立业务地址为 `198.18.4.0/24`，仅在 Namespace 内；
UDP 外层通过 ens160 到另一设备。无需 NAT、转发、宿主路由或防火墙更改。
密钥仅在各主机 root 0700 临时目录 `/var/tmp/trisense-k04`，文件 0600。

关键对照 3 次、每次预热 3 秒和有效 30 秒，运行顺序交替；UDP 包长明确为
应用 Payload。并发进程有很短的启动偏差，保留各流时间戳和计数器，不将
多个 Peer 的速率和称为严格同一纳秒的采样。汇总另按接收端秒级时间戳，
保守排除边缘各 1 秒，只使用全部 Peer 同时活跃窗口内完整 interval 样本；
共同样本长度及每流全长均值均保留，聚合主表使用共同窗口实收。
两种模块的 16 Peer 过载 UDP 下均发生 iperf 建流错误；批量启动的原生
8 Peer/64 B 样本也失败。失败原始记录单独保留，不计入有效吞吐；不确定归因于
特定内核或工具缺陷。按 FINAL CLOSE，停止过载诊断，不再将极端 UDP 或全部 PPS
矩阵作为门禁。上述历史测试入口用于复核记录，不表示授权重新扩展运行。
测量记录含完整 iperf3 JSON、
双端每核心 mpstat、双向 ping、接口统计、Peer 公开计数和内存；稳定性每分钟快照。
CPU 为双机整机观察值（包括背景活动），不能视作模块独占开销。

阶段异常会停止本轮流量，保留状态以诊断；显式 cleanup 删除所拥有的
Namespace、进程及密钥，核对宿主地址/全路由、原模块集合和内核日志。
随后用既有卸载入口 purge A 本轮 rc4、移除本轮新增依赖，保留 B 正式 rc4。
不能直接删除状态目录代替清理。真实记录与限制见 `docs/K04_RESULTS.md`。

## K05 TRISENSE + GRE + OVS 两机原型

本轮用户单独授权的 K05 入口位于 [ovs-gre/README.md](ovs-gre/README.md)。
使用正式 rc4、Linux GRETAP 和 Ubuntu 官方 OVS Kernel Datapath；独立 Namespace、
私有 OVS 数据库及实验资源，不由 Make 调用，不修改 Proj 或冻结的数据面/SDK/CLI。
覆盖共享 Access、多 Peer/重叠租户、认证拒绝及撤销、真实跨设备 Backbone、
1/4/8 Peer TCP、一组受控 UDP 和实际 MTU，并清理恢复。
完整架构与实测结果见 `docs/K05_ARCHITECTURE.md`、`docs/K05_RESULTS.md`。
