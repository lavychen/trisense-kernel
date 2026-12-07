# K05 实际接入架构验证结果

日期：2026-12-07（Asia/Shanghai）。**K05_STATUS：PASS；ARCHITECTURE_GO：YES；PROJ_INTEGRATION_READY：YES（数据面原型）**。

冻结基线 `1f234465a8cb702fdebd9427b092e66e668aacf4`，正式包 `0.3.0~rc4`。
只新增 `lab/ovs-gre/`、本阶段文档和公开实测证据。没有修改内核核心、官方快照、命名补丁、selector、
SDK、CLI 或软件包，没有修改 Proj、重启、切换内核、调优或加入新逐包转发组件。
拓扑、安全边界、OpenFlow 动作和复现方式见 [K05_ARCHITECTURE.md](K05_ARCHITECTURE.md)。

## 最终输出

| 输出项 | 实测结论 |
| --- | --- |
| BASELINE_COMMIT | `1f234465a8cb702fdebd9427b092e66e668aacf4` |
| OVS_VERSION | 两端 Ubuntu 官方 `3.3.9-0ubuntu0.24.04.1` |
| OVS_KERNEL_DATAPATH | PASS：`datapath_type=system`、`system@ovs-system`；两个独立 Network Namespace/DB/datapath |
| TRISENSE_GRE_OVS_CONNECTIVITY | PASS：Test01 双向真实业务、握手和逐段抓包 |
| SHARED_ACCESS_INTERFACE | PASS：每 POP 一个共享 TRISENSE 接口；POP AllowedIPs 仅接入 /32 |
| SHARED_GRE_ACCESS_PORT | PASS：每 POP 一个 flow-based GRE Access Port，最多 8 个真实活跃接入 Peer |
| PEER_IDENTITY_BINDING | PASS：独立公钥绑定唯一接入 /32，再匹配 Access Port/tun_src/key/业务源 /24 |
| OVERLAPPING_TENANT_ISOLATION | PASS：两租户各两 Router、相同 LAN 地址，nonce+端点身份+目标端抓包 |
| UNAUTHORIZED_GRE_KEY_REJECT | PASS：其他租户 Key、未知 Key、Backbone 上的 Access Key 均拒绝 |
| SPOOFED_PEER_SOURCE_REJECT | PASS：Peer1 加密使用 Peer3 接入源 /32，发送端可见，POP 明文/目标端未到达 |
| UNAUTHORIZED_LAN_SOURCE_REJECT | PASS：越权源确实到达解密后 GRE，被 OVS 拒绝，目标端无对应 nonce |
| UNENCRYPTED_GRE_BYPASS_REJECT | PASS：实际物理探针攻击 Access/宿主/Backbone，未绕过 Access 认证；仅限文中明确的骨干可信边界 |
| AUTHORIZATION_REVOCATION | PASS：先暖化内核缓存，撤销 OpenFlow 授权或删除 Peer 后请求不能继续到达目标 |
| GRE_BACKBONE_CONNECTIVITY | PASS：A/B 实际 ens160 跨设备双 POP，双向 GRE TEB，独立端点/Key/计数 |
| CROSS_POP_TENANT_ISOLATION | PASS：两租户重叠地址均返回正确端点身份，另一租户 Key/标识未泄漏 |
| KERNEL_FORWARDING_PROOF | PASS：10 个性能样本有内核 Flow 与计数；B Hit 99.99427%–100%，Lost 增量全部 0 |
| SINGLE_PEER_THROUGHPUT | TCP 共同有效窗口中位数 526.62 Mbps，3 轮 |
| MULTI_PEER_THROUGHPUT | 4/8 Peer TCP 中位数 1418.39/1761.37 Mbps；UDP400 共同窗 396.42 Mbps，丢包 0.7368% |
| POP_CPU_USAGE | B TCP 1/4/8 Peer：54.53%/87.70%/95.53%；整机 4 vCPU，含背景 |
| OVS_USERSPACE_CPU | B TCP 1/4/8 Peer：0.344%/0.214%/0.185%（100%=一核） |
| CPU_PER_GBPS | B TCP 1/4/8 Peer：4.244/2.465/2.181 busy cores/Gbps，各轮比值中位数 |
| EFFECTIVE_MTU | IPv4 DF 串联接入/骨干最大成功业务 IP 1398 B；双向边界及外层长度/分片证据保留 |
| RECOMMENDED_MTU | 1360 B；IPv4 TCP MSS 1320 B。实测上界不是对其他封装环境的保证 |
| PERFORMANCE_BOTTLENECK | 8 Peer 时 B 4 vCPU 接近饱和、Softirq 较高；A 同时承担双端业务/Router/辅助 POP；共享 VMware 链路，不能证明绝对上限 |
| CORE_DATAPATH_UNCHANGED | YES：kernel、快照、补丁、selector、正式包未修改；使用原 SHA256 匹配 rc4 |
| SDK_UNCHANGED | YES：SDK 和 CLI 核心均无 diff |
| KERNEL_HEALTH | PASS：两端 dmesg 锚定增量中无新增 Warning 调用栈、Oops、Panic；taint 保持 12288 |
| RESOURCE_CLEANUP | PASS：本轮 Namespace/私有 OVS/Peer/密钥/路由/入口规则已清理；A 原包/模块/网络恢复，B 保留 rc4；官方依赖更新见下文 |
| REMAINING_RISKS | 可信明文 Backbone、静态 IPv4 路由/邻居、有限 VM/短样本/UDP 少量丢包；不含生产控制面、长期 HA 或公网骨干加密 |
| COMMIT_ID | 见本文件所属 Git 提交；交付回复提供完整提交 ID |
| K05_STATUS | **PASS** |
| ARCHITECTURE_GO | **YES**，仅为本次数据面原型范围 |
| PROJ_INTEGRATION_READY | **YES**，表示具备后续集成条件，不表示生产部署完成；本轮未修改 Proj |

## 环境与四组实验

A 为 `10.10.11.11 / 7.0.0-30-generic`，12 vCPU、约 16 GiB；B 为
`ts1@10.10.11.214 / 6.8.0-155-generic`，4 vCPU、约 4 GiB，均 VMware、Xeon E5-2690 v3。
原 ens160 IP/MTU 1500、物理配置、默认路由和现有业务防火墙保持原样。
A 原无正式 TRISENSE 包，本轮临时安装原正式 rc4；B 保留原 rc4。官方包 SHA256：

- DKMS：`b01f4f0da5dac8028e1a9db817024534ac95e42ead074943eac605885ecb1041`。
- tools：`0fd448bcd57aa030e6fa09dfb750ccde16b5d0bb53190a24f647d240b26a0be4`。

Test01 是 A 单 Router/LAN → 加密 UDP → B 共享 TRISENSE → OVS GRE Access →
B 实验业务 Namespace。双向 Ping 各 3/3，UDP 返回正确端点身份。
真实握手、GRE TEB（0x6558）/Key、加密外层、源/目的 MAC、OpenFlow/内核 Flow 及计数均已保留。
不以配置或模块编译成功推断运行通过。

Test02 是 A 四个独立 Router/Peer/LAN → B 同一个共享 TRISENSE/Access Port。
A1/A2 与 B1/B2 分别复用 `192.168.101.1`、`192.168.102.1`；四个方向均通过 Ping 与
独立端点身份/nonce 检查。另一租户 Key、未知 Key、越权 LAN 源、伪造 Peer 接入源、
未知目的、删除授权和删除 Peer 均被拒绝。发送端明文抓包确认七类探针确实发出；
Key/LAN 源/未知目的等探针在 POP 解密后可见，对应目标端无 nonce。
未知目的测试使 table 10 默认 drop 计数 0→1。撤销前已重复业务请求并记录有命中的缓存 Flow；
正常撤销后等待 1 s，新的 nonce 不能到达目标。实验不承诺零时延原子撤销 SLA。
主动 ARP 探针与合法 Tenant A nonce 均未出现在 Tenant B 端口抓包。

Test03 是 A 的 Router1/3 → B POP → 实际跨设备 Backbone → A 独立 POP → Router2/4。
两台设备分别运行独立 OVS 数据库、daemon、Namespace 和 Kernel Datapath。双租户四个方向
均返回各自正确目标身份；相同 LAN 地址不串租户，错租户 Key 不进入目标端。
两端 Access/Backbone 抓包、实际独立端点/Key、OpenFlow 和内核计数证明完整路径。

未加密注入使用 raw Ethernet/IP/GRE 实际从 A 的 ens160 发到 B 的 MAC，
B 物理抓包确认到达。攻击 Access 地址、宿主地址，以及向 Backbone 地址伪造 Access 源/Key，
目标端均没有注入 marker；另验证即使匹配可信 Backbone 源，Access Key 也不能在 Backbone Port 授权。
入口 netdev 规则和默认 drop 的实际计数保留。Access Endpoint 不存在于宿主或明文入口接口上。
**Backbone 本身为明确可信实验网络，未验证对持有完整可信骨干授权元组的恶意节点的防护；
GRE Key/源 IP 不是骨干认证，不能将本结果扩展为公网骨干安全结论。**

## Test04：纯转发性能

所有业务 iperf3 客户端/服务端都在 A 的独立 LAN/业务 Namespace，B 不运行业务接收进程。
正向路径：A Router 加密 → B 解密/OVS Access → B GRE Backbone → A OVS Backbone/业务 veth。
每个报文在 B 只经过一次 POP、一次解密，反向 ACK 经 B 加密；共享 ens160 上有 A→B 加密和
B→A 明文两条链路。不是 K04 的业务接收拓扑，也不直接推导相对性能退化。

每个 TCP 场景恰好三轮，每轮预热 3 s、有效 30 s，MTU 1360。下表吞吐是接收端共同有效窗
的完整 interval 速率之和；每流开始时间为秒级记录，保守排除边缘各 1 s，未插值。
CPU 为对应有效窗完整 1 s 样本，busy=usr+nice+sys+irq+soft，含背景和实验控制开销。
OVS CPU 为独立 ovs-vswitchd 进程的 pidstat 均值，100%=一核；CPU/Gbps 先逐轮相除再取中位数。

| Peer | TCP Mbps 中位数 | 三轮实际 Mbps | B CPU % | B Softirq % | B 最高核心均值 % | B OVS CPU %/一核 | B busy cores/Gbps | RTT 均值 ms 中位数 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 526.62 | 509.37 / 526.62 / 541.03 | 54.53 | 33.78 | 93.08 | 0.344 | 4.244 | 7.961 |
| 4 | 1418.39 | 1418.39 / 1453.90 / 1360.04 | 87.70 | 61.19 | 94.05 | 0.214 | 2.465 | 53.099 |
| 8 | 1761.37 | 1732.98 / 1819.88 / 1761.37 | 95.53 | 68.14 | 98.12 | 0.185 | 2.181 | 43.551 |

8 Peer 受控 UDP 一组，应用 Payload 1200 B，每 Peer 50 Mbps，预热 3 s、有效 30 s。
全时段实收 396.978 Mbps，共同窗口 396.418 Mbps，
丢包 0.736756%（9210 包），Ping 丢包 0.000%，
平均 RTT 2.047 ms、最大 38.260 ms。
B CPU 51.80%，A CPU 89.42%；A 同时承担业务两端、Router 和辅助 POP，
不是空闲发生器。没有调缓冲区、关闭安全机制或追加过载测试来消除这部分实际丢包。

各样本实际活跃 B Peer 数等于 1/4/8，按每把公钥 RX/TX 独立增长核对。
所有性能样本均有真实 receiver summary，没有出现本轮 iperf3 过载建流错误。
B Datapath Hit 占比最低 99.99427%，10 个样本 Lost 增量全部 0；
内核 Flow 有 tunnel 元组、包/字节数和 GRE/veth 输出动作。正常 Flow Miss 和用户态安装流表存在，
ovs-vswitchd 少量 CPU 不代表逐包用户态转发。部分共享 GRE 系统 Port 的 RX 统计为 0/未知，
不将该字段作为反证或伪造增长；证据使用真实 Kernel Flow、Hit/OpenFlow 和 Peer 计数。

8 Peer TCP B 接近 4 vCPU 饱和、Softirq 较高，A 也有较高整机负载；单 Peer 某核心均值超过 90%。
这支持当前 CPU/内核协议栈及发生/接收资源是主要约束，不能确定唯一函数、VMware 调度或绝对性能上限。
未观测到的 hypervisor 侧争用不作确定归因。不扩展 16/32/64 Peer、PPS、极端 UDP 或完整 K04 对照。

## 实际 MTU

在两条加密 Access 和真实跨设备 Backbone 串联路径上，初始业务 MTU 1360 的 DF Ping 成功。
随后仅将实验 LAN/GRETAP 提到 1400，用实际 DF Ping 探测：

| 业务 IPv4 总长度 B | 正向实测 |
| --- | --- |
| 1360 | 成功 |
| 1380 | 成功 |
| 1390 | 成功 |
| 1398 | 成功 |
| 1399 | 拒绝/失败（保留原文） |
| 1400 | 拒绝/失败（保留原文） |

反向 1398 B 同样成功，上界后一字节的拒绝原文保留。
Access GRE 外层最大正常 IP 长度 1440 B，实际 TRISENSE UDP 外层 IP 最大 1500 B；
Backbone 对解封后的 Ethernet 帧重新封装，其相应 GRE IP 长度 1440 B，未叠加两层 GRE。
边界成功报文 offset=0、无 MF，未观察到异常 IP 分片；超界由实验路径 MTU 拒绝。
推荐 Router 业务 MTU **1360**、IPv4 TCP MSS **1320**；本路径可用上界 1398 B
对应基础 IPv4 TCP MSS 1358 B，但本轮不将上界作为其他环境的默认值。
物理 MTU 和已有网络未修改。

## 资源共享规模

| 场景 | Router / Peer | 租户 | POP TRISENSE 接口 | GRE Access Port | GRE Backbone Port | OVS Bridge | OpenFlow 规则 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Test01 | 1 / 1 | 1 | B 1 | B 1 | 0 | B 1 | B 6 |
| Test02 | 4 / 4 | 2 | B 1 | B 1 | 0 | B 1 | B 10 |
| Test03 / MTU | 4 / 4 | 2 | 每 POP 1，共 2 | 每 POP 1，共 2 | 每 POP 1，共 2 | 每 POP 1，共 2 | 每 POP 10，共 20 |
| Test04 最大 | 8 / 8，接入 B | 8 个独立实验上下文 | 每 POP 1，共 2；A 无接入 Peer | 每 POP 1，共 2；A Access 空闲 | 每 POP 1，共 2 | 每 POP 1，共 2 | 每 POP 34，共 68 |

Test04 A 的每个业务端点使用一个 veth Port；B 多 Router 接入始终只有一个 TRISENSE 接口和
一个共享 GRE Access Port，没有每 Router POP GRE Port。没有创建 200 客户/1000 Peer。

## 内核健康、清理与限制

全部实验进程、私有 OVS daemon、Namespace、Bridge/Port/Flow、Peer、临时密钥、
实验路由和 Namespace 内入口规则已清理。宿主地址、IPv4/IPv6 全路由、Namespace、防火墙
及模块集合均与本轮初始状态一致；没有操作其他项目的 OVS 数据库或资源。
A 临时 rc4 和新增测试依赖正常 purge，完整已安装包名/版本恢复基线；B 正式 rc4/DKMS/
原 trisense 模块保留，新增测试工具及依赖移除。

B 安装官方 OVS 依赖时，原有 `libevent-core-2.1-7t64` 从 `2.1.12-stable-9ubuntu2`
正常更新为 `2.1.12-stable-9ubuntu2.3`；本轮保留该官方安全补丁，不降级。A 无包版本变化。
OVS 安装时自动出现的宿主空数据库/服务随本轮包正常 purge；原宿主无 OVS Bridge。
没有 autoremove、强制卸载模块、重启或删除 dpkg 锁。tcpdump 引入的无引用 ib_core 也仅在
确认其为本轮新增后正常卸载。最终临时状态目录/helper 的删除另外核对记录。

两端 dmesg 以原始尾部 16 行锚定增量，避免把旧历史 Warning 误算为新增。
新增日志包含 OVS feature probe 的 INFO（例如 `No such timeout policy ovs_test_tp`）和
实验接口生命周期；无新增 Warning 调用栈、Oops、Panic，taint 12288→12288。
B 另有一条警告级 `kauditd_printk_skb: 112 callbacks suppressed`，属于实际日志回调抑制提示，
原文保留；没有对应异常调用栈，不隐瞒该警告级条目，也不将其归因为 TRISENSE 缺陷。
宿主防火墙比较规则与策略，排除已有业务持续增长的包/字节计数；没有重置计数。
A 环形日志较旧开头有淘汰，但本轮基线尾部锚点完整保留，不丢失本轮增量。

初期实验脚本遇到接口未 up 即添加路由、`gre0` 与 Linux 自动 fallback 名称冲突、
共享 Port 默认禁止同端口回送、接口 down/up 清除静态路由以及 nft 语法问题，均在独立
实验配置中修正。早期越权源样本被 Router 反向路径验证提前拒绝，故未计为 OVS 授权证据；
补充实验 Router 的反向路由后，最终样本确认该报文确实解密到达 OVS，再验证其被拒绝。
初期失败/未充分证明的样本不用于最终 PASS 或性能汇总，保留在 attempts，
不将这些实验配置问题归因于未经证明的 TRISENSE 或 OVS 内核缺陷。

本结果只覆盖当前两台 VM、静态 IPv4、可信明文骨干和短期样本；不代表生产部署、
长期稳定性、HA、恶意骨干防护、复杂广播域、IPv6 或完整 ICMP 控制面。
PROJ_INTEGRATION_READY 仅表示本数据面原型具备后续集成条件；没有开发 Proj Adapter、
Manager/Agent 或进入 K06。完成本轮后停止。

## 证据与复核

`docs/validation/k05/` 包含 Test01/02/03、10 个性能原始 JSON、MTU、环境、清理恢复及控制台记录。
原始 JSON/日志仅无损 gzip，不提交任何私钥。measurements.csv/json 为逐轮真实样本，
medians.json 为中位数；invalid.json 只记录性能无效样本，本轮为空。
SHA256SUMS 固定原始与汇总文件。

```sh
python3 lab/ovs-gre/summarize.py
(cd docs/validation/k05 && sha256sum -c SHA256SUMS)
git diff 1f234465a8cb702fdebd9427b092e66e668aacf4 -- kernel sdk cmd scripts packaging Makefile VERSION UPSTREAM_VERSION
```
