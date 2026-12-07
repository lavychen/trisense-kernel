# K05 两机显式实验

仅用于用户已授权的 A `10.10.11.11 / 7.0.0-30` 和 B
`ts1@10.10.11.214 / 6.8.0-155`；不由 Make 调用，不接触 Proj。
架构、边界、实际结果分别见 [架构](../../docs/K05_ARCHITECTURE.md) 和
[结果](../../docs/K05_RESULTS.md)。

复用现有正式 rc4 和管理 CLI，依赖官方 openvswitch-switch、iproute2、nftables、
iperf3、wireguard-tools、sysstat、tcpdump、Python3。脚本不安装软件或自动获取权限。
需要操作者先保存原始两机状态，使用正常 sudo 安装本轮必要官方依赖、临时安装 A 的
正式 rc4；B 原正式包保留。不可在其他主机盲目运行。

`host.py` 接收 JSON 请求，只操作固定实验 Namespace、私有 OVS 数据库/daemon 和
`/var/tmp/trisense-k05`。`run.py` 固定编排本轮两机及少量测试；SSH 使用既有 devbox
身份，私钥不复制。`identity.py` 是携带端点标识的 UDP 业务服务；`inject.py` 只发送
三个已标识的未加密 GRE 测试帧，两者都不转发数据。

运行前确认 `k05-*` Namespace、宿主 `k05sec`、UDP 46505–46513 和状态目录无冲突，
并将 host.py、identity.py 复制至 B 的 `/home/ts1/`。不得覆盖已有同名文件。
`build/k05` 存放本地控制/基线，`docs/validation/k05` 存放公开实验记录。

```sh
mkdir -p build/k05
python3 lab/ovs-gre/run.py init
python3 lab/ovs-gre/run.py test01
python3 lab/ovs-gre/run.py test02
python3 lab/ovs-gre/run.py test03
python3 lab/ovs-gre/run.py benchmark
python3 lab/ovs-gre/run.py mtu
python3 lab/ovs-gre/run.py cleanup
python3 lab/ovs-gre/summarize.py
```

每一步非零退出均须检查真实记录，不自动跳过功能失败；不因 iperf3 建流错误扩大诊断或
矩阵。测试可能生成很少量 IPv6 自动配置报文，未授权协议被 OVS 默认 drop，不放开泛洪。
攻击测试检查发送端/解密后和目标端证据，不能只看超时。

清理先停止本轮记录 PID/starttime 的进程及私有 OVS daemon，再删除本轮 Namespace
和私钥。随后保存最终状态、正常卸载 A 临时 rc4、仅移除本轮新装的包及确认无其他
使用者的新增模块，最后删除本轮状态目录和 B 的 helper。B 正式 rc4 不卸载。
比较原有宿主地址/所有路由、Namespace、模块集合、包清单、防火墙和 dmesg 增量；
不使用 autoremove、强制 rmmod、清空宿主防火墙或删除其他项目的 OVS 资源。

原始 JSON 可以无损 gzip。`summarize.py` 同时支持 `.json`/`.json.gz`，复用 K04
CPU 采样口径，生成逐轮 CSV/JSON 和中位数；SHA256SUMS 固定交付原始数据。
密钥或整个 `/var/tmp` 状态目录不能作为证据提交。
