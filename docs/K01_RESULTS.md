# K01 实际验收记录

日期：2026-12-06（Asia/Shanghai）。仓库独立于 Proj，初始为空 Git 仓库；
所有新增内容仅在 `trisense-kernel` 工作目录中，未操作生产网络或 Proj。

| 输出项 | 实际结果 |
| --- | --- |
| PROJECT_STATUS | 初始化与模块实现完成；既有静态 PASS；真实 VM 运行 PASS |
| UPSTREAM_SOURCE | Ubuntu 原生 Linux WireGuard，`linux-hwe-7.0 7.0.0-30.30~24.04.1`；地址见 UPSTREAM_VERSION |
| UPSTREAM_COMMIT | `b44290cc0ccc40ae4cd2b736453a66b821021150` |
| TARGET_KERNEL | `7.0.0-30-generic` / x86_64 |
| MODIFIED_FILES | `docs/MODIFIED_FILES.txt`（提交文件清单）；上游导入范围见 `kernel/SOURCES.sha256` |
| PATCH_SUMMARY | 一个补丁、6 个文件，16 行新增/7 行删除；仅命名与外部构建所需变更 |
| BUILD_STATUS | PASS，真实外部模块 Kbuild + MODPOST 完成 |
| MODULE_NAME | `trisense`，产物 `build/module/trisense.ko` |
| RTNL_LINK_TYPE | `trisense`，真实接口创建及类型查询通过 |
| NETLINK_FAMILY | `trisense`，运行控制器查询版本 1 |
| MODULE_LOAD_STATUS | PASS：正常 `insmod` 既有产物，模块列表确认存在 |
| RTNL_LINK_TYPE_STATUS | PASS：`tri-sec0` 的 `info_kind=trisense` |
| NETLINK_FAMILY_STATUS | PASS：Family ID 45，重载后 46；版本均为 1 |
| DEVICE_LIFECYCLE_STATUS | PASS：创建、类型查询、删除；重载后再次创建及删除 |
| NATIVE_COEXISTENCE | PASS：原生 WireGuard 与 trisense 模块、接口及 Family 同时存在 |
| MODULE_UNLOAD_STATUS | PASS：正常卸载后模块及 Family 均消失 |
| MODULE_RELOAD_STATUS | PASS：再次加载、查询 Family、创建设备、删除并卸载通过 |
| KERNEL_HEALTH | PASS：无新增实际 Warning/Oops/Panic 或其他日志异常；仅允许的 O/E taint |
| RESOURCE_CLEANUP | PASS：模块、接口及 Family 恢复基线；无新增活动 slab 缓存引用，惰性别名见下文 |
| TEST_RESULTS | 见以下验收表及 `docs/validation/` 实际输出 |
| REMAINING_RISKS | 未签名、验证范围仅当前目标、无吞吐/互通/长期压力验收及既有编译告警，详见下文 |
| K01_STATUS | PASS；本次停止于 K01 |
| K02_READY | YES；仅表示 K01 必要验收完成，未进入 K02 |

Git Commit ID 在执行提交后的最终交付中给出；本地使用 `git rev-parse HEAD` 查询。

以下为初次构建时的历史环境记录，见 `docs/validation/preflight.log`；
本次最终运行验收复用用户已确认的环境，不重跑环境审计或静态验收。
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
| 模块加载/卸载/重载 | PASS：复用既有模块，正常加载与卸载均执行两次，见 `docs/validation/runtime.log` |
| 创建/删除 type trisense 接口 | PASS：运行 JSON 查询类型正确，删除后设备消失，重载后再次通过 |
| 运行 Generic Netlink 注册 | PASS：直接查询内核 Generic Netlink 控制器，版本 1，卸载后注销 |
| 原生 WireGuard 同时存在 | PASS：`wg-k01` 为 wireguard，`tri-sec0` 为 trisense；Family ID 不同 |
| 新增 Kernel Warning/Oops/资源残留 | PASS：日志增量无实际异常；活动测试资源清理完成；SLUB 惰性别名见下文 |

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

真实运行验收（2026-12-06，Asia/Shanghai）：

- 用户明确确认当前 VMware 为本次授权测试虚拟机，并明确授权 sudo；该授权仅适用于
  本次运行，不修改仓库默认禁止提权及构建目标无运行副作用的约束。第一次
  `sudo -n true` 需要口令；用户随后确认免密 sudo 已就绪，后续真实 root 命令成功。
- 仓库已有 `lab/README.md` 手工运行步骤，没有可直接复用的运行脚本。
  本次以 `lab/k01-runtime.py` 执行这些步骤并补齐重载、失败清理与日志差分；
  未运行 `make preflight/build/verify`，未重建或修改 `trisense.ko`，未修改内核补丁。
- 实际执行：`sudo -n python3 lab/k01-runtime.py > docs/validation/runtime.log 2>&1`。
  最后一次开始于 23:24:25，退出码 0。全部九项输出 PASS，详见该日志末尾。
- 基线没有 `trisense`、`wireguard` 及本次使用的三个依赖模块，也没有两个测试接口。
  正常加载原生模块和依赖，再加载现有 `build/module/trisense.ko`。
  最终一轮 `trisense` Family ID 为 45、`wireguard` 为 44，版本均为 1；
  重载后的 `trisense` Family ID 为 46。两种接口同时存在，未设置密钥、地址、路由或 UP。
- 删除测试接口并卸载 trisense 后，Family 和模块均消失；重载后重复创建/删除及卸载。
  仅卸载本次新加载的原生模块与依赖；模块列表、接口集合及既有接口的类型、标志、
  MTU、MAC、master 等记录字段、全部 Family 与基线一致。没有永久安装模块或修改现有网络。
- 首次真正加载的 taint 为 `0 -> 12288`，仅 bit 12（out-of-tree）和 bit 13（unsigned）。
  taint 在卸载后由内核保留；未尝试清除。最后一轮为 `12288 -> 12288`。
  两轮日志增量均无实际 Kernel Warning、Oops、Panic、调用栈或其他异常。
  最后一轮完整前后日志保留于本地忽略目录 `build/k01-runtime/dmesg-before.log` 和
  `dmesg-after.log`，摘要与日志增量已纳入 `docs/validation/runtime.log`。
- 原始失败记录保留：`runtime-attempt1.log` 是脚本 `dmesg --raw --color=never`
  参数互斥，在任何模块/网络写操作前退出；更正为 `dmesg --raw`。
  `runtime-attempt2.log` 的模块、接口、Family、共存、卸载、重载和健康检查均通过，
  但脚本错误地将 sysfs slab 名称仍存在直接判为资源未释放。
  未把这两次结果覆盖或伪称为完整通过。
- 资源检查补证：`trisense_allowedips_node` 和 `trisense_ratelimiter_entry` 是指向系统
  共享缓存 `:0000072` 的别名，最后一轮前后该缓存 `aliases` 活动引用数均为 3；
  `trisense_wg_peer` 是指向已销毁的 `:0001648` 的悬空别名，无活动目标。
  Linux SLUB 会保留这类 sysfs 元数据；参考
  [Linux v7.0 mm/slub.c](https://github.com/torvalds/linux/blob/v7.0/mm/slub.c)
  的 `sysfs_slab_unlink()` 和 `sysfs_slab_alias()`（明确处理 leftover link）。
  补查按真实缓存目标和活动引用判定，不把仅有别名当成活动缓存；最终完整运行通过。
  未删除这些内核管理的元数据，未修改 slab/密码学/数据面逻辑，也未关闭任何安全机制。

剩余限制：

- 本次只验证注册、设备生命周期、共存、重载和运行期间内核健康；未进行真实加密互通、
  吞吐、长期稳定性或完整内存泄漏分析，不将 K01 PASS 延伸为这些项目通过。
- 本次产物未签名。在执行签名强制策略的目标虚拟机上需通过正常签名及信任流程使用。
  本次未修改任何 Secure Boot、lockdown 或模块校验设置。
- 验证范围仅为记录的目标内核/API/架构。其他 KDIR 需要重新编译与运行验收；
  不使用强制加载或禁用安全机制规避 API/符号问题。
- 编译器识别字符串有工具名差异（gcc-13 / x86_64-linux-gnu-gcc-13），版本均为同一
  Ubuntu GCC 13.3.0。pahole 不可用，且无 vmlinux，BTF 生成跳过；未影响 .ko 生成。
- 上游 `allowedips.c` 的 `root_free_rcu`、`root_remove_peer_lists` 各有 1048 字节
  栈帧超过目标 1024 字节阈值的编译告警；函数逻辑原样保留。编译告警不等于已观察到
  运行 Kernel Warning；本次真实 VM 日志增量未出现此类运行异常。
- SLUB 惰性 sysfs 别名和 O/E taint 会保留，不代表仍有可用模块、Family、设备或新增活动缓存引用。
- 源码取得方式及 OpenPGP/Git blob 核对范围见 `docs/UPSTREAM.md`，不声称完成未执行的校验。

历史 `preflight.log`、`build.log`、`verify.log` 和 `modinfo.log` 保留原样，
其中运行 BLOCKED 是当时尚未获本次运行授权时的状态；最终状态以本页和
`runtime.log` 为准。本次仅执行 K01 授权验收及其资源清理，未进入 K02。
