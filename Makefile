KDIR ?= /lib/modules/$(shell uname -r)/build
JOBS ?= 2
MODULE_DIR := $(CURDIR)/build/module

.PHONY: preflight build clean info verify
.NOTPARALLEL:

preflight:
	@bash scripts/preflight.sh "$(KDIR)"

build: preflight
	@case "$(JOBS)" in 1|2|3|4) ;; *) echo 'JOBS must be 1..4' >&2; exit 1;; esac
	@python3 scripts/prepare.py
	+$(MAKE) -C "$(KDIR)" M="$(MODULE_DIR)" -j$(JOBS) modules

verify:
	@python3 scripts/verify.py "$(KDIR)"

info:
	@cat UPSTREAM_VERSION
	@echo "KDIR=$(KDIR)"
	@echo "MODULE=$(MODULE_DIR)/trisense.ko"
	@if test -f "$(MODULE_DIR)/trisense.ko"; then modinfo "$(MODULE_DIR)/trisense.ko"; fi

clean:
	@python3 -c 'import pathlib, shutil; shutil.rmtree(pathlib.Path("build/module"), ignore_errors=True)'
