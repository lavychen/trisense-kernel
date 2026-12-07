# K05 TRISENSE + GRETAP + OVS 内核接入原型

本轮范围由用户 K05 指令授权，基线为 `1f234465a8cb702fdebd9427b092e66e668aacf4`，
正式包 `0.3.0~rc4`。只增加独立实验脚本和记录。实际结果见 [K05_RESULTS.md](K05_RESULTS.md)。
不修改 Proj、内核模块/官方源码/补丁/selector、SDK、CLI 或软件包，不开发 Manager/Agent。

## 实际路径与边界

```mermaid
flowchart LR
  L1[A: 租户 LAN Namespace] --> R1[A: Linux Router Namespace]
  R1 -->|路由 / 静态邻居 / GRETAP| T1[Router TRISENSE]
  T1 -->|加密 UDP / 实际 ens160| T2[B: POP Namespace / 共享 TRISENSE]
  T2 --> G1[B: 共享 OVS GRE Access Port]
  G1 --> D1[B: OVS system Kernel Datapath]
  D1 -->|Test02: 共享 Access 回送| T2
  D1 --> B1[B: 共享 GRE Backbone Port]
  B1 -->|独立 IPvlan 端点 / 实际跨设备 GRE| B2[A: 共享 GRE Backbone Port]
  B2 --> D2[A: 独立 OVS system Kernel Datapath]
  D2 -->|Test03: Access / TRISENSE| R2[A: 另一个 Router / LAN Namespace]
  D2 -->|Test04: 实验业务 veth| S[A: 独立业务接收 Namespace]
```

每个 POP 的 OVS 数据库、ovsdb-server、ovs-vswitchd、管理 socket 和 Bridge 都独立，
daemon 在 `k05-pop` Network Namespace 内运行；只使用 Ubuntu 官方 OVS 3.3.9 和
内核 `system` datapath。没有连接或修改宿主已有 OVS 数据库，没有跨租户 NORMAL。
Router 不运行 OVS，没有 TAP、用户态逐包转发或自行实现 GRE。
业务 UDP identity 服务与 iperf3 只作为端点，不在转发路径内。

TRISENSE 设备先在宿主创建再移入实验 Namespace，保留出生 Namespace 的 UDP socket。
因此加密 UDP 使用原宿主 IP 和原路由，明文 GRE 仅在独立 Namespace 可见。
每个 Router 一把独立随机密钥、一个独立 /32、独立 Peer、Router 和 LAN Namespace。
密钥仅保存在两机 root 0700 的 `/var/tmp/trisense-k05/key-*`，文件 0600；不进入仓库。

## 接入授权与静态三层转发

| 项目 | B POP | A 辅助 POP |
| --- | --- | --- |
| TRISENSE 加密 UDP Endpoint | `10.10.11.214:46505` | `10.10.11.11:46505` |
| Access Tunnel Endpoint | `198.18.5.1/32` | `198.18.6.1/32` |
| Router 接入 /32 | `198.18.5.11` 起，按实际 Peer 配置 | 同一编号体系，归属 POP 独立授权 |
| 共享 Access OpenFlow Port | 10，local_ip 固定、remote_ip/key=flow | 相同 |
| Backbone Tunnel Endpoint | `198.19.5.2/29` | `198.19.5.1/29` |
| 共享 Backbone OpenFlow Port | 20，local_ip 固定、remote_ip/key=flow | 相同 |
| 实验 OVS Bridge | `k05br`，secure，OpenFlow13，system | 同名但独立 Namespace/DB/datapath |

POP 每个 Peer 的 AllowedIPs 仅为该 Router 的唯一接入 /32，不包含任何客户 LAN。
Router 只授权 POP Access /32。AllowedIPs 在解密后验证 GRE 外层源；OpenFlow 再验证
Access Port、tun_src、tun_id、业务 IPv4 源 /24 及虚拟网关目的 MAC。
通过后将租户写入 `reg0`，进入 table 10；目的 /24 与租户共同决定目标 Router 或骨干。
每张表都有显式 priority 0 drop。IPv6、ARP 和无授权协议不泛洪。

Test02/03 两个租户各有 `192.168.101.0/24`、`192.168.102.0/24`，LAN 端点都为 `.1`，
本地 Linux Router 为 `.254`。Access Key 为 Tenant A=1001、B=1002；Backbone Key
为 2001、2002。相同 LAN IP 的四个业务端点返回独立 Namespace 身份及请求 nonce，
配合目标端抓包判断实际到达的租户，不能仅凭 Ping 成功认定隔离。

LAN 通过 Linux 路由进入 GRETAP；GRETAP 使用 `169.254.5.1/30`、静态下一跳
`169.254.5.2` 和虚拟网关 MAC `02:05:00:ff:00:01`。每个 Router 的 GRETAP MAC
为 `02:05:00:00:编号:01`。POP 每次三层转发执行 `dec_ttl`，并显式重写源/目的 Ethernet MAC。
回程显式设置 tun_dst=目标 Router /32、tun_id=目标 Access Key。
同一个共享 Access Port 的入/出需要 `load:0->NXM_OF_IN_PORT[],output:10`，
避免 OVS 默认抑制同端口输出；没有因此创建每 Router POP GRE 接口。

Router 的 LAN 使用正常本地 ARP；GRETAP 邻居及直连 POP 业务端点网关使用静态邻居。
OVS 不学习客户 MAC、不跨租户发送 ARP、不运行动态路由协议。
TTL 每经过一个 Linux Router 或 POP 路由动作递减一次。OpenFlow `dec_ttl` 对 TTL 耗尽的
报文丢弃；本原型不实现 POP 的 ICMP Time Exceeded 控制器。常规转发和无环语义有明确边界，
不代表完整生产路由器的 ICMP、IPv6、广播、多播或动态邻居功能。

撤销先前已建立业务的 Peer 或删除该 Router cookie 对应的授权/路由规则，等待正常内核
缓存重验证后再发送全新 nonce。保留内核 Flow 前后状态及目标端抓包，不仅测试冷缓存。
接口 down/up 会删除静态路由/邻居，攻击用例会补回实验配置并确认攻击报文确实发出。
越权业务源用例增加仅在实验 Router 中的反向路由，保证报文到达 OVS 源授权规则，
没有关闭宿主或 Namespace 的 rp_filter 来制造结果。

## 防止未加密 Access 注入

Test01/02 的 POP Namespace 没有任何明文 Underlay 入口，只有出生宿主上的加密 socket。
宿主 ens160 上的 GRE 无法进入 POP Namespace 的 Access GRE 接收上下文。
Test03/04 在 POP 内增加专用 `k05bb` IPvlan L2，使用独立实验前缀及原物理接口的 MAC；
不修改 ens160 的地址、MTU、默认路由、现有防火墙或宿主 IP forwarding。

该入口在 `netdev ingress` priority -500 设置独立 Namespace 的 nftables 规则：只接收 ARP、
精确对端 Backbone 地址到本地 Backbone 地址的 GRE/实验 ICMP，其余默认丢弃。
这是 OVS 接收前的入口边界，不依赖普通 INPUT hook 覆盖 OVS 收包。
Backbone Port 只接受 Backbone Key/源地址/业务源组合，不能复用 Access 授权。
物理 GRE 注入探针实际到达 B 的 ens160，分别攻击 Access IP、宿主 IP、Backbone IP，
包括在 Backbone 上使用 Access Key 的情况；同时检查业务目标端抓包。

**骨干是本次明确可信的实验 L2 网络，GRE Key 和源 IP 不提供身份认证。**
本原型不为恶意骨干节点或可伪造可信骨干完整授权元组的 L2 攻击者提供防护，
不允许将该明文骨干直接暴露到不可信公网。Access 的 Peer 认证和 Backbone 的可信网络
是不同的安全边界；未来公网骨干加密不在 K05 范围。

## 性能和 MTU 口径

Test04 的业务发送和接收全部在 A 的独立 Namespace。数据方向为
Router→TRISENSE→B POP Access→B Backbone→跨设备→A Backbone→业务 veth；
B 被访问一次，每个正向报文在 B 解密一次，反向 ACK 在 B 加密一次。
两段共享 ens160/VMware 网络，一段加密 UDP、一段明文 GRE；A 同时承担发生、接收、Router
和辅助 POP。B 不运行 iperf3 接收进程。该拓扑不等同 K04 直接加密接收，不能直接计算性能退化率。

1/4/8 Peer TCP 各最多三轮，每轮预热 3 s、有效 30 s；只测试一组 8 Peer 合计 400 Mbps
UDP/1200 B。不调 governor、IRQ、Offload、socket buffer 或系统 sysctl。
接收端 interval 按秒级开始时间对齐，仅取所有流共同有效窗口内完整采样，保守排除边缘各 1 s。
CPU 同样取有效窗口中的完整 1 s mpstat 样本；包含宿主背景活动，不能视为模块独占开销。
CPU/Gbps=busy cores/实际业务 Gbps。ovs-vswitchd 使用 pidstat 进程 CPU，100%=一核。
内核转发证据使用 dpctl/dump-flows、Hit/Miss/Lost、OpenFlow 和 Peer 计数，而非要求用户态 CPU 为零。

初始业务 MTU 1360、TRISENSE MTU 1440、物理 MTU 1500。Ethernet-over-GRE+Key
IPv4 基础开销 42 B，理论接入业务上限 1398。实际探测临时仅将实验 LAN/GRETAP 提到 1400，
使用 IPv4 DF Ping 并抓取 Access GRE、Backbone GRE 和加密 UDP/分片。
串联骨干对解封后的 Ethernet 帧重新封装，不把每段 GRE 开销机械相加。
实测推荐值和 MSS 见结果文档，不修改任何物理网卡 MTU。

## 显式运行和恢复

仅用于本轮已授权的两台 VM，需要正常 sudo；脚本不安装依赖、不自动提权或修改内核。
先保存两机完整包清单、模块、宿主地址/全路由、Namespace、防火墙及 dmesg 基线，
安装官方 OVS/iperf3/wireguard-tools，并使用已有正式安装器临时安装 A 的 rc4。
确认保留的 `k05-*`、`k05sec`、UDP 46505–46513 和 `/var/tmp/trisense-k05` 无冲突。

```sh
# 部署 host.py/identity.py 到授权 B 的 /home/ts1，使用本轮既有 SSH 身份。
python3 lab/ovs-gre/run.py init
python3 lab/ovs-gre/run.py test01
python3 lab/ovs-gre/run.py test02
python3 lab/ovs-gre/run.py test03
python3 lab/ovs-gre/run.py benchmark
python3 lab/ovs-gre/run.py mtu
python3 lab/ovs-gre/run.py cleanup
python3 lab/ovs-gre/summarize.py
```

异常保留实际状态和非零退出，不擅自扩大矩阵或继续后续功能。使用显式 cleanup 结束所记录
PID/starttime 的进程、私有 OVS daemon 和所拥有的 Namespace，删除临时私钥。
最终再正常卸载 A 的临时 rc4、本轮新增官方依赖和无其他使用者的本轮新增模块，
恢复 A 原状态；B 保留正式 rc4。核对原有宿主网络、模块集合、防火墙、软件包和内核日志。
不删除其他 OVS Bridge，不运行 autoremove，不删除 dpkg 锁，不强制加载/卸载，不重启。
