# K02 实际交付与验收结果

日期：2026-12-06（Asia/Shanghai）。基线工作区干净，HEAD 与指定 Commit 一致。
本次仅开发独立 Linux Go SDK 与 CLI；冻结并复用 K01 内核模块，不修改或依赖 Proj。

| 输出项 | 实际结果 |
| --- | --- |
| BASELINE_COMMIT | `2fcbff94c6c9cac07a3937a0e6fdfbf13a56fe17` |
| SDK_UPSTREAM_SOURCE | <https://github.com/WireGuard/wgctrl-go>，仅 Linux 后端及所需内部类型/测试助手，MIT |
| SDK_UPSTREAM_COMMIT | `a9ab2273dd1075ea74b88c76f8757f8b4003fcbf` |
| SDK_BUILD_STATUS | PASS：独立 SDK、示例及外部独立 Go Module 导入构建通过 |
| CLI_BUILD_STATUS | PASS：`make tools`，产物 `build/bin/trisense-ctl` |
| DEVICE_MANAGEMENT | PASS：SDK 和 CLI 创建、指定/全部查询、启停、删除，RTNL 类型核对 |
| KEY_MANAGEMENT | PASS：私钥/PSK 生成、RFC 7748 公钥向量、公钥/设备配置回读；实际 PSK 配置后加密通信通过 |
| PEER_MANAGEMENT | PASS：SDK/CLI 添加、更新、删除；Endpoint、AllowedIPs、Keepalive 回读一致 |
| INCREMENTAL_UPDATE | PASS：SDK/CLI 增量修改目标 Peer 保留未指定 Peer；AllowedIPs 默认追加 |
| FULL_REPLACE | PASS：显式 ReplacePeers / replace_peers / --replace-peers；SDK 完整及空列表替换；未指定默认不替换 |
| STATISTICS_STATUS | PASS：真实公钥、端口、Endpoint、AllowedIPs、握手时间及非零 RX/TX 回读 |
| JSON_OUTPUT_STATUS | PASS：公开状态数组可解码，无秘密字段；配置 apply 文件和 stdin 均实际验证 |
| ENCRYPTED_CONNECTIVITY | PASS：两个独立 Namespace 的 trisense 接口双向各 3 个 ping，均 0% 丢包，有真实握手及 RX/TX |
| NATIVE_ISOLATION | PASS：SDK/CLI 拒绝查询/启停/删除/配置原生 WireGuard；Devices/show --all 不列入原生设备；Family 缺失不回退 |
| SECRET_HANDLING | PASS：默认状态不含私钥或 PSK；限制文件权限/拒绝符号链接；stdin 支持；错误脱敏；普通格式化和 JSON/text 编码脱敏 |
| KERNEL_HEALTH | PASS：内核日志增量无新增实际 Warning/Oops/Panic 或其他异常；taint 保持 12288 |
| RESOURCE_CLEANUP | PASS：本次 Namespace、接口、veth、密钥文件及新加载模块清理；宿主接口/模块/Family/Namespace 恢复基线；slab 活动引用一致 |
| KERNEL_SOURCE_UNCHANGED | PASS：kernel 全目录及 UPSTREAM_VERSION 与基线无差异；37 项原始源码校验通过；既有 .ko 哈希完全相同 |
| TEST_RESULTS | 必要基础及真实 VM 验收通过，证据与范围见下文 |
| REMAINING_RISKS | 多请求非原子；并发外部改名/删除需调用方协调；仅当前 Linux VM；未测完整压力/吞吐/长期稳定性，详见下文 |
| COMMIT_ID | 本文件所属 K02 交付提交；`git log -1 --format=%H -- docs/K02_RESULTS.md`，最终回复给出完整 ID |
| K02_STATUS | **PASS** |
| K03_READY | **YES**；仅表示本阶段必要验收完成，未进入 K03 |

## 交付内容

- 独立 Module `github.com/lavychen/trisense-kernel/sdk`，公开包名 `trisense`；
  [调用文档](../sdk/README.md) 与 [只读示例](../sdk/examples/status/main.go)。
  外部 Go 项目可用本地 replace 直接引用；本阶段未发布远程 SDK 版本或 tag。
- CLI 支持 version、genkey、pubkey、genpsk、create、delete、up、down、show（文本/JSON）、
  set、apply（JSON），[最小使用文档](../cmd/README.md)。CLI 只调用 SDK，不编写 Netlink 协议。
- `make tools`、`make test-tools`；默认并发 2、最大 4，不加载模块或修改网络。
  K01 preflight/build/verify/info/clean 的原有命令和行为保持不变；未重建内核产物。
- [固定上游/UAPI 记录](SDK_UPSTREAM.md)、[原始文件清单](../sdk/UPSTREAM.json)、
  [导入布局的适配差异](../sdk/UPSTREAM.patch)、原样 MIT 许可证及 SDK/CLI 自有代码 MIT 许可。
- [显式运行脚本](../lab/k02-runtime.py) 和 [SDK 验收 helper](../lab/k02-sdk/main.go)，
  均不会在 Make 默认构建或测试中运行。

## 基础及静态验证

证据：[k02-tools.log](validation/k02-tools.log)、[k02-static.log](validation/k02-static.log)、
[k02-kernel-source.log](validation/k02-kernel-source.log)。

`make tools test-tools` 退出 0，SDK、SDK 示例、CLI 编译通过。单元测试覆盖 RFC 7748
密钥向量、私钥 clamp、随机 PSK、密钥脱敏、参数边界、默认增量行为、JSON/文本状态、
密钥输入权限和符号链接拒绝、未知/错误 JSON、显式空替换、固定 K01 UAPI 常量、
Family 版本拒绝，以及第二批 Netlink 失败时停止并返回错误。保留上游 Linux 编解码、
批次和 Multipart 合并测试，不将模拟测试当作真实运行验收。

上游原有 genltest 错误测试明确跳过；架构特定测试按当前 amd64 跳过不适用的 32 位路径。
上游真实权限测试也明确跳过，默认测试不接触真实内核 Family；真实操作单独显式验收。
新增批次故障测试首次使用 genltest 时缺少模拟 ACK，触发测试框架 panic，
[k02-tools-attempt1.log](validation/k02-tools-attempt1.log)保留该失败；补上与上游测试一致的 ACK
后测试通过，未因此修改生产编解码实现。

另外在独立临时 Go Module 中以本地 replace 导入 SDK 并编译只读示例成功，证明 SDK 不依赖
CLI 或仓库根 Module。上游配置编码、解析/Multipart 合并、wgtypes 密钥文件经 import 路径
归一化和 gofmt 后与固定版本完全一致，原始哈希和许可证校验通过。

## 真实 VMware 运行验证

用户在 K02 指令中明确授权当前 VMware 开发机及正常 sudo 操作，覆盖仓库 K01 的默认
禁止提权/停止阶段约束；该授权不扩展到默认 Make 入口、其他机器或生产环境。
实际确认 `systemd-detect-virt=vmware`、uid=1000、`sudo -n true` 成功，目标
Linux `7.0.0-30-generic` / x86_64，Go 1.22.1。没有关闭安全机制或强制加载。

最终完整执行 `sudo -n python3 lab/k02-runtime.py` 退出 0；
[真实运行日志](validation/k02-runtime.log)开始于 2026-12-06 23:45:06（Asia/Shanghai），
全部 12 项运行结果 PASS。复用的 K01 产物 SHA256：

```text
24d4fb7221d6c36ca8a12494a90d8fdcd1082367c173cf63535dd069c1479314
```

运行时动态查询 `trisense` 与 `wireguard` 的不同 Family ID，版本均为 1，不硬编码 ID。
新建 `tri-k02-a` / `tri-k02-b` 两个 Namespace；SDK 测试使用其中 `tri-sdk`，
CLI 测试在各自 Namespace 使用 `tri-sec0`，原生隔离接口为 A 内的 `wg-k02`。
SDK 实际配置 40 Peer、其中一个 Peer 600 条 AllowedIPs，完整回读证明分批写入及
Multipart 合并没有截断。该规模仅是功能边界验证，不是 K04 的压力验收。

实验脚本在两个 Namespace 内配置 veth underlay `192.0.2.1/30` 与 `192.0.2.2/30`，
加密接口地址 `198.18.0.1/30` 与 `198.18.0.2/30`；只有本次独立 Namespace 中的
测试直连路由，SDK/CLI 不管理地址/路由。先验证 underlay，再启用 responder
（Keepalive=0）和 initiator（Keepalive=5）。实际双方各 3 个 ping 全部返回：

| Namespace | 最近握手（Asia/Shanghai） | RX 字节 | TX 字节 | 双向 ping |
| --- | --- | --- | --- | --- |
| tri-k02-a | 23:45:08.203318318 | 860 | 948 | 3/3，0% 丢包 |
| tri-k02-b | 23:45:08.203468012 | 948 | 860 | 3/3，0% 丢包 |

CLI apply、设备端口/FwMark、Peer Endpoint/AllowedIPs/Keepalive、增量保留另一 Peer、
单独删除、显式替换均在通信前实际核对。默认文本和 JSON 不含私钥/PSK；实验中所有
非密钥生成命令输出还与当轮秘密字符串逐一比对，未发现泄露。显式 genkey/genpsk
只在内存捕获和0600临时文件使用，不将秘密写入日志或报告。

SDK 和 CLI 均拒绝原生接口操作，原生接口稳定字段未变；所有 trisense 接口删除后
卸载 trisense，而 wireguard 仍在时再次查询，明确失败而不回退。
最终删除 Namespace、veth、接口、密钥临时目录并卸载仅本次加载的模块和依赖；
宿主接口、模块、Family、Namespace 与基线一致。未操作 Proj 的接口或配置。

内核日志前后完整副本保存在本地忽略目录 `build/k02-runtime/`；摘要与增量已提交到运行日志。
增量仅正常模块加载与版权信息，没有新增实际 Warning、Oops、Panic 或其他异常。
taint 为 12288→12288，沿用 K01 的 O/E 状态；slab 活动引用与基线一致，惰性别名处理沿用
K01 记录，不删除内核管理的元数据。

保留失败历史：[attempt1](validation/k02-runtime-attempt1.log)、
[attempt2](validation/k02-runtime-attempt2.log)、[attempt3](validation/k02-runtime-attempt3.log)。
这些轮次中 SDK/CLI 配置通过，但原实验脚本逐端准备 underlay 并同时启用 Keepalive，
在短 ping 窗口内未完成握手；第三轮只输出密钥匹配布尔值，确认内核密钥/PSK 与输入一致。
最终仅调整实验准备顺序和握手发起方式后完整通过，未修改任何内核/SDK 数据面、密码学或
Netlink 编解码。未把这些失败覆盖为 PASS，也不凭本次诊断断言已证明特定内核握手缺陷。

## 剩余限制与停止边界

- 配置按上游拆成多条 Netlink 请求，不是原子事务；失败可部分生效，明确返回错误并要求
  重新查询，不回滚。查询集合也不是一致性快照；其他管理员并发删除/改名需外部协调。
- Endpoint 本阶段只支持字面量 IP，拒绝 IPv6 zone；无 DNS 解析、自动路由或配置 DSL。
  `UpdateOnly` 对缺失 Peer 静默忽略，保持内核语义。
- 仅验证当前 Linux/amd64、目标内核及授权 VMware。未验证其他内核/架构、远程发布、
  完整多 Peer 压力、吞吐、长期稳定性或所有同时发起握手/启动恢复场景；后续范围按 K04 安排。
- 原生模块隔离验证的是类型/Family 与拒绝操作，不声称完成与原生设备的加密互通。
- Go 内存不承诺安全擦除；调用方显式导出 Key.Base64 后仍需保护自己的存储与日志。
  当前内核产物未签名等 K01 限制继续适用。
- 未实现 DKMS/DEB、守护进程、数据库、HTTP API、GRE、OVS、管理面或 Agent；
  未修改宿主默认路由、物理接口、防火墙、DNS、IP 转发或生产环境。

K02_STATUS：PASS。K03_READY：YES。本阶段交付完成后停止，不自动进入 K03。
