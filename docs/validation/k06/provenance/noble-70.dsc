-----BEGIN PGP SIGNED MESSAGE-----
Hash: SHA512

Format: 1.0
Source: linux-hwe-7.0
Binary: linux-hwe-7.0-headers-7.0.0-30, linux-hwe-7.0-tools-7.0.0-30, linux-hwe-7.0-cloud-tools-7.0.0-30, linux-image-unsigned-7.0.0-30-generic, linux-image-unsigned-7.0.0-30-generic-dbgsym, linux-image-7.0.0-30-generic, linux-image-7.0.0-30-generic-dbgsym, linux-modules-7.0.0-30-generic, linux-headers-7.0.0-30-generic, linux-lib-rust-7.0.0-30-generic, linux-tools-7.0.0-30-generic, linux-cloud-tools-7.0.0-30-generic, linux-buildinfo-7.0.0-30-generic, linux-modules-evdi-7.0.0-30-generic, linux-modules-ipu6-7.0.0-30-generic, linux-modules-ipu7-7.0.0-30-generic, linux-modules-iwlwifi-7.0.0-30-generic, linux-modules-usbio-7.0.0-30-generic, linux-modules-vision-7.0.0-30-generic, linux-image-unsigned-7.0.0-30-generic-64k, linux-image-unsigned-7.0.0-30-generic-64k-dbgsym, linux-modules-7.0.0-30-generic-64k, linux-headers-7.0.0-30-generic-64k, linux-lib-rust-7.0.0-30-generic-64k, linux-tools-7.0.0-30-generic-64k, linux-cloud-tools-7.0.0-30-generic-64k,
 linux-buildinfo-7.0.0-30-generic-64k, linux-modules-evdi-7.0.0-30-generic-64k, linux-modules-ipu6-7.0.0-30-generic-64k, linux-modules-ipu7-7.0.0-30-generic-64k, linux-modules-iwlwifi-7.0.0-30-generic-64k, linux-modules-usbio-7.0.0-30-generic-64k,
 linux-modules-vision-7.0.0-30-generic-64k
Architecture: all amd64 armhf arm64 ppc64el s390x
Version: 7.0.0-30.30~24.04.1
Maintainer: Ubuntu Kernel Team <kernel-team@lists.ubuntu.com>
Standards-Version: 3.9.4.0
Vcs-Git: git://git.launchpad.net/~ubuntu-kernel/ubuntu/+source/linux/+git/noble -b hwe-7.0
Testsuite: autopkgtest
Testsuite-Triggers: @builddeps@, build-essential, fakeroot, fuse-overlayfs, gcc-multilib, gdb, git, python3, snapd
Build-Depends: gcc-13, gcc-13-aarch64-linux-gnu [arm64] <cross>, gcc-13-arm-linux-gnueabihf [armhf] <cross>, gcc-13-powerpc64le-linux-gnu [ppc64el] <cross>, gcc-13-riscv64-linux-gnu [riscv64] <cross>, gcc-13-s390x-linux-gnu [s390x] <cross>, gcc-13-x86-64-linux-gnu [amd64] <cross>, autoconf <!stage1>, automake <!stage1>, bc <!stage1>, bindgen-0.65 [amd64 arm64 armhf ppc64el riscv64 s390x], bison <!stage1>, clang-19 [amd64 arm64 armhf ppc64el riscv64 s390x], cpio, curl <!stage1>, debhelper-compat (= 10), default-jdk-headless <!stage1>, dkms <!stage1>, flex <!stage1>, gawk <!stage1>, java-common <!stage1>, kmod <!stage1>, libaudit-dev <!stage1>, libbpf-dev <!stage1>, libcap-dev <!stage1>, libdebuginfod-dev [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, libdw-dev <!stage1>, libelf-dev <!stage1>, libiberty-dev <!stage1>, liblzma-dev <!stage1>, libnewt-dev <!stage1>, libnl-3-dev, libnl-genl-3-dev, libnuma-dev [amd64 arm64 ppc64el s390x] <!stage1>, libpci-dev <!stage1>, libssl-dev <!stage1>, libstdc++-13-dev, libtool <!stage1>, libtraceevent-dev [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, libtracefs-dev [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, libudev-dev <!stage1>, libunwind8-dev [amd64 arm64 armhf ppc64el] <!stage1>, llvm-19-dev, makedumpfile [amd64] <!stage1>, openssl <!stage1>, pahole [amd64 arm64 armhf ppc64el s390x riscv64] | dwarves (>= 1.21) [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, pkg-config <!stage1>, python3 <!stage1>, python3-dev <!stage1>, python3-setuptools, rsync [!i386] <!stage1>, rust-1.91-src [amd64 arm64 armhf ppc64el riscv64 s390x], rustc-1.91 [amd64 arm64 armhf ppc64el riscv64 s390x], rustfmt-1.91 [amd64 arm64 armhf ppc64el riscv64 s390x], uuid-dev <!stage1>, zstd <!stage1>
Build-Depends-Indep: asciidoc <!stage1>, bzip2 <!stage1>, python3-docutils <!stage1>, sharutils <!stage1>, xmlto <!stage1>
Package-List:
 linux-buildinfo-7.0.0-30-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-buildinfo-7.0.0-30-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-cloud-tools-7.0.0-30-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-cloud-tools-7.0.0-30-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-headers-7.0.0-30-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-headers-7.0.0-30-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-hwe-7.0-cloud-tools-7.0.0-30 deb devel optional arch=amd64,armhf profile=!stage1
 linux-hwe-7.0-headers-7.0.0-30 deb devel optional arch=all profile=!stage1
 linux-hwe-7.0-tools-7.0.0-30 deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-image-7.0.0-30-generic deb kernel optional arch=armhf,ppc64el profile=!stage1
 linux-image-7.0.0-30-generic-dbgsym deb devel optional arch=armhf,ppc64el profile=!stage1
 linux-image-unsigned-7.0.0-30-generic deb kernel optional arch=amd64,arm64,s390x profile=!stage1
 linux-image-unsigned-7.0.0-30-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-image-unsigned-7.0.0-30-generic-64k-dbgsym deb devel optional arch=arm64 profile=!stage1
 linux-image-unsigned-7.0.0-30-generic-dbgsym deb devel optional arch=amd64,arm64,s390x profile=!stage1
 linux-lib-rust-7.0.0-30-generic deb devel optional arch=amd64 profile=!stage1
 linux-lib-rust-7.0.0-30-generic-64k deb devel optional arch=amd64 profile=!stage1
 linux-modules-7.0.0-30-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-7.0.0-30-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-evdi-7.0.0-30-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-evdi-7.0.0-30-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-ipu6-7.0.0-30-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-ipu6-7.0.0-30-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-ipu7-7.0.0-30-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-ipu7-7.0.0-30-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-iwlwifi-7.0.0-30-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-iwlwifi-7.0.0-30-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-usbio-7.0.0-30-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-usbio-7.0.0-30-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-vision-7.0.0-30-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-vision-7.0.0-30-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-tools-7.0.0-30-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-tools-7.0.0-30-generic-64k deb devel optional arch=arm64 profile=!stage1
Checksums-Sha1:
 84ccdabedcb5eb28af56989b6070cfa864a325a9 254937830 linux-hwe-7.0_7.0.0.orig.tar.gz
 d8fc63b4024dfacac852dbd5c6c6701188c31c71 1988323 linux-hwe-7.0_7.0.0-30.30~24.04.1.diff.gz
Checksums-Sha256:
 c6343795c8c7e4feff55f5b309365c8e0eaf49cd6abcb412e32315313f149536 254937830 linux-hwe-7.0_7.0.0.orig.tar.gz
 91a45f5cf28f149bee8cfff8a9cefd7f710467535db52eac34c88103ed746809 1988323 linux-hwe-7.0_7.0.0-30.30~24.04.1.diff.gz
Files:
 415e5d4ee110d9415c2901751e6f9c9d 254937830 linux-hwe-7.0_7.0.0.orig.tar.gz
 87709901d3e1f9c86c523877e49bf62c 1988323 linux-hwe-7.0_7.0.0-30.30~24.04.1.diff.gz
Ubuntu-Compatible-Signing: ubuntu/4 pro/3 livepatch:2025 kmod:2025

-----BEGIN PGP SIGNATURE-----

iQIzBAEBCgAdFiEEOdMBrFJziXWR5e+rkdhqW2QaBCYFAmp1x3EACgkQkdhqW2Qa
BCbg1A/9Ho5PRwxf78tag/z29bk3LQjN9lypgQJfc5CNB7Uqwqo8P/eBKjQd7Nj1
C15CCZenwHBIZG7Bbph0/1o8id9C99uzxBycoLhUSPrQ7YVU20pALRqjPUPnrc3W
FaSyjvinNZ7wROfQZHe/F2aA5p2+L5y4VeckeLF3VcSag1LYIIniyUkfK/GmR3c1
4mfjDaQ6fleCxro55ih8SdfAlWFXMugofnAPC5aXcBAhEh5m1dTEaFGyCiMcruZN
1sOiZudSIpExI4pGm9Trf1pD9qL/FnItH5/+trlzfSgH085tRSqLEcWOFJRQSXEH
BAetmN/aGW6Z2Fba97z5Q4OXj6MrmCQc5cnkBHqDINGy7phq3lVDfDb0gMfl7NdP
BzajPhQ7s3dSjNtiLSH08yZQXFvpUafwRrlvTVPvK1dcd5nWL+jNp8E7z+S2PhSm
6kEfRkIFlGgYI032gdcz6FsNhT/zY4gm30feoEGv5XrGiOjtGr1jaTD7g5HVrIxt
q9EFjB24adnp9CSIbsDtNLJxGcbVxa7nGB3H/y492GXx1VS65i5uqlJUnGEEqBCN
hdVbGFsvX00DJnASzwG6/cy/YBWISaExmcavbrVj8ImwpNGcAg0KqyL/KJ6Tclag
/4LwkWhYql0VZr7nGsO8K7n29a44YwVth/CSlddmHyA5IQnvAjA=
=Lyhs
-----END PGP SIGNATURE-----
