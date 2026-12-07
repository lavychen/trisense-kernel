# K04 真实通信与性能基线验证结果

日期：2026-12-07（Asia/Shanghai）。**K04_STATUS：PASS；K05_READY：YES。**

冻结基线为 `98405726c78b79a8ff58a80a6df9022f5c87048e`，正式软件包 `0.3.0~rc4`。
本轮仅新增实验脚本、原始数据和结果记录，没有修改内核模块、官方源码快照、命名补丁、
source selector、SDK、CLI 或软件包架构，也没有重建软件包、修改 Proj、重启或切换内核。

依据用户 FINAL CLOSE 收敛：极端过载 UDP 和全部 PPS 矩阵不再是强制门禁。
已完成的有效关键对照未发现明确、可重复的超过 10% 性能退化。
**单 Peer TCP 样本均超过 500 Mbps，但未验证 TRISENSE 低丢包 UDP 500 Mbps；不承诺模块理论上限。**

## 环境、拓扑与统计口径

| 项目 | A：Router/流量发生端 | B：共享 POP |
| --- | --- | --- |
| 主机 | `10.10.11.11`，当前开发机 | `ts1@10.10.11.214` |
| 运行内核 | `7.0.0-30-generic` | `6.8.0-155-generic` |
| CPU | Xeon E5-2690 v3 @ 2.60 GHz，12 vCPU | 同型号，4 vCPU |
| 内存 | 15986 MiB，原有 Swap 已使用约 2.4 GiB | 3915 MiB，初始 Swap 未使用 |
| 虚拟化/配额 | VMware；可见 cgroup 无 CPU 配额，0–11 可用 | VMware；可见 cgroup 无 CPU 配额，0–3 可用 |
| 测试路径 | ens160，10.10.11.11/24 | ens160，10.10.11.214/24 |
| MTU/速率 | Underlay MTU 1500；vNIC 报告 10000 Mb/s | 相同 |
| 背景 CPU | 预检约 7.1% busy，其他开发服务并存 | 预检约 0.9% busy |
| 工具 | 两端 iperf3 3.16、sysstat 12.6.1、wg 1.0.20210914；现有 trisense-ctl rc4 | 相同工具版本 |

宿主间为同一 IPv4 网段直连路由，未添加网关、NAT、转发、宿主路由或防火墙规则。
每个 Router 使用独立 Namespace、接口、私钥、公钥、Overlay IP 和流量进程；
POP 为一个 Namespace、一个共享加密接口、一个 UDP 46184 监听端口和多个 Peer。
业务地址 `198.18.4.0/24` 仅存在于实验 Namespace；每 Peer 一个独立 iperf3 server 端口。
加密接口在宿主创建后移入 Namespace，保留原 Namespace 的 UDP socket；外层经真实
ens160 到另一台 VM，MTU 抓包可见双机外层地址。不是单机 Namespace 吞吐。

原生 WG 与 TRISENSE 使用同一对机器、各自不变的运行内核、相同 MTU 1420、Peer 数、
TCP 并发数、UDP Payload/目标负载和时长；不调整 governor、IRQ、Offload、sysctl 或宿主网络参数。
Offload 保持预检原状，TSO/GSO/GRO、校验和卸载启用；hypervisor 侧资源争用不可见，未宣称独占物理资源。

关键单 Peer 和多 Peer TCP 各三轮，预热 3 秒、每流有效 30 秒，A/B 顺序交替；
速率单位 Mbps 为十进制，均为单方向接收业务吞吐，不合计正反向。
单 Peer 主对照使用完整 30 秒 receiver summary；多 Peer 聚合主表按接收端秒级时间戳，
在全部流同时活跃的窗口两端各保守排除 1 秒，只汇总完整 interval 的实收 bytes/seconds。
各流独立启动有数秒偏差，实际共同样本长度逐行列出；共同窗口是秒级对齐，
不是毫秒级严格同步测量。CSV 同时保留每流全长均值之和、共同窗口、每 Peer 速率及公平性。
报告时间为 Asia/Shanghai；B 的部分原始工具输出为 UTC，CPU 窗口按 epoch 和主机时区对齐。
不插值或补造丢失的数据。UDP 丢包/Jitter 为全长 receiver summary，不能误读为共同窗口单独统计。

CPU 为整机观察值，busy=usr+nice+sys+irq+soft，按各主机 12/4 vCPU 归一化；
CPU/Gbps 为每轮 busy cores / 实际 goodput，再取中位数，不是把两个中位数相除。
CPU 包含 iperf、内核协议栈、加密、采样和背景活动，**不是模块独占开销**。
软中断和每核心原始 mpstat 均保留。延迟为独立双向 ping 的实际统计，含少量启动边缘；
NIC 计数含宿主背景流量，隔离隧道计数和 Peer RX/TX 另有原始快照。
PPS 从实收 UDP bytes / 明确的 Payload 长度 / 秒数计算，不是 Ethernet Frame PPS。

## 最终输出

| 输出项 | 结果 |
| --- | --- |
| BASELINE_COMMIT | `98405726c78b79a8ff58a80a6df9022f5c87048e` |
| TEST_HOST_A | 10.10.11.11；7.0.0-30-generic；开发机临时安装原正式 rc4 |
| TEST_HOST_B | ts1@10.10.11.214；6.8.0-155-generic；保留原正式 rc4 |
| TEST_CPU_RESOURCES | A 12 vCPU / 15986 MiB；B 4 vCPU / 3915 MiB；E5-2690 v3；VMware；可见 cgroup 无 CPU 配额，hypervisor 侧争用未知 |
| UNDERLAY_TCP_THROUGHPUT | 单流 A→B 6.649 Gbps；B→A 6.797 Gbps；4 流 A→B 18.243 Gbps，中位数 |
| UNDERLAY_UDP_THROUGHPUT | 单流目标 500 Mbps：实收 499.88 Mbps，丢包 0.0248%；更高目标出现丢包/发生端限制 |
| NATIVE_WG_SINGLE_PEER | TCP 正向 1077.37 / 反向 992.93 / 4 流 1157.96 Mbps；UDP500 实收 428.73 Mbps，中位数 |
| TRISENSE_SINGLE_PEER | TCP 正向 1087.38 / 反向 928.67 / 4 流 1182.64 Mbps；UDP500 实收 424.60 Mbps，中位数 |
| NATIVE_WG_MULTI_PEER | 4/8/16 Peer 共同窗 TCP 中位数 2005.32 / 2090.81 / 2396.21 Mbps |
| TRISENSE_MULTI_PEER | 4/8/16 Peer 共同窗 TCP 中位数 1898.63 / 2190.12 / 2344.98 Mbps |
| PEER_1_THROUGHPUT | TRISENSE TCP A→B 1087.38 Mbps，中位数 |
| PEER_4_THROUGHPUT | TRISENSE TCP A→B 聚合 1898.63 Mbps，共同窗中位数 |
| PEER_8_THROUGHPUT | TRISENSE TCP A→B 聚合 2190.12 Mbps，共同窗中位数 |
| PEER_16_THROUGHPUT | TRISENSE TCP A→B 聚合 2344.98 Mbps，共同窗中位数 |
| POP_AGGREGATE_THROUGHPUT | 本机资源下已测 TRISENSE 16 Peer TCP 2.345 Gbps 中位数；不是理论上限或长期承诺 |
| POP_CPU_USAGE | TRISENSE 4/8/16 Peer TCP 中位数约 96.17% / 97.39% / 96.15%；稳定性见下表 |
| CPU_PER_GBPS | TRISENSE 16 Peer TCP：A 2.841、B 1.658 busy cores/Gbps，中位数；整机开销含应用和背景 |
| SMALL_PACKET_PPS | 已完成单 Peer TRISENSE：64/512/1200 B Payload 共同窗约 67510 / 52534 / 46622 datagrams/s；高丢包，8 Peer 未完成 |
| LATENCY_STATUS | MEASURED：Underlay 空载 A/B 平均 RTT 0.302/0.323 ms；负载 RTT 和丢包见表，无生产 SLA 结论 |
| PACKET_LOSS_STATUS | UDP500 低丢包未验证；受控 400 Mbps/16 Peer TRISENSE 全采样丢包 0.1049%；稳定性另列 |
| MTU_STATUS | PASS：Underlay IP 1500；性能隧道 1420；IPv4 纯加密实测内层 1440 / 外层 1500 无分片 |
| STABILITY_STATUS | PASS：8 Peer × 50 Mbps UDP，1800 s，实收 399.982 Mbps，丢包 0.003785%，B CPU 66.76% |
| NATIVE_INTEROPERABILITY | PASS：TRISENSE Router→WG POP、WG Router→TRISENSE POP，各双向 3/3 Ping、握手与 RX/TX 增长 |
| PERFORMANCE_REGRESSION | NO_CONFIRMED：关键单 Peer 中位差异 −6.47%～+2.13%；4/8/16 Peer 共同窗约 −5.32% / +4.75% / −2.14%，未见明确可重复 >10% 退化 |
| PERFORMANCE_BOTTLENECK | 4 vCPU POP 近饱和；UDP RcvbufErrors、实际 TX 未达目标及过载建流错误；不能确定归因于单一组件 |
| CORE_DATAPATH_UNCHANGED | YES，冻结范围 git diff 与两个正式 DEB SHA256 均一致 |
| SDK_UNCHANGED | YES，SDK/CLI 核心相对指定基线未变，未重建 |
| KERNEL_HEALTH | PASS_WITH_ENV_NOTICES：无新增 WARNING 调用栈/Oops/Panic，taint 12288→12288；DRM workqueue 提示保留 |
| RESOURCE_CLEANUP | PASS：A 软件包清单逐项恢复，B 保留正式 rc4；两端模块集合/Namespace/地址/全路由恢复，密钥和实验进程清除 |
| REMAINING_RISKS | UDP500 低丢包、完整 8 Peer PPS、长期生产稳定性和理论上限未验证；VMware/背景负载与 DRM workqueue 提示保留 |
| COMMIT_ID | 结果提交可由 `git log -1 --format=%H -- docs/K04_RESULTS.md` 获取；最终答复给出实际提交 ID |
| K04_STATUS | **PASS** |
| K05_READY | **YES**，本轮未进入 K05 |


## 功能、性能及环境限制的区分

| 项目 | 结果与边界 |
| --- | --- |
| 核心功能 | PASS：已完成真实独立 Peer、共享 POP、多 Peer 并发、双向通信、握手及计数增长、两向原生协议互操作 |
| 性能基线 | PASS（保留环境限制）：关键三轮对照有效；中位数及范围均保留，未发现明确可重复的超过 10% 退化，不证明统计等效或更快 |
| 环境限制 | 4 vCPU POP 在多 Peer TCP 下约 96%–98% busy；UDP 高负载/小包受 CPU、应用/网络栈和发生端资源限制；部分目标 TX 未达到 |
| INVALID / ENVIRONMENT_LIMITED | 两种模块均出现过载建流错误，失败样本排除有效吞吐汇总；不确定归因于某个内核或工具缺陷 |
| NOT_TESTED | TRISENSE 8 Peer/64 B PPS、两种模块 8 Peer/512 B 与 1200 B PPS 未完成；按 FINAL CLOSE 不再补测 |
| 稳定性与清理 | PASS：本轮实际 30 分钟运行与资源恢复均通过，不以历史 K03 验收替代 |

## 原生 IP 性能基线

| 场景 | 实收 Mbps，中位数（范围） | B 整机 CPU % | 三轮 TCP 重传总数 |
| --- | --- | --- | --- |
| TCP 单流 A→B | 6648.99 (6145.52–6791.31) | 34.37 (31.48–38.10) | 628 |
| TCP 单流 B→A | 6797.27 (6699.54–6954.99) | 19.97 (18.76–20.64) | 1827 |
| TCP 4 流 A→B | 18243.43 (14450.98–18925.74) | 83.15 (80.83–83.33) | 7906 |

| UDP 场景，A→B，Payload 1200 B | 独立进程数 | 目标 Mbps/进程 | 实际 TX Mbps | 实收 Mbps | 丢包 % | B CPU % |
| --- | --- | --- | --- | --- | --- | --- |
| ip-udp-1000 | 1 | 1000.0 | 1000.73 | 860.89 | 13.9771 | 53.05 |
| ip-udp-2000 | 1 | 2000.0 | 1274.98 | 1098.74 | 13.8226 | 56.15 |
| ip-udp-4000 | 1 | 4000.0 | 1369.53 | 1146.85 | 16.2546 | 60.05 |
| ip-udp-500 | 1 | 500.0 | 500.00 | 499.88 | 0.0248 | 38.23 |
| ip-udp-p4-250 | 4 | 250.0 | 999.98 | 972.64 | 2.7098 | 76.71 |
| ip-udp-p4-500 | 4 | 500.0 | 1999.96 | 1611.52 | 18.5504 | 94.47 |

## 单 Peer 同条件对照

| 场景，MTU 1420 | 原生 WG Mbps，中位数（范围） | TRISENSE Mbps，中位数（范围） | TRISENSE 相对差异 |
| --- | --- | --- | --- |
| TCP 单流 A→B | 1077.37 (1037.05–1112.92) | 1087.38 (906.80–1107.15) | +0.93% |
| TCP 单流 B→A | 992.93 (985.63–1102.90) | 928.67 (868.33–1072.00) | -6.47% |
| TCP 4 流 A→B | 1157.96 (949.64–1192.16) | 1182.64 (1092.56–1220.84) | +2.13% |
| UDP 目标 500 Mbps，1200 B，A→B | 428.73 (409.61–432.41) | 424.60 (413.21–435.78) | -0.96% |

| 单 Peer UDP，A→B，Payload 1200 B | 实际 TX Mbps | 实收 Mbps | 丢包 % | Jitter ms | POP socket RcvbufErrors 增量 |
| --- | --- | --- | --- | --- | --- |
| wireguard-single-udp-1000 | 759.44 | 537.81 | 29.1796 | 0.0164 | 521673 |
| wireguard-single-udp-1500 | 848.56 | 582.61 | 31.3413 | 0.0063 | 671052 |
| wireguard-single-udp-500-r1 | 500.00 | 428.73 | 14.2539 | 0.0042 | NOT_COLLECTED |
| wireguard-single-udp-500-r2 | 504.14 | 409.61 | 18.7486 | 0.0298 | 287627 |
| wireguard-single-udp-500-r3 | 499.99 | 432.41 | 13.5101 | 0.0040 | 226306 |
| wireguard-single-udp-750 | 717.55 | 502.45 | 29.9800 | 0.0104 | 539165 |
| trisense-single-udp-1000 | 862.20 | 560.68 | 35.0118 | 0.0413 | 692885 |
| trisense-single-udp-1500 | 750.56 | 504.28 | 32.8206 | 0.0163 | 612728 |
| trisense-single-udp-500-r1 | 503.20 | 435.78 | 13.4086 | 0.0076 | 226569 |
| trisense-single-udp-500-r2 | 514.93 | 413.21 | 19.7553 | 0.0042 | 287182 |
| trisense-single-udp-500-r3 | 500.00 | 424.60 | 15.0800 | 0.0049 | 265981 |
| trisense-single-udp-750 | 755.05 | 578.00 | 23.3974 | 0.0340 | 428981 |

## 共享 POP 聚合 TCP

| 实现 | Peers | 各轮实际活跃数 | 聚合 Mbps，中位数（范围） | 共同窗口每 Peer Mbps 全范围 | Jain 指数中位数 | 完整共同样本 s/Peer 范围 |
| --- | --- | --- | --- | --- | --- | --- |
| wireguard | 1 | 1,1,1 | 1077.37 (1037.05–1112.92) | 1054.17–1068.46 | 1.0000 | 27.0–27.0 |
| trisense | 1 | 1,1,1 | 1087.38 (906.80–1107.15) | 912.34–1103.26 | 1.0000 | 27.0–27.0 |
| wireguard | 4 | 4,4,4 | 2005.32 (1968.06–2094.99) | 279.32–662.01 | 0.9369 | 26.0–26.0 |
| trisense | 4 | 4,4,4 | 1898.63 (1722.92–2211.99) | 235.75–644.23 | 0.9495 | 25.0–26.0 |
| wireguard | 8 | 8,8,8 | 2090.81 (2073.95–2237.43) | 144.37–349.74 | 0.9495 | 24.0–25.0 |
| trisense | 8 | 8,8,8 | 2190.12 (1970.90–2260.84) | 156.06–365.25 | 0.9653 | 24.0–26.0 |
| wireguard | 16 | 16,16,16 | 2396.21 (2327.36–2432.77) | 99.84–182.76 | 0.9863 | 21.0–22.0 |
| trisense | 16 | 16,16,16 | 2344.98 (2318.32–2433.54) | 101.58–182.21 | 0.9893 | 20.0–24.0 |

| 场景，A→B，UDP Payload 1200 B | Peers | 目标 Mbps/Peer | 实际合计 TX Mbps | 共同窗实收 Mbps | 全采样丢包 % | 共同窗 Jain | B CPU % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| trisense-multi-16-udp-controlled400 | 16 | 25.00 | 399.99 | 398.59 | 0.1049 | 0.9999 | 81.97 |
| trisense-multi-4-udp-controlled400 | 4 | 100.00 | 399.99 | 399.28 | 0.1562 | 1.0000 | 71.96 |
| trisense-multi-4-udp500 | 4 | 500.00 | 2014.02 | 968.24 | 51.4901 | 0.9991 | 99.61 |
| trisense-multi-8-udp-controlled400 | 8 | 50.00 | 399.99 | 399.98 | 0.0011 | 1.0000 | 70.24 |
| trisense-multi-8-udp500 | 8 | 500.00 | 3138.73 | 682.50 | 75.6806 | 0.9952 | 99.90 |
| wireguard-multi-16-udp-controlled400 | 16 | 25.00 | 399.99 | 398.67 | 0.0651 | 0.9999 | 83.42 |
| wireguard-multi-16-udp500 | 16 | 500.00 | 3543.08 | 497.99 | 83.3840 | 0.9730 | 99.98 |
| wireguard-multi-4-udp-controlled400 | 4 | 100.00 | 399.99 | 399.64 | 0.1405 | 1.0000 | 69.36 |
| wireguard-multi-4-udp500 | 4 | 500.00 | 2002.78 | 941.36 | 51.4686 | 0.9959 | 99.69 |
| wireguard-multi-8-udp-controlled400 | 8 | 50.00 | 399.99 | 396.31 | 0.4787 | 0.9999 | 65.81 |
| wireguard-multi-8-udp500 | 8 | 500.00 | 2992.76 | 619.08 | 78.6055 | 0.9975 | 97.91 |

## CPU 与每 Gbps CPU 消耗

| 实现，TCP A→B | Peers | A CPU % | B CPU % | B 最高单核均值 % | B 单核采样峰值 % | B 软中断 % | A busy cores/Gbps | B busy cores/Gbps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wireguard | 1 | 22.03 | 69.21 | 96.85 | 100.00 | 29.20 | 2.431 | 2.573 |
| trisense | 1 | 22.80 | 69.91 | 94.44 | 100.00 | 29.68 | 2.519 | 2.795 |
| wireguard | 4 | 41.79 | 95.92 | 97.75 | 100.00 | 43.83 | 2.407 | 1.914 |
| trisense | 4 | 38.85 | 96.17 | 97.86 | 100.00 | 43.08 | 2.455 | 2.027 |
| wireguard | 8 | 44.78 | 97.42 | 98.48 | 100.00 | 45.50 | 2.534 | 1.861 |
| trisense | 8 | 45.67 | 97.39 | 98.42 | 100.00 | 44.74 | 2.502 | 1.795 |
| wireguard | 16 | 56.15 | 96.53 | 96.71 | 100.00 | 43.48 | 2.812 | 1.611 |
| trisense | 16 | 55.69 | 96.15 | 96.72 | 100.00 | 43.31 | 2.841 | 1.658 |

## 小包 PPS

| 实现，A→B | Peers | UDP Payload B | 实际合计 TX Mbps | 共同窗实收 Mbps | 接收 UDP datagrams/s | 全采样丢包 % | A CPU % | B CPU % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wireguard | 1 | 64 | 39.30 | 27.51 | 53738 | 30.208 | 30.25 | 71.69 |
| trisense | 1 | 64 | 44.80 | 34.57 | 67510 | 23.586 | 32.79 | 74.52 |
| wireguard | 1 | 512 | 310.67 | 223.76 | 54630 | 29.215 | 30.55 | 75.95 |
| trisense | 1 | 512 | 286.71 | 215.18 | 52534 | 24.371 | 30.34 | 72.51 |
| wireguard | 1 | 1200 | 500.00 | 408.77 | 42581 | 17.979 | 26.75 | 69.93 |
| trisense | 1 | 1200 | 500.00 | 447.57 | 46622 | 10.347 | 28.63 | 67.30 |

## 延迟与丢包

| 实现 | 负载 | A Ping 平均 RTT ms，中位数 | A Ping 最大 RTT ms | B Ping 平均 RTT ms，中位数 | A Ping 最大丢包 % |
| --- | --- | --- | --- | --- | --- |
| wireguard | 单 Peer TCP | 9.666 | 28.472 | 9.607 | 0.000 |
| wireguard | 单 Peer UDP500 | 2.366 | 29.197 | 2.138 | 0.617 |
| wireguard | 16 Peer TCP | 3.891 | 19.781 | 4.056 | 0.610 |
| wireguard | 16 Peer UDP400 合计 | 0.652 | 4.962 | 0.723 | 0.000 |
| trisense | 单 Peer TCP | 9.200 | 30.959 | 9.403 | 0.000 |
| trisense | 单 Peer UDP500 | 1.812 | 30.381 | 1.716 | 1.852 |
| trisense | 16 Peer TCP | 3.967 | 16.049 | 4.010 | 0.610 |
| trisense | 16 Peer UDP400 合计 | 0.718 | 3.102 | 0.574 | 0.000 |

## MTU 验证

| 验证 | 原生 WireGuard | TRISENSE |
| --- | --- | --- |
| IPv4 Underlay DF Ping | ICMP Payload 1472 B（IP 1500 B）成功；1473 B 本地报 mtu=1500 | 共用相同 Underlay |
| 性能实验隧道 MTU | 1420 B | 1420 B |
| 隧道 DF Ping 上界 | ICMP Payload 1392 B / 内层 IP 1420 B 成功；1393 B 本地拒绝 | 相同 |
| 仅实验隧道设为 1440 的 IPv4 边界验证 | ICMP Payload 1412 B / 内层 IP 1440 B 成功；1413 B 本地拒绝 | 相同 |
| 外层真实 ens160 抓包 | 1420 内层对应外层 IP 1480 B；1440 内层对应 1500 B，offset=0、无 MF 分片 | 相同 |
| 物理/虚拟网卡 MTU 修改 | 无 | 无 |

本次实测 IPv4 Underlay MTU 1500 时，纯加密路径可承载内层 IP 1440 B；
性能对照统一使用更保守的隧道 MTU 1420 B，没有用 MTU 调整提高对照成绩。
ICMP Payload 不含 20 B IPv4 + 8 B ICMP 头；UDP Payload 也不含内层 20 B IP + 8 B UDP 头。
1420/1440 是内层 IP Packet/隧道 MTU，1500 是 Underlay IP MTU；
抓包中的外层 UDP Payload 1452/1472 又包含原生加密协议开销，不能混为同一口径。

首轮 tcpdump 默认短暂启用混杂标志，退出后已恢复，日志保留进入/退出记录；
后续脚本改用 `-p`。FINAL CLOSE 后没有重复 MTU 测试，表中保留原始真实结果。
没有引入 GRE 或 OVS，其额外封装 MTU 未测试。

## 原生协议互操作

| Router → POP | Router→POP Ping | POP→Router Ping | 握手与计数 |
| --- | --- | --- | --- |
| TRISENSE → 原生 WG | 3/3，0% 丢包 | 3/3，0% 丢包 | 真实握手，RX/TX 非零且增长 |
| 原生 WG → TRISENSE | 3/3，0% 丢包 | 3/3，0% 丢包 | 真实握手，RX/TX 非零且增长 |

公开 Peer 状态和 Ping 原文保留；未增加互操作性能矩阵。

## 基础稳定性

| 项目 | 真实结果 |
| --- | --- |
| 条件 | TRISENSE，8 个独立 Peer，A→B；每 Peer 50 Mbps UDP，Payload 1200 B；MTU 1420；预热 3 s + 有效 1800 s |
| 聚合业务实收 | 399.982 Mbps；每 Peer 49.99659–49.99886 Mbps |
| UDP 丢包 / PPS | 0.003785% / 41665 datagrams/s |
| CPU | A 74.01%；B 66.76%；B 最高单核均值 76.05%，软中断 16.08% |
| 握手 | 8 Peer 全程存在，每 Peer 观察到 16 次不同握手时间；分钟快照最大年龄 83.3 s（离散采样，不是连续年龄最大值） |
| Peer 流量计数 | RX 增量 94960306656 B，TX 增量 9895204 B；各 Peer 计数单调且首尾 RX/TX 均增长，口径不同于 iperf 业务 bytes |
| A 内存 | MemAvailable 10306.85→10344.67 MiB，范围 10295.12–10358.89；SUnreclaim 687.53→687.43 MiB |
| B 内存 | MemAvailable 3302.96→3326.46 MiB，范围 3302.91–3343.57；SUnreclaim 73.40→72.82 MiB |
| 判断 | PASS：无连接异常、计数回退、持续异常内存增长或新增内核异常调用栈；保留实际少量丢包 |

| 相对分钟区间 | 实收 Mbps | UDP 丢包 % | A CPU % | B CPU % |
| --- | --- | --- | --- | --- |
| 0–5 | 399.991 | 0.000768 | 74.24 | 62.83 |
| 5–10 | 399.973 | 0.005576 | 73.90 | 65.95 |
| 10–15 | 399.982 | 0.003760 | 73.92 | 67.99 |
| 15–20 | 399.974 | 0.005144 | 74.04 | 67.09 |
| 20–25 | 399.991 | 0.001296 | 73.89 | 70.80 |
| 25–30 | 399.966 | 0.006168 | 74.09 | 65.94 |

五分钟分段来自实际接收端完整 interval，CPU 按 epoch 对齐；边界存在秒级采样误差。


这是一次约 30 分钟基础持续运行验证，不是长期生产稳定性认证。
内存为整机 MemAvailable / SUnreclaim 观察值，包含背景活动、页缓存和工具进程，
不能只凭一个前后差值证明或否定资源泄漏；结合分钟快照、Peer 连续传输和清理结果判断。
没有追加 24/72 小时测试。

## 内核健康与清理

| 检查 | A | B |
| --- | --- | --- |
| 宿主地址、IPv4/IPv6 全路由、Namespace | 恢复原始基线 | 恢复原始基线 |
| 模块集合 | 与测试前逐项一致 | 与测试前逐项一致，trisense 保持加载、引用 0 |
| 正式包 / DKMS / 磁盘模块 | 本轮 rc4 已正常 purge，无残留；完整软件包清单 added/removed 均为空 | rc4 两包保留，155 DKMS installed，原正式模块路径保留 |
| 新增依赖 | 本轮五个包全部 purge；未做 autoremove | 同样移除新增五包，保留原有 sysstat/tcpdump/ethtool |
| 实验进程/接口/密钥 | 停止并删除，仅操作已记录资源 | 同左；额外远端 helper 删除，原 delivery 目录保留 |
| 内核健康 | taint 12288→12288，无异常调用栈，包卸载后日志增量为空 | 同左；保留 DRM workqueue 环境提示 |

首轮抓包经 libpcap/libibverbs 引入了原集合中不存在的 `ib_core`（时间与首轮 MTU 抓包一致），
常规依赖清理后仍存在，确认引用 0、无 RDMA 设备后用普通 rmmod 移除；最终模块集合精确恢复。
没有卸载原集合模块，没有强制操作。A 依赖卸载曾遇到仍在运行的本轮正式卸载器持有 dpkg 锁，
等待其正常结束后重试成功；未删除锁或强制结束包管理。


测试机在本阶段新增 `drm_fb_helper_damage_work hogged CPU for >10000us` workqueue 警告级日志，
其函数属于 framebuffer/DRM，未出现 TRISENSE/WireGuard 异常调用栈；作为环境干扰保留，
不声称完全没有新增警告日志，也不未经证明地归因为吞吐波动的确定原因。

## INVALID、环境限制与未验证项

- 原生 WireGuard 和 TRISENSE 的 16 Peer 高负载 UDP 均出现
  `unable to read from stream socket: Resource temporarily unavailable`；
  原生 8 Peer/64 B Payload 在批量启动后也有建流错误。失败客户端未形成完整采样，
  原始 client/server、CPU、Peer 和接口结果全保留，归类 INVALID / ENVIRONMENT_LIMITED，
  不计入有效吞吐。错误后原有 16 Router 均可 Ping 通，双向通信和内核状态另有记录。
  未充分证明某个确定的内核或工具缺陷；依据 FINAL CLOSE 停止排查与过载复测。
- 已完成的小包 PPS 仅为单 Peer、三个 Payload 长度的少量样本。8 Peer/64 B 原生样本无效，
  对应 TRISENSE 及两种实现 8 Peer/512 B、1200 B 未完成，按最终授权不再作为门禁。
  PPS 高负载实际 TX 常达不到目标，CPU、软件发生端及接收端限制明显；不将单次较高值称为实现优势。
- UDP 接收 Namespace 出现大量 RcvbufErrors，且部分目标发送速率未达到；这支持存在应用/
  网络栈/CPU 资源限制，但不能据此把全部丢包确定归因到一个组件。未调 socket 缓冲、
  sysctl、IRQ、Offload 或 CPU 参数掩盖原始结果。
- 没有验证低丢包 UDP 500 Mbps。单 Peer TCP 短样本超过 500 Mbps，不能推导所有包长、
  多 Router 同时满 500 Mbps 或完整未来业务路径的保证。
- Underlay 已观察到的 TCP 4 流最高约 18.93 Gbps，vNIC 标称 10 Gbps 与虚拟路径实测不等同；
  未证明绝对带宽上限。加密多 Peer TCP 已接近 4 vCPU POP 资源上限，不能称为模块理论性能上限。
- VMware 调度/宿主争用不可完全观测，A 有其他开发服务并存，背景负载和每轮范围均保留。
  30 分钟、两种当前运行内核的结果不覆盖长期生产稳定性、其他机器或完整转发路径。
- SDK/CLI 核心、密码学、报文、握手、AllowedIPs、Namespace/RTNL/RCU 和数据面没有修改。
  本轮没有比较 Proj QUIC+OVS，没有开发 GRE、OVS、SDK、管理面或生产部署。

## 原始数据与复核

`docs/validation/k04/measurements.csv` / `measurements.json` 提供逐次有效速率、
每 Peer、共同窗口、CPU、软中断、PPS、RTT、丢包、Jitter、重传、NIC/隧道计数和已采集的 UDP socket 错误。
较早样本尚未采集 SNMP，标为 NOT_COLLECTED/null，不以 0 补造。
`failed-measurements.json` 列出每个无效样本及客户端错误；`attempts/` 保存全部失败原始记录。
原始终端 `.log.gz` 保留原始换行/控制字符；各测试 `.json.gz` 保留 client/server 完整 JSON、双端 mpstat、Ping 和前后公开快照；
`SHA256SUMS` 固定原始数据与汇总，gzip 只是无损存储。

```sh
python3 lab/k04-summarize.py
sha256sum -c docs/validation/k04/SHA256SUMS
```

原生 IP 初次采样与 rc4 安装短暂重叠，已停止且未纳入有效数据，安装完成后重新采集原生基线；
初次启动记录为 `baseline-install-overlap-discarded.log.gz`。
FINAL CLOSE 时停止的 `single-low` 补测没有完整结果，只保留中止日志，不计为低负载实测。
iperf2 在最终收敛前已开始安装，但没有运行性能测试，收尾时移除。

仅停止于 K04。K05_READY 只表示具备进入下一阶段实测的条件；本轮没有进入 K05。
