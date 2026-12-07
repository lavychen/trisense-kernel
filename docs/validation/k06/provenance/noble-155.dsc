-----BEGIN PGP SIGNED MESSAGE-----
Hash: SHA512

Format: 1.0
Source: linux
Binary: linux-headers-6.8.0-155, linux-tools-6.8.0-155, linux-cloud-tools-6.8.0-155, linux-libc-dev, linux-tools-common, linux-cloud-tools-common, linux-tools-host, linux-source-6.8.0, linux-doc, linux-bpf-dev, linux-image-unsigned-6.8.0-155-generic, linux-modules-6.8.0-155-generic, linux-modules-extra-6.8.0-155-generic, linux-headers-6.8.0-155-generic, linux-lib-rust-6.8.0-155-generic, linux-image-unsigned-6.8.0-155-generic-dbgsym, linux-tools-6.8.0-155-generic, linux-cloud-tools-6.8.0-155-generic, linux-buildinfo-6.8.0-155-generic, linux-modules-ipu6-6.8.0-155-generic, linux-modules-iwlwifi-6.8.0-155-generic, linux-modules-usbio-6.8.0-155-generic, linux-image-unsigned-6.8.0-155-generic-64k, linux-modules-6.8.0-155-generic-64k, linux-modules-extra-6.8.0-155-generic-64k, linux-headers-6.8.0-155-generic-64k, linux-lib-rust-6.8.0-155-generic-64k, linux-image-unsigned-6.8.0-155-generic-64k-dbgsym, linux-tools-6.8.0-155-generic-64k, linux-cloud-tools-6.8.0-155-generic-64k,
 linux-buildinfo-6.8.0-155-generic-64k, linux-modules-ipu6-6.8.0-155-generic-64k, linux-modules-iwlwifi-6.8.0-155-generic-64k, linux-modules-usbio-6.8.0-155-generic-64k, linux-image-unsigned-6.8.0-155-generic-lpae, linux-modules-6.8.0-155-generic-lpae, linux-modules-extra-6.8.0-155-generic-lpae, linux-headers-6.8.0-155-generic-lpae, linux-lib-rust-6.8.0-155-generic-lpae, linux-image-unsigned-6.8.0-155-generic-lpae-dbgsym, linux-tools-6.8.0-155-generic-lpae, linux-cloud-tools-6.8.0-155-generic-lpae, linux-buildinfo-6.8.0-155-generic-lpae, linux-modules-ipu6-6.8.0-155-generic-lpae, linux-modules-iwlwifi-6.8.0-155-generic-lpae,
 linux-modules-usbio-6.8.0-155-generic-lpae
Architecture: all amd64 armhf arm64 ppc64el s390x i386 riscv64
Version: 6.8.0-155.155
Maintainer: Ubuntu Kernel Team <kernel-team@lists.ubuntu.com>
Standards-Version: 3.9.4.0
Vcs-Git: git://git.launchpad.net/~ubuntu-kernel/ubuntu/+source/linux/+git/noble
Build-Depends: gcc-13, gcc-13-aarch64-linux-gnu [arm64] <cross>, gcc-13-arm-linux-gnueabihf [armhf] <cross>, gcc-13-powerpc64le-linux-gnu [ppc64el] <cross>, gcc-13-riscv64-linux-gnu [riscv64] <cross>, gcc-13-s390x-linux-gnu [s390x] <cross>, gcc-13-x86-64-linux-gnu [amd64] <cross>, autoconf <!stage1>, automake <!stage1>, bc <!stage1>, bindgen-0.65 [amd64 arm64 armhf ppc64el riscv64 s390x], bison <!stage1>, clang-18 [amd64 arm64 armhf ppc64el riscv64 s390x], cpio, curl <!stage1>, debhelper-compat (= 10), default-jdk-headless <!stage1>, dkms <!stage1>, flex <!stage1>, gawk <!stage1>, java-common <!stage1>, kmod <!stage1>, libaudit-dev <!stage1>, libcap-dev <!stage1>, libdw-dev <!stage1>, libelf-dev <!stage1>, libiberty-dev <!stage1>, liblzma-dev <!stage1>, libnewt-dev <!stage1>, libnl-3-dev, libnl-genl-3-dev, libnuma-dev [amd64 arm64 ppc64el s390x] <!stage1>, libpci-dev <!stage1>, libssl-dev <!stage1>, libstdc++-dev, libtool <!stage1>, libtraceevent-dev [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, libtracefs-dev [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, libudev-dev <!stage1>, libunwind8-dev [amd64 arm64 armhf ppc64el] <!stage1>, makedumpfile [amd64] <!stage1>, openssl <!stage1>, pahole [amd64 arm64 armhf ppc64el s390x riscv64] | dwarves (>= 1.21) [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, pkg-config <!stage1>, python3 <!stage1>, python3-dev <!stage1>, python3-setuptools <!stage1>, rsync [!i386] <!stage1>, rust-src [amd64 arm64 armhf ppc64el riscv64 s390x], rustc [amd64 arm64 armhf ppc64el riscv64 s390x], rustfmt [amd64 arm64 armhf ppc64el riscv64 s390x], uuid-dev <!stage1>, zstd <!stage1>
Build-Depends-Indep: asciidoc <!stage1>, bzip2 <!stage1>, python3-docutils <!stage1>, sharutils <!stage1>, xmlto <!stage1>
Package-List:
 linux-bpf-dev deb devel optional arch=amd64,armhf,arm64,i386,ppc64el,riscv64,s390x
 linux-buildinfo-6.8.0-155-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-buildinfo-6.8.0-155-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-buildinfo-6.8.0-155-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-cloud-tools-6.8.0-155 deb devel optional arch=amd64,armhf profile=!stage1
 linux-cloud-tools-6.8.0-155-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-cloud-tools-6.8.0-155-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-cloud-tools-6.8.0-155-generic-lpae deb devel optional arch=armhf profile=!stage1
 linux-cloud-tools-common deb kernel optional arch=all profile=!stage1
 linux-doc deb doc optional arch=all profile=!stage1
 linux-headers-6.8.0-155 deb devel optional arch=all profile=!stage1
 linux-headers-6.8.0-155-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-headers-6.8.0-155-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-headers-6.8.0-155-generic-lpae deb devel optional arch=armhf profile=!stage1
 linux-image-unsigned-6.8.0-155-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-image-unsigned-6.8.0-155-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-image-unsigned-6.8.0-155-generic-64k-dbgsym deb devel optional arch=arm64 profile=!stage1
 linux-image-unsigned-6.8.0-155-generic-dbgsym deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-image-unsigned-6.8.0-155-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-image-unsigned-6.8.0-155-generic-lpae-dbgsym deb devel optional arch=armhf profile=!stage1
 linux-lib-rust-6.8.0-155-generic deb devel optional arch=amd64 profile=!stage1
 linux-lib-rust-6.8.0-155-generic-64k deb devel optional arch=amd64 profile=!stage1
 linux-lib-rust-6.8.0-155-generic-lpae deb devel optional arch=amd64 profile=!stage1
 linux-libc-dev deb devel optional arch=amd64,armhf,arm64,i386,ppc64el,riscv64,s390x
 linux-modules-6.8.0-155-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-6.8.0-155-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-6.8.0-155-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-extra-6.8.0-155-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-extra-6.8.0-155-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-extra-6.8.0-155-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-ipu6-6.8.0-155-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-ipu6-6.8.0-155-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-ipu6-6.8.0-155-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-iwlwifi-6.8.0-155-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-iwlwifi-6.8.0-155-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-iwlwifi-6.8.0-155-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-usbio-6.8.0-155-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-usbio-6.8.0-155-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-usbio-6.8.0-155-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-source-6.8.0 deb devel optional arch=all profile=!stage1
 linux-tools-6.8.0-155 deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-tools-6.8.0-155-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-tools-6.8.0-155-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-tools-6.8.0-155-generic-lpae deb devel optional arch=armhf profile=!stage1
 linux-tools-common deb kernel optional arch=all profile=!stage1
 linux-tools-host deb kernel optional arch=all profile=!stage1
Checksums-Sha1:
 27dce9d91afd9433620628fde58a686f5e53cebb 230060117 linux_6.8.0.orig.tar.gz
 674b2e4728a44b980fd01787feb77231af52cae5 12587903 linux_6.8.0-155.155.diff.gz
Checksums-Sha256:
 26512115972bdf017a4ac826cc7d3e9b0ba397d4f85cd330e4e4ff54c78061c8 230060117 linux_6.8.0.orig.tar.gz
 9ba4391b6f8e154d6746dd4b3fc64f1e285c9a865c87ed89825a082d246ca778 12587903 linux_6.8.0-155.155.diff.gz
Files:
 3ce3b99b065c7c0507b82ad0f330e2fd 230060117 linux_6.8.0.orig.tar.gz
 52082cf8e73e8d804a38de50eda18001 12587903 linux_6.8.0-155.155.diff.gz
Ubuntu-Compatible-Signing: ubuntu/4 pro/3 livepatch:2025 kmod:2025

-----BEGIN PGP SIGNATURE-----

iQIzBAEBCgAdFiEE2118yvOZTjOV2k0+6Gdd7svuzqMFAmsQAUkACgkQ6Gdd7svu
zqM+pxAAtPzbSA3iZT19+c5WoeysLvKRs67e1GgoScfz8EXhZ12TX9lv1hK6fFsI
DRkfZHq649xjmLaC/+RcJke+LYTSa4LfAf/2p6xhkCKwLd+Q80bSvXFTna6+R8iC
JoCkoy+f3YeOhle5FIEvl/gQ9UNWz2kf1jiUMRgS8qLTHA7VCRATPY8TdH0Uvqo1
eokD2ZRvtU+iFStDwTaLjlgdKpixy9W16CHIAJ1zw8jniQGdxQIql6bCPf7fEK5i
RoDhu+iKbIb2yeU+l99dvXfPLGo8uLdGbXm0+FxMaR5ADraC5QqoUFa4cHvaAScX
91xx5hqaaUlBYG9NU1P/6kjUMQd0vNJ8tlOqKHAJM7MBEdrlFOn++E4ZHK6ctNWy
/SoajYEKydvMnf58aHyKbEyoLyakkrAkWWetshaLRm6YfbOXN9hTBkZZYhUNfU9C
JJs0QTpRMPw+9zyTE7+beJxzzpJ3nyBuvY/s4g3v988Nbw6wlpoybDkVnRchygNW
mZZy0nsg/ZAt+xskRfrRvxD/GpGypkbItw89dBki9Tcj2VXGJSZCH3e2oVrZ6Zuy
DIs87AJ/vnHilOn6ikYQ/OAT4QPqnFPagSk0xc+uSOpz7Gi1mw42hSHqe8Y84KA1
nYAbNAowR1ASeIP2JvE1sNfq0t5jcXGwEtL2y9KFIpHUeRmR28A=
=hkuF
-----END PGP SIGNATURE-----
