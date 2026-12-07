-----BEGIN PGP SIGNED MESSAGE-----
Hash: SHA512

Format: 1.0
Source: linux
Binary: linux-source-5.15.0, linux-headers-5.15.0-208, linux-tools-common, linux-tools-5.15.0-208, linux-cloud-tools-common, linux-cloud-tools-5.15.0-208, linux-tools-host, linux-libc-dev, linux-doc, linux-image-unsigned-5.15.0-208-generic, linux-modules-5.15.0-208-generic, linux-modules-extra-5.15.0-208-generic, linux-headers-5.15.0-208-generic, linux-image-unsigned-5.15.0-208-generic-dbgsym, linux-tools-5.15.0-208-generic, linux-cloud-tools-5.15.0-208-generic, linux-buildinfo-5.15.0-208-generic, linux-modules-iwlwifi-5.15.0-208-generic, linux-image-unsigned-5.15.0-208-generic-64k, linux-modules-5.15.0-208-generic-64k, linux-modules-extra-5.15.0-208-generic-64k, linux-headers-5.15.0-208-generic-64k, linux-image-unsigned-5.15.0-208-generic-64k-dbgsym, linux-tools-5.15.0-208-generic-64k, linux-cloud-tools-5.15.0-208-generic-64k, linux-buildinfo-5.15.0-208-generic-64k, linux-modules-iwlwifi-5.15.0-208-generic-64k, linux-image-unsigned-5.15.0-208-generic-lpae,
 linux-modules-5.15.0-208-generic-lpae, linux-modules-extra-5.15.0-208-generic-lpae, linux-headers-5.15.0-208-generic-lpae, linux-image-unsigned-5.15.0-208-generic-lpae-dbgsym, linux-tools-5.15.0-208-generic-lpae, linux-cloud-tools-5.15.0-208-generic-lpae, linux-buildinfo-5.15.0-208-generic-lpae,
 linux-modules-iwlwifi-5.15.0-208-generic-lpae
Architecture: all amd64 armhf arm64 ppc64el s390x i386 riscv64
Version: 5.15.0-208.218
Maintainer: Ubuntu Kernel Team <kernel-team@lists.ubuntu.com>
Standards-Version: 3.9.4.0
Vcs-Git: git://git.launchpad.net/~ubuntu-kernel/ubuntu/+source/linux/+git/jammy
Build-Depends: autoconf <!stage1>, automake <!stage1>, bc <!stage1>, bison <!stage1>, cpio, curl <!stage1>, debhelper-compat (= 10), default-jdk-headless <!stage1>, dkms <!stage1>, flex <!stage1>, gawk <!stage1>, java-common <!stage1>, kmod <!stage1>, libaudit-dev <!stage1>, libcap-dev <!stage1>, libdw-dev <!stage1>, libelf-dev <!stage1>, libiberty-dev <!stage1>, liblzma-dev <!stage1>, libnewt-dev <!stage1>, libnuma-dev [amd64 arm64 ppc64el s390x] <!stage1>, libpci-dev <!stage1>, libssl-dev <!stage1>, libtool <!stage1>, libudev-dev <!stage1>, libunwind8-dev [amd64 arm64 armhf ppc64el] <!stage1>, makedumpfile [amd64] <!stage1>, openssl <!stage1>, pahole [amd64 arm64 armhf ppc64el s390x riscv64] | dwarves (>= 1.21) [amd64 arm64 armhf ppc64el s390x riscv64] <!stage1>, pkg-config <!stage1>, python3-dev <!stage1>, rsync <!stage1>, uuid-dev <!stage1>, zstd [amd64 s390x] <!stage1>
Build-Depends-Indep: asciidoc <!stage1>, bzip2 <!stage1>, docbook-utils <!stage1>, dvipng <!stage1>, fig2dev <!stage1>, fontconfig <!stage1>, fonts-noto-cjk <!stage1>, ghostscript <!stage1>, graphviz <!stage1>, imagemagick <!stage1>, latexmk <!stage1>, librsvg2-bin <!stage1>, python3-docutils <!stage1>, python3-sphinx <!stage1>, python3-sphinx-rtd-theme <!stage1>, sharutils <!stage1>, xmlto <!stage1>
Package-List:
 linux-buildinfo-5.15.0-208-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-buildinfo-5.15.0-208-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-buildinfo-5.15.0-208-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-cloud-tools-5.15.0-208 deb devel optional arch=amd64,armhf profile=!stage1
 linux-cloud-tools-5.15.0-208-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-cloud-tools-5.15.0-208-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-cloud-tools-5.15.0-208-generic-lpae deb devel optional arch=armhf profile=!stage1
 linux-cloud-tools-common deb kernel optional arch=all profile=!stage1
 linux-doc deb doc optional arch=all profile=!stage1
 linux-headers-5.15.0-208 deb devel optional arch=all profile=!stage1
 linux-headers-5.15.0-208-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-headers-5.15.0-208-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-headers-5.15.0-208-generic-lpae deb devel optional arch=armhf profile=!stage1
 linux-image-unsigned-5.15.0-208-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-image-unsigned-5.15.0-208-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-image-unsigned-5.15.0-208-generic-64k-dbgsym deb devel optional arch=arm64 profile=!stage1
 linux-image-unsigned-5.15.0-208-generic-dbgsym deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-image-unsigned-5.15.0-208-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-image-unsigned-5.15.0-208-generic-lpae-dbgsym deb devel optional arch=armhf profile=!stage1
 linux-libc-dev deb devel optional arch=amd64,armhf,arm64,i386,ppc64el,riscv64,s390x
 linux-modules-5.15.0-208-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-5.15.0-208-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-5.15.0-208-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-extra-5.15.0-208-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-extra-5.15.0-208-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-extra-5.15.0-208-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-modules-iwlwifi-5.15.0-208-generic deb kernel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-modules-iwlwifi-5.15.0-208-generic-64k deb kernel optional arch=arm64 profile=!stage1
 linux-modules-iwlwifi-5.15.0-208-generic-lpae deb kernel optional arch=armhf profile=!stage1
 linux-source-5.15.0 deb devel optional arch=all profile=!stage1
 linux-tools-5.15.0-208 deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-tools-5.15.0-208-generic deb devel optional arch=amd64,armhf,arm64,ppc64el,s390x profile=!stage1
 linux-tools-5.15.0-208-generic-64k deb devel optional arch=arm64 profile=!stage1
 linux-tools-5.15.0-208-generic-lpae deb devel optional arch=armhf profile=!stage1
 linux-tools-common deb kernel optional arch=all profile=!stage1
 linux-tools-host deb kernel optional arch=all profile=!stage1
Checksums-Sha1:
 01961045127c21f8a9dbaa9e7705dbb9e4cffbaa 194969557 linux_5.15.0.orig.tar.gz
 691a16776942c92285ace39c33c62aed8d8757ee 14707523 linux_5.15.0-208.218.diff.gz
Checksums-Sha256:
 4d7908da75ad50a70a0141721e259c2589b7bdcc317f7bd885b80c2ffa689211 194969557 linux_5.15.0.orig.tar.gz
 1774000c39c6939c5f55e0cd99dbdce658dedcbaeecd9e67621b22c83381f56b 14707523 linux_5.15.0-208.218.diff.gz
Files:
 cd30827a862b74fe1e5174e6aee8e534 194969557 linux_5.15.0.orig.tar.gz
 702b260e5ced9cc5e4bccce71d4e4f49 14707523 linux_5.15.0-208.218.diff.gz
Ubuntu-Compatible-Signing: ubuntu/4 pro/3 livepatch:2025 kmod:2025

-----BEGIN PGP SIGNATURE-----

iQIzBAEBCgAdFiEE2118yvOZTjOV2k0+6Gdd7svuzqMFAmsQYD8ACgkQ6Gdd7svu
zqOVvA//Xjozs36hK2LrzSppCVpBC4E1YvhGHD6AGYYQpOVxFKmn3jq3CrtpsClP
RPHIXXaMVh4inCrIfXk0Y39hAHXkwjLpcfF7GcARs0mPBIMGycsJYSI2dUxK5WVl
HClvtAI5CyJhAUvN80HB32nVTMSCqkblVNimvZTtPg+PquyOi4lz3L9dUKu3RbXA
1ngeZt7z4GnvfX3X74Y0ZfEfYjNN/vSFm3ijobduVCQsKubnSnyMDcqV9JjVtLw7
gagVMS24aZ2HeYfV2DxFPl68pP3+y04ha0CTB6yQuozxkDlhhEpc4l93xUbNTYNU
hISj2vHy4kXsKcFGEibWrmSo+Y6uo1wLIXQoDkDaubRFu5LAsLAzegDCvHij2wA5
wMwTAVLv/7zkVKhSQj9MT2X2V71PO+n6xnZx3TMdsZ+2506WL5uV9ESgUExC1IgD
l77wpNqGR7QpZgXcQQXlFJTu9ajYwRmE37eViHrC/FBMp/Nt9dq6YklH6Xw+Pcnp
orpilWEBsQVue+YWZNvutPKZ4pPQxvP9bgOEX5Mu1m75eZ7cj+Ky23gEgYPY1rcQ
7vENiT52HWxkJI/Iz48iYGdZgCURuA6IH5hp0vkZ4c251SJzqGJWDCdKvONSV0Qw
nugNIl9CeNtdnCyLaERbvFk6grCVZ/ZegSVMtaJR5R9SL6vEP2U=
=XGHa
-----END PGP SIGNATURE-----
