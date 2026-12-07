# K02 SDK 上游与 UAPI 核对

固定上游：<https://github.com/WireGuard/wgctrl-go>，Commit
`a9ab2273dd1075ea74b88c76f8757f8b4003fcbf`，Go Module 版本
`v0.0.0-20241231184526-a9ab2273dd10`。
通过 Go module proxy / checksum database 下载并校验，模块哈希为
`h1:3GDAcqdIg1ozBNLgPy4SLT84nfcBjr6rhGtXYtrkWLU=`。
未声称完成上游 Git Commit 签名验证。

只导入 Linux `internal/wglinux`、其接口 `internal/wginternal`、密钥与配置类型
`wgtypes` 和这些文件依赖的上游测试助手 `internal/wgtest`。
保留上游内部标识、注释与 MIT 版权；许可证逐字保存为 `sdk/LICENSE.wgctrl`。
没有导入其他平台后端、userspace fallback、上游命令行程序或完整 WireGuard 项目。
`wgtypes` 中的平台枚举是原有内部类型声明，并非其他操作系统的支持实现。

原始逐文件 SHA256 与导入路径见 `sdk/UPSTREAM.json`；
`sdk/UPSTREAM.patch` 记录相对于该固定上游的全部导入文件差异：

- 将明确的 Go import 路径改为本 SDK 内部包，并进行 gofmt。
- `wglinux` Family 查找名与 RTNL 类型过滤改为 `trisense`；运行时获取 Family ID。
- 要求 Family version=1；不存在则显式不可用，不进入任何其他后端。
- 非预期底层错误只报告类型，避免输出可能携带请求内容的错误。
- 测试 Family 名同步适配。上游真实权限测试在默认测试中明确跳过，
  避免默认测试接触真实内核 Family；真实验收由独立 lab 脚本显式执行。

配置批次构造、二进制编解码、Multipart Peer/AllowedIPs 合并、密钥生成与公钥推导
保持上游实现（仅修改 import/gofmt）；外层公开 API 增加 RTNL 生命周期、类型拒绝、
修改前参数校验和不含秘密的状态投影。Netlink 复用 mdlayher genetlink/netlink，
RTNL 生命周期复用 `github.com/vishvananda/netlink v1.3.0`；密钥运算复用
`golang.org/x/crypto v0.31.0`。所有直接及间接依赖固定于两个 Module 的 go.mod/go.sum。

核对基准是冻结的 K01 Commit `2fcbff94c6c9cac07a3937a0e6fdfbf13a56fe17` 中
`kernel/upstream/include/uapi/linux/wireguard.h` 及现有命名补丁；未修改内核文件。
使用 x/sys/unix 的上游常量，并用 `TestPinnedK01UAPI` 锁定以下值：

| 项目 | K01 / SDK 值 |
| --- | --- |
| RTNL Link Type / Generic Netlink Family | trisense / trisense |
| Generic Netlink Version / key length | 1 / 32 |
| GET_DEVICE / SET_DEVICE | 0 / 1 |
| Device 属性 | UNSPEC=0, IFINDEX=1, IFNAME=2, PRIVATE_KEY=3, PUBLIC_KEY=4, FLAGS=5, LISTEN_PORT=6, FWMARK=7, PEERS=8 |
| Peer 属性 | UNSPEC=0, PUBLIC_KEY=1, PRESHARED_KEY=2, FLAGS=3, ENDPOINT=4, KEEPALIVE=5, LAST_HANDSHAKE=6, RX=7, TX=8, ALLOWEDIPS=9, PROTOCOL_VERSION=10 |
| AllowedIP 属性 | UNSPEC=0, FAMILY=1, IPADDR=2, CIDR_MASK=3 |
| Device REPLACE_PEERS | 1 |
| Peer REMOVE / REPLACE_ALLOWEDIPS / UPDATE_ONLY | 1 / 2 / 4 |

K01 UAPI 新增的 AllowedIP FLAGS=4 / REMOVE_ME=1 不在本阶段最小能力内；
SDK 使用现有追加或明确替换整份 AllowedIPs 的上游语义，不改变任何属性编号。
未识别的可选读属性按上游解码行为忽略。允许端口 0、FwMark 0、Keepalive 0 和零密钥
的语义保持不变；校验拒绝越界整数、非法掩码、重复 Peer 和互相矛盾的操作。

上游两个重要路径保留并验证：配置超过 32 Peer 或 256 AllowedIPs 时分批；
仅首批设置 REPLACE_PEERS，同一 Peer 仅首批设置 REPLACE_ALLOWEDIPS。
Multipart 回读按公钥合并 Peer 和 AllowedIPs。真实测试使用 40 Peer、600 AllowedIPs，
这只是功能验证，不属于压力、吞吐或长期稳定性验收。

## K03 授权切换至 6.8 GA

K03 经用户授权将模块源码更换为 Ubuntu `linux 6.8.0-155.155`。SDK 目录逐字
保持 K02 Commit 不变。重新核对 6.8 UAPI：GET/SET、Device 与 Peer 属性、
AllowedIP FAMILY/IPADDR/CIDR_MASK、key length、Family version 及 SDK 使用的
flags 与上表一致。6.8 不包含后来的 AllowedIP FLAGS=4/REMOVE_ME，SDK 本来
不使用该功能。没有从原生 Family 回退；新基线的真实 SDK/CLI 运行需 6.8 VM
重新验收，历史 K02 PASS 不替代此项。
