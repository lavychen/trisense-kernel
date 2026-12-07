# Standalone DKMS source build. The original K01 sources and patch are retained.
KDIR ?= /lib/modules/$(shell uname -r)/build
JOBS ?= 2
.PHONY: all clean
.NOTPARALLEL:
all:
	@case "$(JOBS)" in 1|2|3|4) ;; *) echo 'JOBS must be 1..4' >&2; exit 1;; esac
	@test -f "$(KDIR)/Module.symvers"
	@python3 scripts/prepare.py --kdir "$(KDIR)" $(if $(KERNELRELEASE),--kernel "$(KERNELRELEASE)")
	+$(MAKE) -C "$(KDIR)" M="$(CURDIR)/build/module" -j$(JOBS) modules
clean:
	@python3 -c 'import pathlib, shutil; shutil.rmtree(pathlib.Path("build/module"), ignore_errors=True)'
