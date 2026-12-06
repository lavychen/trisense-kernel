# TRISENSE Linux Go SDK

独立 Go Module：`github.com/lavychen/trisense-kernel/sdk`，公开包名 `trisense`。
需要 Go 1.22+、Linux、已正常加载的 `trisense.ko`。设备操作需要目标
Network Namespace 的 `CAP_NET_ADMIN`；SDK 不执行 sudo、不加载模块、不调用外部命令。
K01 内核实现及 UAPI 保持冻结。

当前源码可直接供另一个 Go 项目使用，无需导入 CLI：

```sh
go mod edit -require=github.com/lavychen/trisense-kernel/sdk@v0.0.0
go mod edit -replace=github.com/lavychen/trisense-kernel/sdk=/absolute/path/trisense-kernel/sdk
go mod tidy
```

这是本地源码引用方式；本阶段没有发布远程版本或创建 SDK tag。

```go
package main

import (
    "log"
    trisense "github.com/lavychen/trisense-kernel/sdk"
)

func main() {
    c, err := trisense.New()
    if err != nil { log.Fatal(err) }
    defer c.Close()
    if err := c.Create(trisense.DefaultInterface); err != nil { log.Fatal(err) }
    // 调用方拥有这个新接口；真实 Agent 应自行管理其生命周期。
    defer c.Delete(trisense.DefaultInterface)
    key, err := trisense.GeneratePrivateKey()
    if err != nil { log.Fatal(err) }
    port := 51820
    err = c.ConfigureDevice(trisense.DefaultInterface, trisense.Config{
        PrivateKey: &key, ListenPort: &port,
    })
    if err != nil { log.Fatal(err) }
    d, err := c.Device(trisense.DefaultInterface)
    if err != nil { log.Fatal(err) }
    log.Printf("%s public=%s port=%d", d.Name, d.PublicKey, d.ListenPort)
}
```

只读完整示例见 [examples/status/main.go](examples/status/main.go)。
接口启停使用 `Up` / `Down`，删除使用 `Delete`；`Device` 查询指定接口，
`Devices` 只列出 trisense 类型。设备状态包含管理 UP 标志、内核运行状态、
公钥、监听端口、FwMark；UP 不代表握手或业务连通。

Peer 通过 `Config.Peers []PeerConfig` 配置：`PublicKey` 必填，默认添加或增量更新；
`Remove: true` 删除指定 Peer。`Peer(name, key)` 查询单个 Peer；`Device` 返回全部 Peer
以及 Endpoint、AllowedIPs、Keepalive 秒数、最近握手时间、RX/TX 字节数。
未握手时间为 Go 的零时间。`UpdateOnly` 沿用上游内核语义：不存在的 Peer 静默忽略。

`Config` 中指针为 nil 表示保持原值；端口 0 让内核选择端口，FwMark 0 清除标记。
`PersistentKeepalive` 必须是 0..65535 的整数秒，0 停用。Endpoint 使用字面量 IPv4/IPv6
和非零端口；此版本拒绝 IPv6 zone，不做 DNS 查询。
`AllowedIPs` 默认追加，`ReplaceAllowedIPs: true` 才替换，可配空列表清除。
`ReplacePeers: true` 才全量替换 Peer，空列表会清空全部 Peer；默认绝不删除未指定 Peer。
同一配置禁止重复 Peer、混合 remove/update 字段，以及全量替换中的 remove/update-only。
先验证整个配置，再发起修改请求。

密钥复用固定 wgctrl-go 的实现和 `golang.org/x/crypto/curve25519`。
`GeneratePrivateKey`、`GeneratePresharedKey`、`ParseKey`、`Key.PublicKey` 提供最小密钥能力。
`Key.Base64()` 显式导出密钥；普通 fmt、JSON/text 编码只得到 `[REDACTED]`。
私钥和 PSK 不在公开 `Device` / `Peer` 状态结构中。`Key{}` 经指针传入可清除密钥或 PSK。
SDK 不记录配置或密钥；调用方仍须保护 `Base64()` 输出与自己的日志，Go 堆内存不承诺安全擦除。

Generic Netlink 只查找 `trisense` Family、核对版本 1；运行时获取 Family ID。
RTNL 管理生命周期，每次操作检查 Link Type。Family 不可用时返回错误，不回退到原生
WireGuard 或 userspace 实现。SDK 不修改地址、路由、防火墙、DNS 或转发。

一个 Client 在 `New` 时绑定调用线程的 Network Namespace；如使用 setns，先锁定 OS
线程，再进入命名空间并创建 Client，在离开前关闭 Client；也可用独立进程隔离。
Client 串行化自身操作，其他进程仍可并发改名、删除或改配置，接口所有权需调用方协调。
查询集合不是一致性快照；多请求配置不是原子事务。任一请求失败会返回错误并提示可能部分生效，
调用方应重新查询并决定恢复，SDK 不回滚。保留上游大型 Peer/AllowedIPs 分批写入和 Multipart 合并。

来源、固定 Commit、逐文件原始哈希见 [UPSTREAM.json](UPSTREAM.json)，适配说明见
[上游记录](../docs/SDK_UPSTREAM.md)。SDK 自有代码与所复用代码为 MIT，见
[LICENSE](LICENSE) 及原样保留的 [LICENSE.wgctrl](LICENSE.wgctrl)。
