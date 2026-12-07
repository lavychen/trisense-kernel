# Ubuntu 内核交付与支持策略（K06 RC，沿用 K03.1）

范围仅 Ubuntu 22.04 / 24.04、x86_64、generic。源码选择清单是
[`kernel/baselines.json`](../kernel/baselines.json)，只接受列出的精确 Kernel Release、
Ubuntu CONFIG_VERSION_SIGNATURE、架构配置及 Headers changelog 源码包/发行版/版本。
不使用运行机 uname 或 LINUX_VERSION_CODE 推断构建目标，不选最近 ABI，不回退原生 WireGuard。
DKMS 传入 release 必须与目标 Headers 一致。离线构建需要保留 Headers 的
`/usr/share/doc/linux-headers-<release>/changelog.Debian.gz`；删除该来源记录会明确拒绝构建。

| 支持目标 | 固定官方源码 Tag | ABI | 构建 | 独立 DEB 源码 DKMS | 历史 rc4 运行 |
| --- | --- | --- | --- | --- | --- |
| Jammy 22.04 / 5.15 GA | Ubuntu-5.15.0-208.218 | 208 generic | BUILD_PASS | DKMS_PASS | NOT_TESTED：无 Jammy 运行环境 |
| Jammy 22.04 / 6.8 HWE | Ubuntu-hwe-6.8-6.8.0-151.151_22.04.1 | 151 generic | BUILD_PASS | DKMS_PASS | NOT_TESTED：无 Jammy 运行环境 |
| Noble 24.04 / 6.8 GA | Ubuntu-6.8.0-124.124 | 124 generic | BUILD_PASS | DKMS_PASS | NOT_TESTED：未授权切换/重启 |
| Noble 24.04 / 6.8 GA | Ubuntu-6.8.0-155.155 | 155 generic | BUILD_PASS | DKMS_PASS | RUNTIME_PASS：真实 rc3→rc4 |
| Noble 24.04 / 7.0 HWE | Ubuntu-hwe-7.0-7.0.0-30.30_24.04.1 | 30 generic | BUILD_PASS | DKMS_PASS | RUNTIME_PASS：最小通信 |

BUILD_PASS 表示用对应真实 Headers 完成 Kbuild、模块名/aliases/vermagic、导入符号
和补丁范围检查；DKMS_PASS 表示从最终 DEB 解包的独立源码实际 DKMS add/build 成功。
RUNTIME_PASS 只适用于实际加载该产物并通过加密通信的运行内核；NOT_TESTED 表示无对应
运行环境且未测试；BLOCKED 表示具体环境或权限阻止了所要求的验证。编译及历史验收不能替代运行。
各项结果及证据统一记录在 [K03.1 结果](K03_1_RESULTS.md)，K03 历史记录保持原样。

## 未知内核及升级

其他 ABI、源版本、发行版、过渡 HWE、ARM64、AWS/Azure/OEM/lowlatency 均不支持。
未来 ABI 必须导入其官方源码，或验证现有快照与该精确 ABI 的兼容性，更新清单并发布新统一包。
不承诺自动兼容未来内核，不要求客户统一安装某个 ABI。

直接 make 返回非零并给出不支持原因。DKMS build/install 对未知目标返回标准 77，
不产生模块；内核 headers/image 的 DKMS autoinstall 钩子报告跳过而允许内核包正常配置。
这不是 TRISENSE 安装成功，也不意味着重启至该内核后业务可用。管理员升级或选择新内核前
必须检查清单、`dkms status` 和对应模块；包不会更改启动项或回退到原生 WireGuard。

项目安装入口在调用 APT 前解包候选并检查当前内核，防止 rc3 的旧 prerm 提前删除工作模块。
rc4 的 preinst 也核对当前内核；rc4 的 prerm 在未来升级时先检查当前受支持状态再让 dh_dkms
删除旧版本。rc3 缺少这一新保护，rc3→rc4 应使用随包交付的安装入口。
不能对直接 dpkg 升级 rc3 时旧脚本先运行的顺序作追溯保证。
已知目标的真实编译错误仍返回失败，保留日志，不通过禁用安全机制或忽略 DKMS 错误掩盖失败。

## 旧 ABI 安全边界

124 仅作为客户既有 ABI 的兼容验证目标，不建议新安装旧 ABI。官方 155 Headers changelog
包含 124 之后的安全修复，例如 153 条目中的 CVE-2026-99312（KVM x86）以及
155 的 LP #2178418 多项安全修复；本项目不向旧运行内核回移这些修复。
构建成功不表示旧内核满足当前生产安全要求。模块只保留该 Ubuntu 快照的 WireGuard 实现，
不修补客户整个内核；客户需按 Ubuntu 安全公告评估和更新系统。
本阶段没有完成生产安全认证、Secure Boot 强制签名、长期稳定性或跨内核重启验收。


## 1.0.0-rc1 的验收口径

五项 BUILD_PASS/DKMS_PASS 为 K03.1 的 rc4 历史证据，冻结源码/补丁/selector 与 rc4 相同。
K06 不扩大或重跑构建矩阵；新包只在现有 Noble `6.8.0-155-generic` 上执行 APT 升级、
DKMS 安装、明确卸载旧内存模块后加载最终产物及最小加密通信，最终结果见
[K06_RESULTS.md](K06_RESULTS.md)。7.0 历史 RUNTIME_PASS 不等于最终 RC 在 7.0 重新运行过。
Jammy 和 Noble 124 仍为 RUNTIME NOT_TESTED，不得将编译结果转写为运行 PASS。

五基线来源认证见 K06 Ubuntu Archive 签名索引证据；Jammy 6.8.0-151 来自官方
**jammy-proposed**，不是已在 updates/security 正式发布的生产支持承诺。
Jammy 无实机运行、124 无运行、强制模块签名、长期 HA/生产环境认证仍未完成，整体保持 RC。
仅对表中精确 ABI 提供已记录的兼容性证据；不支持任意未来 Ubuntu 22.04/24.04 ABI。
保持 Ubuntu 安全更新能力，不设置 APT hold、不冻结系统内核；新 ABI 可正常更新但 DKMS
安全跳过不代表 TRISENSE 可用。维护人员应在启动新 ABI 前确认模块可用和业务维护方案，
本候选不更换内核、不重启、不自动回退原生 WireGuard。
