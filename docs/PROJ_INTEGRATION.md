# Proj 集成合同 — TRISENSE Kernel Access 1.0.0-rc1

这是未来 Router Agent、POP Agent 和 Manager 的集成合同，不修改 Proj 数据库/API，
不提供新的 Agent 实现。数据面直接沿用 [K05 实现](K05_ARCHITECTURE.md)、
[通过结果](K05_RESULTS.md) 及 `lab/ovs-gre/host.py`、`run.py`；没有重新设计安全模型。
K06 只验收版本封装后的最小加密通信。RC 的精确内核范围见 [支持矩阵](KERNEL_SUPPORT.md)。

## SDK 与职责

Go Module 为 `github.com/lavychen/trisense-kernel/sdk`，公开包名 `trisense`，Linux/Go 1.22+。
交付 `trisense-sdk-1.0.0-rc1.tar.gz` 的代码与 K02/rc4 相同，包含独立 go.mod/go.sum、
固定依赖 vendor 和原始许可证。未来 Proj 可通过本地 replace 引入该 SDK，不依赖 CLI：

```sh
go mod edit -require=github.com/lavychen/trisense-kernel/sdk@v0.0.0
go mod edit -replace=github.com/lavychen/trisense-kernel/sdk=/opt/trisense-sdk-1.0.0-rc1
go mod tidy
```

本地产品 Tag 不是已经发布到 Go proxy 的 SDK module tag。公开调用和字段以
[sdk/README.md](../sdk/README.md)、`sdk/client_linux.go`、`config.go` 为准。
`New/Close`、`Create/Delete/Up/Down`、`ConfigureDevice`、`Device/Devices/Peer`、
`GeneratePrivateKey/ParseKey/Key.PublicKey` 保持冻结。RTNL kind 与 Generic Netlink Family
只使用 trisense/version 1；不可用就报错，不回退原生 WireGuard。

SDK 管理加密接口/Peer，不管理 IP、路由、GRETAP、OVS、防火墙、密钥持久化或后台进程。
后者由未来 Agent 使用成熟 Linux/OVS 接口管理。Client 在 New 时绑定当前线程的 Network
Namespace；setns 使用方需 LockOSThread，在目标 Namespace 内 New，离开前 Close，
或使用独立进程。CAP_NET_ADMIN 和已安装/加载的受支持模块由部署方提供。
多请求配置不是原子事务，失败后需重新查询、协调所有权再恢复，不假定 SDK 已自动回滚。

## Router Agent

| 合同 | 已验证行为/调用方责任 |
| --- | --- |
| 接口 | `Client.Create(name)` 创建 trisense 类型；`ConfigureDevice` 后 Up；不能接管其他类型接口 |
| 密钥 | `GeneratePrivateKey()` 一次生成，私钥以 0600、父目录 0700 持久化；注册 `PublicKey().Base64()`，不得将私钥写入 Manager、日志或命令行 |
| POP Peer | `PeerConfig.PublicKey` 为指定 POP 公钥，Endpoint 为 POP 字面 IP:UDP 端口；配置 ListenPort、Keepalive |
| 唯一接入地址 | 每个 Router 分配唯一 /32；由 Agent 设置地址和到 POP Access /32 的设备路由，不使用客户 LAN 地址作为加密外层身份 |
| AllowedIPs | Router Peer 只授权 POP Access /32；POP 反向只授权 Router /32。客户业务前缀在 GRE 内，由 OVS 授权 |
| Keepalive | K05 使用 5 秒（实验值）；接口允许 0..65535 整数秒、0 关闭。按网络策略选取，不以 Keepalive 声称在线 |
| GRETAP | Linux `type gretap local <Router Access IP> remote <POP Access IP> key <GRE Key> ttl 64 pmtudisc`；每 Router 一个，删除由 Agent 显式执行 |
| 业务 | K05 为 Router/LAN 独立 Namespace、Linux IPv4 路由、LAN 本地 ARP；GRETAP `169.254.5.1/30` 到 `.2` 静态邻居，授权业务网段路由经 GRETAP |
| MTU | 加密接口 1440、LAN/GRETAP 推荐 1360；根据完整路径限制调整，不改物理 MTU；IPv4 TCP MSS 对应 1320（不代表包自动做 MSS clamp） |
| 状态 | `Device/Peer` 查询公钥、Endpoint、LastHandshakeTime、ReceiveBytes/TransmitBytes、AllowedIPs、Keepalive |
| 撤销/清理 | 与 POP 协调撤销授权，显式 `PeerConfig{PublicKey: key, Remove: true}`；删业务路由/邻居/GRETAP，Down/Delete 自有 trisense 接口，清除自有私钥；共享资源不得按单 Router 删除 |

`Config` 指针 nil 表示不改变；AllowedIPs 默认追加，需明确 `ReplaceAllowedIPs` 才替换。
不要对共享接口使用意外的 `ReplacePeers`；空列表配全量替换会删除全部 Peer。
Endpoint 只接受 IP 字面量，不做 DNS；Endpoint 可因上游认证后的漫游机制更新。
私钥只在显式 Base64 导出时可见，普通状态/JSON 会隐藏密钥；Agent 仍需保护自己的输出。

## POP Agent

一个 POP 一个共享 trisense 接口、一个独立 UDP 监听端口，多个 Router Peer。
K05 POP UDP 端口为 46505（实验值）；接入地址为 B `198.18.5.1/32`、A `198.18.6.1/32`。
每个 Router 公钥绑定唯一接入 /32，POP 对每个 Peer 的 AllowedIPs 仅包含该 /32。
同一 POP 不得给不同 Peer 重复分配接入地址；GRE Key 本身不承担认证。

K05 先在宿主创建 trisense 设备，再移动到 POP/Router Namespace，UDP socket 保留出生
Namespace 的宿主网络路径。POP 解密后的 GRE 只在独立 Namespace 中交给 OVS；
不能把实验网络隔离条件省略成普通宿主上的一个 Bridge。

每 POP 使用独立 OVS DB/ovsdb-server/ovs-vswitchd/socket，Bridge `fail-mode=secure`、
OpenFlow13、`datapath_type=system`。一个共享 GRE Access Port（ofport 10）、一个共享
GRE Backbone Port（20）；两者 local_ip 固定，`remote_ip=flow,key=flow`。
没有在 POP 为每 Router 建独立 GRE 接口，Router 不运行 OVS。
Agent 维护 Public Key→Access /32→Access GRE Key→Tenant/Service→允许业务源前缀的绑定，
并配置每个目标的回程 Endpoint（接入 /32 或可信骨干地址）、GRE Key、目的前缀及 MAC。
Backbone Key 与 Access Key 分开；K05 租户 A/B Access Key=1001/1002，Backbone=2001/2002。
这些是已测试的配置值，不是全局自动分配协议。

## OVS 安全边界（K05 实际实现）

1. **解密入口**：TRISENSE 先用 Peer 公钥认证，并用 AllowedIPs 检查 GRE 外层源 /32；
   该 GRE 才能到达 POP Namespace 的共享 Access Tunnel 接收上下文。原生 GRE 无加密认证。
2. **明文绕过防护**：Test01/02 POP 无明文 Underlay 入口，物理 GRE 到不了该接收上下文。
   Test03/04 专用 IPvlan `k05bb` 承载独立 Backbone 地址，Namespace 的 nftables
   `netdev ingress priority -500, policy drop` 在 OVS 收包前仅允许 ARP、精确对端到本端
   Backbone 地址的 GRE 和实验 ICMP。不能用普通 INPUT hook 代替这个已验证入口边界。
3. **端口与身份**：table 0 Access 规则同时匹配 `in_port=10,tun_src=<Router /32>,
   tun_id=<Access Key>,ip,nw_src=<允许业务前缀>,dl_dst=<虚拟网关 MAC>`；
   Backbone 规则匹配 `in_port=20`、可信对端骨干地址、Backbone Key、允许源前缀和网关 MAC。
   Access Key 在 Backbone Port 无授权，不能混用两个入口。
4. **租户隔离**：通过 table 0 才写入 `reg0=<Tenant>` 并 goto table 10；table 10 同时匹配
   租户寄存器与业务目的前缀，决定目标 Router/Backbone/业务端口。客户帧不能自带可信 reg0。
   K05 两租户均复用 `192.168.101.0/24` 与 `192.168.102.0/24`；nonce、独立端点身份与
   目标抓包证明正确隔离。Service 的配置归属由未来 Agent 管理，未新增 Service 寄存器或 API。
5. **MAC/ARP/路由**：Linux Router 处理 LAN ARP；GRETAP 下一跳和 POP 直连业务端点
   使用静态邻居。OVS 不学习客户 MAC、没有 NORMAL、没有跨租户 ARP 泛洪。
   POP 路由执行 `dec_ttl`、显式重写 Ethernet 源/目的 MAC、设置 tun_dst/tun_id 后输出。
   同一共享 Access Port 回送使用 `load:0->NXM_OF_IN_PORT[],output:10`。
   K05 虚拟网关 MAC=`02:05:00:ff:00:01`，Router MAC 按编号独立。
6. **撤销缓存**：删除 Router cookie 对应授权/路由规则，或删除 POP Peer；OVS 正常
   revalidation 使已暖化的 Kernel Flow 失效。K05 等待 1 秒后发送全新 nonce 并查目标抓包，
   证明先前已授权业务不能继续；没有承诺原子/零时延撤销或制定新的撤销 SLA。
   集成方需协调所有受影响 POP 的规则/回程授权，不能只删除显示中的一条统计记录。
7. **默认拒绝**：table 0、table 10 都有 priority 0 drop。未知源、目的、Key、端口、
   ARP、IPv6 和未授权协议均不泛洪。IPv4 TTL 耗尽丢弃，本原型没有 POP ICMP Time Exceeded
   控制器，不声称支持完整生产路由器的 IPv6/广播/多播/动态邻居功能。
8. **OpenFlow 与内核**：OpenFlow 是 ovs-vswitchd 的授权/路由策略，system datapath 缓存
   并执行内核动作；首次 miss/upcall、流安装和正常 revalidation 仍由用户态参与。
   K05 使用 dump-flows、Hit/Miss/Lost、OpenFlow 和 Peer 计数证实内核转发；
   不能把存在用户态 CPU 或一个端口 RX=0 单独解释成用户态逐包转发。

**明文 GRE Backbone 只适用于可信网络。** GRE Key、源 IP、入口地址白名单都不提供骨干
密码学身份认证。持有/伪造完整可信骨干授权元组的恶意 L2 节点不在 K05 的防护结论内，
不允许将此 Backbone 直接暴露到不可信公网。K06 没有新增骨干加密或改变安全模型。

## Manager 最小配置字段

以下仅为未来集成字段合同，不创建 Proj 表、API、控制器或新的运行配置格式。

| 字段 | 含义 |
| --- | --- |
| Access Type | TRISENSE Kernel Access 类型标识 |
| Router ID / POP ID | 设备及所属 POP 标识 |
| Tenant ID / Service ID | 授权与业务归属，不从客户报文信任输入 |
| Router Public Key / POP Public Key | 双端公钥；不包含私钥 |
| Endpoint | POP 可达 IP:UDP 端口；骨干回程端点由 POP 配置维护 |
| Listen Port | POP 共享加密接口的独立 UDP 端口 |
| Access IP | 唯一 Router /32；POP 自身 Access /32 需一并可配置 |
| GRE Key | Access Key，并记录所属租户/服务及对应骨干 Key 映射 |
| Allowed Business Prefixes | 允许业务源/目的前缀与所属租户/Router 的绑定 |
| MTU | 业务及接入路径 MTU 配置 |
| Enabled Status | 启用/撤销状态，撤销需要落实至 Peer 和 OVS 规则 |

私钥在各 Agent 本地持久化；公钥注册、分配唯一地址/Key、部署顺序与错误恢复由未来控制面
实现。本合同不宣称已经完成控制面事务、HA、自动分配或设备实时在线判断。

## 监控合同

| 来源 | 可直接读取 | 边界 |
| --- | --- | --- |
| SDK Peer/Device | Peer 公钥、Endpoint、LastHandshakeTime、ReceiveBytes/TransmitBytes、AllowedIPs；接口和监听配置 | 不含私钥；Peer 加密计数不等同业务有效吞吐 |
| OVS Flow Counter | 授权/默认 drop/租户路由规则 packets/bytes | 匹配规则与 cookie 需 Agent 维护；重建/撤销会重置或改变统计 |
| OVS Kernel Datapath | dump-flows、Hit/Miss/Lost、实际动作和包字节计数 | Kernel Flow 与 OpenFlow 规则非一对一，不能直接相加制造租户总量 |
| Linux Interface Counter | link packets/bytes/errors/drops、GRETAP/业务接口计数 | K05 某些共享 GRE system port RX 为 0/未知，应结合其他证据 |
| 未来监控组件 | 在线策略、业务探测、持续丢包/RTT、CPU、告警、时间序列 | 当前 SDK 没有这些指标/策略 |

最近握手表示最近成功的密钥握手，不能直接等同设备此刻在线；静默 Peer 可以仍然可达，
旧握手也不能保证当前链路可用。RX/TX 是累计量，需时间差分并处理 Peer/模块重建与采样时序。

## MTU 与性能基线

IPv4 Underlay MTU 1500 时，K04 纯加密接入实测 1440；K05 TRISENSE+GRE 串联路径
DF Ping 实测最大业务 IP MTU 1398，推荐业务 MTU 1360、对应 IPv4 TCP MSS 1320。
GRE+Key+Ethernet 的 IPv4 基本开销为 42 B；解封后在骨干重新封装，不能机械相加每段 GRE。
实际受接入、骨干及额外封装最小路径 MTU 限制，不保证所有网络支持 1398，包不自动调优。

| 历史场景 | 实测 |
| --- | --- |
| K04 纯加密单 Peer TCP | 约 1.09 Gbps |
| K04 16 Peer TCP 聚合 | 约 2.345 Gbps |
| K05 单/4/8 Peer TCP | 526.62 / 1418.39 / 1761.37 Mbps |
| K05 8 Peer UDP、合计发送 400 Mbps | 全时段实收 396.98 Mbps；共同窗口 396.42 Mbps；丢包 0.7368% |

全部为特定 VMware/CPU/拓扑的历史实测，不是生产 SLA。K04 与 K05 拓扑及统计窗口不同，
不直接计算性能退化率。K04 30 分钟稳定性、INVALID/ENVIRONMENT_LIMITED 失败样本及
K05 原始证据均保留，详见各报告；K06 不重复性能/OVS 全矩阵、不作内核性能优化。
