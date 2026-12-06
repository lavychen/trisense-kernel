# trisense-ctl

```sh
make tools
make test-tools
build/bin/trisense-ctl version
build/bin/trisense-ctl help
```

需要 Go 1.22+ / Linux。默认并发 2，`JOBS=1..4`；产物 `build/bin/trisense-ctl`。
这两个 Make 入口不提权、不加载模块、不修改网络；首次构建由 Go 下载固定版本依赖。
K01 原有 Make 入口与行为保持不变。下述管理命令需要在明确授权的测试环境中正常取得
目标 Namespace 的 `CAP_NET_ADMIN`，并提前加载已验证的 trisense 模块；CLI 不自动提权。

默认接口 `tri-sec0`，用 `--interface NAME` 指定。所有参数写在命令之后，不接受位置接口名。

```sh
trisense-ctl create
trisense-ctl up
trisense-ctl down
trisense-ctl show
trisense-ctl show --json
trisense-ctl show --all --json
trisense-ctl delete
```

`show --json` 始终输出设备数组（`--all` 无设备时为 `[]`），仅包含公开状态。
文本和 JSON 都不输出私钥、PSK。`up` 是接口管理状态，不代表已完成握手。

密钥生成仅在显式 key 命令中输出。私钥和 PSK 用权限受限的普通文件或 stdin 输入，
不接受明文密钥命令行选项。拒绝符号链接及任意 group/other 权限，建议 0600 / 0400。

```sh
umask 077
trisense-ctl genkey > private.key
trisense-ctl pubkey < private.key > public.key
trisense-ctl genpsk > preshared.key
trisense-ctl set --private-key-file private.key --listen-port 51820 --fwmark 0x1234
# 或：trisense-ctl set --private-key-file - < private.key
trisense-ctl set --peer "$(cat peer-public.key)" --endpoint 192.0.2.2:51820 \
  --allowed-ips 198.18.0.2/32 --keepalive 25 --preshared-key-file preshared.key
trisense-ctl set --peer "$(cat peer-public.key)" --update-only --keepalive 0
trisense-ctl set --peer "$(cat peer-public.key)" --replace-allowed-ips --allowed-ips 198.18.0.3/32
trisense-ctl set --peer "$(cat peer-public.key)" --remove
```

`set` 一次支持一个 Peer；多 Peer 使用 `apply` 或 SDK。`--allowed-ips` 默认追加，
显式 `--replace-allowed-ips` 才替换，配空列表可清除。设备端口与 Keepalive 为 0..65535，
FwMark 是 uint32（十进制或 `0x` 十六进制）；Endpoint 仅接受 IP:port / [IPv6]:port，
不支持域名或 IPv6 zone。`--update-only` 不创建不存在的 Peer，沿用内核的静默忽略语义。
`--remove` 不能同时设置 Peer 其他字段。

`apply --file FILE` 接受单个简单 JSON 对象；配置文件也必须为受限普通文件。
支持 `--file -` 从 stdin 读取 JSON。密钥引用必须为文件，不能在 apply 中再引用 stdin；
相对密钥路径相对于 JSON 文件目录（stdin JSON 则相对于工作目录）。不接受 JSON 明文密钥字段。

```json
{
  "private_key_file": "private.key",
  "listen_port": 51820,
  "fwmark": 4660,
  "peers": [
    {
      "public_key": "<peer base64 public key>",
      "preshared_key_file": "preshared.key",
      "endpoint": "192.0.2.2:51820",
      "allowed_ips": ["198.18.0.2/32"],
      "persistent_keepalive": 25,
      "replace_allowed_ips": true
    }
  ]
}
```

`private_key_file`、`listen_port`、`fwmark` 均可省略，省略表示不改变；Peer 支持
`remove`、`update_only`，其余字段如示例。未知字段、非法类型、非法参数在修改前报错。
默认增量更新，不删除未指定 Peer。全量替换必须在 JSON 中显式设置
`"replace_peers": true`，或在 set 使用 `--replace-peers`；空 Peer 列表会清空全部 Peer。
不要在需要保留其他 Peer 时使用替换标志。

配置可能拆成多条 Netlink 请求，**不是原子事务**。失败退出非零并提示可能部分生效，
应重新 `show` 核对后恢复；不宣称全部成功、不自动回滚。CLI 只调用 SDK，所有设备操作
拒绝非 trisense 类型，Family 不可用时失败，不回退到原生 WireGuard。
CLI 不设置 IP、路由、防火墙、DNS、转发；地址与业务路由由独立实验脚本或未来 Agent 管理。

真实双 Namespace 实验见 [lab/README.md](../lab/README.md) 和
[docs/K02_RESULTS.md](../docs/K02_RESULTS.md)。本目录自有 Go 代码采用 MIT，见 [LICENSE](LICENSE)。
