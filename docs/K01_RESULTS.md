# K01 实际验收记录

日期：2026-12-06（Asia/Shanghai）。仓库独立于 Proj，初始为空 Git 仓库；
所有新增内容仅在 `trisense-kernel` 工作目录中，未操作生产网络或 Proj。

| 输出项 | 实际结果 |
| --- | --- |
| PROJECT_STATUS | 初始化与模块实现完成；静态 PASS；运行 BLOCKED |
| UPSTREAM_SOURCE | Ubuntu 原生 Linux WireGuard，`linux-hwe-7.0 7.0.0-30.30~24.04.1`；地址见 UPSTREAM_VERSION |
| UPSTREAM_COMMIT | `b44290cc0ccc40ae4cd2b736453a66b821021150` |
| TARGET_KERNEL | `7.0.0-30-generic` / x86_64 |
| MODIFIED_FILES | `docs/MODIFIED_FILES.txt`（提交文件清单）；上游导入范围见 `kernel/SOURCES.sha256` |
| PATCH_SUMMARY | 一个补丁、6 个文件，16 行新增/7 行删除；仅命名与外部构建所需变更 |
| BUILD_STATUS | PASS，真实外部模块 Kbuild + MODPOST 完成 |
| MODULE_NAME | `trisense`，产物 `build/module/trisense.ko` |
| RTNL_LINK_TYPE | `trisense`（源码、编译宏及 alias 已核对；运行注册未测） |
| NETLINK_FAMILY | `trisense`，版本 1（产物内名称及 alias 已核对；运行注册未测） |
| MODULE_LOAD_STATUS | BLOCKED：当前有效权限不含 CAP_SYS_MODULE，未尝试加载 |
| NATIVE_COEXISTENCE | BLOCKED：未执行运行共存测试，当前有效权限也不含 CAP_NET_ADMIN |
| TEST_RESULTS | 见以下验收表及 `docs/validation/` 实际输出 |
| REMAINING_RISKS | 运行验收、签名、目标版本兼容范围及编译告警，详见下文 |
| K01_STATUS | BLOCKED（运行验收未完成，不能标记整体 PASS）；本次停止于 K01 |

Git Commit ID 在执行提交后的最终交付中给出；本地使用 `git rev-parse HEAD` 查询。

环境为 Ubuntu 24.04.4 LTS、VMware、非容器，运行内核与目标内核一致。
匹配的 Headers 及 Module.symvers 已安装，目标源包版本与头文件包版本一致。
GCC 13.3.0、Make 4.3、Go 1.22.1（K01 未使用 Go）。当前 uid=1000，
CapEff=0，Seccomp=0；modules_disabled=0，lockdown 当前为 none。
`/sys/firmware/efi` 不存在、mokutil 未安装；观察到 legacy 启动环境，不能通过
EFI 变量读取 Secure Boot 固件状态，不将其标记为已确认 Disabled。
详细输出保存在 `docs/validation/preflight.log`。

| 验收 | 状态与证据 |
| --- | --- |
| 上游来源与固定版本 | PASS：官方标签/API、对应发行源码包、归档 SHA256、37 文件清单均记录 |
| 最小源码差异 | PASS：工作副本匹配补丁，其他文件逐字保持上游；UAPI 仅更改 Family 名称 |
| 加密/报文/数据处理逻辑 | PASS：补丁无此类变更；AllowedIPs 仅缓存运行名称改变 |
| make preflight | PASS：构建依赖与匹配目标 Headers/Kbuild/Module.symvers 可用 |
| make clean | PASS：清理 build/module 后重新构建，源码和宿主机保持原样 |
| make build KDIR=/usr/src/linux-headers-7.0.0-30-generic JOBS=2 | PASS，记录见 `docs/validation/build.log` |
| make verify KDIR=/usr/src/linux-headers-7.0.0-30-generic | PASS，记录见 `docs/validation/verify.log` |
| make info | PASS：输出固定来源、KDIR、产物路径及真实 modinfo |
| 产物格式及 modinfo | PASS：x86_64 relocatable ELF，GPL v2，原始作者保留，描述为 TRISENSE Kernel Access |
| 完整 vermagic | PASS：`7.0.0-30-generic SMP preempt mod_unload modversions`，与目标原生模块完整一致 |
| 内核符号 | PASS：194 个导入符号均在目标 Module.symvers 中；模块无导出符号，无 MODPOST 阻塞 |
| 编译生效命名 | PASS：KBUILD_MODNAME、固定 UAPI 预包含、编译产物 Family 名及两个 alias 核对成功 |
| slab 缓存命名 | PASS（静态）：产物包含 trisense_wg_peer / trisense_allowedips_node / trisense_ratelimiter_entry |
| 模块加载/卸载 | BLOCKED，未执行 |
| 创建/删除 type trisense 接口 | BLOCKED，未执行 |
| 运行 Generic Netlink 注册 | BLOCKED，未执行 |
| 原生 WireGuard 同时存在 | BLOCKED，未执行；原生模块已安装但当前未加载 |
| 新增 Kernel Warning/Oops/资源残留 | BLOCKED：未执行运行测试，不能判定通过 |

最终产物：8,027,176 字节。

```text
SHA256=24d4fb7221d6c36ca8a12494a90d8fdcd1082367c173cf63535dd069c1479314
srcversion=8C40458D05C792237780797
depends=udp_tunnel,ip6_udp_tunnel,libcurve25519
alias=rtnl-link-trisense
alias=net-pf-16-proto-16-family-trisense
```

这些值对应本次本地构建；包含调试信息、构建路径等的重建产物不保证字节相同。
二进制按 `.gitignore` 留在本地，不提交 Git。

剩余限制：

- 尚无已授权且具有所需权限的独立测试虚拟机运行结果；必须按 `lab/README.md`
  补齐加载、接口、Family、共存、卸载和内核日志/资源检查后才能标记运行 PASS。
- 本次产物未签名。在执行签名强制策略的目标虚拟机上需通过正常签名及信任流程使用。
  本次未修改任何 Secure Boot、lockdown 或模块校验设置。
- 验证范围仅为记录的目标内核/API/架构。其他 KDIR 需要重新编译与运行验收；
  不使用强制加载或禁用安全机制规避 API/符号问题。
- 编译器识别字符串有工具名差异（gcc-13 / x86_64-linux-gnu-gcc-13），版本均为同一
  Ubuntu GCC 13.3.0。pahole 不可用，且无 vmlinux，BTF 生成跳过；未影响 .ko 生成。
- 上游 `allowedips.c` 的 `root_free_rcu`、`root_remove_peer_lists` 各有 1048 字节
  栈帧超过目标 1024 字节阈值的编译告警；函数逻辑原样保留。编译告警不等于已观察到
  运行 Kernel Warning，后者仍须 VM 验收。
- 源码取得方式及 OpenPGP/Git blob 核对范围见 `docs/UPSTREAM.md`，不声称完成未执行的校验。

未执行 sudo、insmod、rmmod、modprobe 加载或网络写操作。预检只使用了
`modinfo` 和 `modprobe --show-depends` 等只读查询。未进入 K02。
