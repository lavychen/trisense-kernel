-----BEGIN PGP SIGNED MESSAGE-----
Hash: SHA512

Format: 1.0
Source: linux-hwe-6.8
Binary: linux-hwe-6.8-headers-6.8.0-151, linux-hwe-6.8-tools-6.8.0-151, linux-hwe-6.8-cloud-tools-6.8.0-151, linux-image-unsigned-6.8.0-151-generic, linux-modules-6.8.0-151-generic, linux-modules-extra-6.8.0-151-generic, linux-headers-6.8.0-151-generic, linux-hwe-6.8-lib-rust-6.8.0-151-generic, linux-image-unsigned-6.8.0-151-generic-dbgsym, linux-tools-6.8.0-151-generic, linux-cloud-tools-6.8.0-151-generic, linux-buildinfo-6.8.0-151-generic, linux-modules-ipu6-6.8.0-151-generic, linux-modules-iwlwifi-6.8.0-151-generic, linux-modules-usbio-6.8.0-151-generic, linux-image-unsigned-6.8.0-151-generic-64k, linux-modules-6.8.0-151-generic-64k, linux-modules-extra-6.8.0-151-generic-64k, linux-headers-6.8.0-151-generic-64k, linux-hwe-6.8-lib-rust-6.8.0-151-generic-64k, linux-image-unsigned-6.8.0-151-generic-64k-dbgsym, linux-tools-6.8.0-151-generic-64k, linux-cloud-tools-6.8.0-151-generic-64k, linux-buildinfo-6.8.0-151-generic-64k, linux-modules-ipu6-6.8.0-151-generic-64k,
 linux-modules-iwlwifi-6.8.0-151-generic-64k, linux-modules-usbio-6.8.0-151-generic-64k, linux-image-unsigned-6.8.0-151-generic-lpae, linux-modules-6.8.0-151-generic-lpae, linux-modules-extra-6.8.0-151-generic-lpae, linux-headers-6.8.0-151-generic-lpae, linux-hwe-6.8-lib-rust-6.8.0-151-generic-lpae, linux-image-unsigned-6.8.0-151-generic-lpae-dbgsym, linux-tools-6.8.0-151-generic-lpae, linux-cloud-tools-6.8.0-151-generic-lpae, linux-buildinfo-6.8.0-151-generic-lpae, linux-modules-ipu6-6.8.0-151-generic-lpae, linux-modules-iwlwifi-6.8.0-151-generic-lpae,
 linux-modules-usbio-6.8.0-151-generic-lpae
Architecture: all amd64 armhf arm64 ppc64el s390x
Version: 6.8.0-151.151~22.04.1
Maintainer: Ubuntu Kernel Team <kernel-team@lists.ubuntu.com>
Standards-Version: 3.9.4.0
Vcs-Git: git://git.launchpad.net/~ubuntu-kernel/ubuntu/+source/linux/+git/jammy -b hwe-6.8-next
Build-Depends: gcc-12, gcc-12-aarch64-linux-gnu [arm64] <cross>, gcc-12-arm-linux-gnueabihf [armhf] <cross>, gcc-12-powerpc64le-linux-gnu [ppc64el] <cross>, gcc-12-riscv64-linux-gnu [riscv64] <cross>, gcc-12-s390x-linux-gnu [s390x] <cross>, gcc-12-x86-64-linux-gnu [amd64] <cross>, debhelper-compat (= 10), cpio, kmod <!stage1>, makedumpfile [amd64] <!stage1>, libcap-dev <!stage1>, libelf-dev <!stage1>, libnewt-dev <!stage1>, libnl-3-dev, libnl-genl-3-dev, libiberty-dev <!stage1>, default-jdk-headless <!stage1>, java-common <!stage1>, rsync [!i386] <!stage1>, libdw-dev <!stage1>, libpci-dev <!stage1>, pkg-config <!stage1>, python3 <!stage1>, python3-dev <!stage1>, python3-setuptools <!stage1>, flex <!stage1>, bison <!stage1>, libunwind8-dev [amd64 arm64 armhf ppc64el] <!stage1>, liblzma-dev <!stage1>, openssl <!stage1>, libssl-dev <!stage1>, libaudit-dev <!stage1>, bc <!stage1>, gawk <!stage1>, libudev-dev <!stage1>, autoconf <!stage1>, automake <!stage1>, libtool <!stage1>, uuid-dev <!stage1>, libnuma-dev [amd64 arm64 ppc64el s390x] <!stage1>, libtraceevent-dev [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, libtracefs-dev [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, dkms <!stage1>, curl <!stage1>, zstd <!stage1>, pahole [amd64 arm64 armhf ppc64el s390x riscv64] | dwarves (>= 1.21) [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, libstdc++-12-dev
Build-Depends-Indep: xmlto <!stage1>, bzip2 <!stage1>, sharutils <!stage1>, asciidoc <!stage1>, python3-docutils <!stage1>
Package-List:
 linux-buildinfo-6.8.0-151-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-buildinfo-6.8.0-151-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-buildinfo-6.8.0-151-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-cloud-tools-6.8.0-151-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-cloud-tools-6.8.0-151-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-cloud-tools-6.8.0-151-generic-lpae deb devel optional arch=armhf profile=!stage1
 linux-headers-6.8.0-151-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-headers-6.8.0-151-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-headers-6.8.0-151-generic-lpae deb devel optional arch=armhf profile=!stage1
 linux-hwe-6.8-cloud-tools-6.8.0-151 deb devel optional arch=amd64,armhf profile=!stage1
 linux-hwe-6.8-headers-6.8.0-151 deb devel optional arch=all profile=!stage1
 linux-hwe-6.8-lib-rust-6.8.0-151-generic deb devel optional arch=amd64 profile=!stage1
 linux-hwe-6.8-lib-rust-6.8.0-151-generic-64k deb devel optional arch=amd64 profile=!stage1
 linux-hwe-6.8-lib-rust-6.8.0-151-generic-lpae deb devel optional arch=amd64 profile=!stage1
 linux-hwe-6.8-tools-6.8.0-151 deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-image-unsigned-6.8.0-151-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-image-unsigned-6.8.0-151-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-image-unsigned-6.8.0-151-generic-64k-dbgsym deb devel optional arch=arm64 profile=!stage1
 linux-image-unsigned-6.8.0-151-generic-dbgsym deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-image-unsigned-6.8.0-151-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-image-unsigned-6.8.0-151-generic-lpae-dbgsym deb devel optional arch=armhf profile=!stage1
 linux-modules-6.8.0-151-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-6.8.0-151-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-6.8.0-151-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-extra-6.8.0-151-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-extra-6.8.0-151-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-extra-6.8.0-151-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-ipu6-6.8.0-151-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-ipu6-6.8.0-151-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-ipu6-6.8.0-151-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-iwlwifi-6.8.0-151-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-iwlwifi-6.8.0-151-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-iwlwifi-6.8.0-151-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-usbio-6.8.0-151-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-usbio-6.8.0-151-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-usbio-6.8.0-151-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-tools-6.8.0-151-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-tools-6.8.0-151-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-tools-6.8.0-151-generic-lpae deb devel optional arch=armhf profile=!stage1
Checksums-Sha1:
 27dce9d91afd9433620628fde58a686f5e53cebb 230060117 linux-hwe-6.8_6.8.0.orig.tar.gz
 0a16b36142755be4288fe75744515c46acc317fa 14106261 linux-hwe-6.8_6.8.0-151.151~22.04.1.diff.gz
Checksums-Sha256:
 26512115972bdf017a4ac826cc7d3e9b0ba397d4f85cd330e4e4ff54c78061c8 230060117 linux-hwe-6.8_6.8.0.orig.tar.gz
 7f7f8fc14056d55d658819e8949108a3afac164e9ab342f44b5f2560cf459548 14106261 linux-hwe-6.8_6.8.0-151.151~22.04.1.diff.gz
Files:
 3ce3b99b065c7c0507b82ad0f330e2fd 230060117 linux-hwe-6.8_6.8.0.orig.tar.gz
 2d45d09f852ff40d7e4329833701697a 14106261 linux-hwe-6.8_6.8.0-151.151~22.04.1.diff.gz
Ubuntu-Compatible-Signing: ubuntu/4 pro/3 livepatch:2025 kmod:2025

-----BEGIN PGP SIGNATURE-----

iQJSBAEBCgA8FiEEIHhNpbR7/d8kD2vHeVv3kQYnVRMFAmr3UekeHGJldGhhbnku
amFtaXNvbkBjYW5vbmljYWwuY29tAAoJEHlb95EGJ1UT2R4QALKZK46CLSJ4o5li
u803h7mfLh4HNua0iBagbWyqnLodYd492NWwCTrWIHMFFWz5wuWwVcrzICZ/69os
cTrZv2ld4pAbqVx15CexY1QTS6cDQYNyIDYhAUutbSaqzmCMJTZ3IK2NnBPbxbwF
apUIJ5pj/KhIt6X15MJZWR1EHlvUeO0LHmVSf7+g4NLap6wLZtwfW3VEV84dZRhB
QGrrMf0y/5NO/mHQZtfzRGAXX961Diz5883rGMVKFKcWaxPJx0YErzn2HI3n6Xbn
tt9P0VYNBm2ONWvfKQnC6egMYfmcTM+idZ/53hTzyfOwXi5La8GmYM/1ZV+MaPVj
IonqC6YFgRda0F7LkgtxWGBSh3vyk8W/Ix6qW8swMFHn7HeAX7MmM5NGne8VNwh7
9iMtSzoBkCZFzafQzrjq7zAD9Ue4UE5VrOqIApdlaWvb+e00zFV6T1Rv3ldG/40J
DVQ4/Kpy6rHDkL2wqegU5qEaOfqGgxIWAStSqG+vdJPFtNoAhOYmrozxQJpdaKuZ
87eRMBoj1+ah1ZkxHlqI43NECUY7x4To7dhvBRN6nS/yy/HU+3rvrdhhFI+AHXi7
FsGUq4cKfGCSkYrq32ZaZ6DPRu8G/NL6elIEVrbsCmYSMc7R1ldoJaU2TzKnntwR
74t0fbKzlRSJUAU58wkgt6S6FePT
=+x3k
-----END PGP SIGNATURE-----
