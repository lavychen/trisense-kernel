# K06 V1.0 集成交付结果

日期：2026-12-07（Asia/Shanghai）。此提交冻结发布输入；最终包的升级运行结果在后续
验收记录提交补全，当前不能将待执行的验收写成 PASS。包的 BUILD_INFO 精确指向构建输入
Commit，最终本地 Tag 可以包含之后的验收证据文档；不回写/重建已经验收的二进制。

基线 `78e396b6e908bdf9e16cf9dfdb626248e2c8e704`，产品 `1.0.0-rc1`，
软件包 `1.0.0~rc1`，计划本地 Tag `v1.0.0-rc1`。无远端发布。

已完成五基线来源认证：系统可信 Ubuntu Archive keyring 验证 InRelease，认证 Sources.xz，
认证精确版本 DSC/orig/diff 的 SHA256/大小，重建导入范围并逐字对比冻结源码。
证据见 [provenance.log](validation/k06/provenance.log) 及
[RESULTS.json](validation/k06/provenance/RESULTS.json)。不将上传者 DSC 签名标记为已验签。
Jammy HWE 151 是官方 proposed 来源，保留生产限制；历史原始来源记录不修改。

SDK/CLI 冻结测试及五基线兼容性分别见 tools-tests.log 和 K03_1_RESULTS.md；
K06 不重复历史矩阵。集成合同见 [PROJ_INTEGRATION.md](PROJ_INTEGRATION.md)。
最小运行脚本 `lab/k06-runtime.py` 只授权 VMware 155、rc4→RC APT、明确重载最终模块、
一次复用既有双 Namespace 加密通信和健康/清理检查。不重复 K05 OVS 或 K04 性能实验。
