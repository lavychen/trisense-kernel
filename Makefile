KDIR ?= /lib/modules/$(shell uname -r)/build
JOBS ?= 2
MODULE_DIR := $(CURDIR)/build/module

.PHONY: preflight build clean info verify
.NOTPARALLEL:

preflight:
	@bash scripts/preflight.sh "$(KDIR)"

build: preflight
	@case "$(JOBS)" in 1|2|3|4) ;; *) echo 'JOBS must be 1..4' >&2; exit 1;; esac
	@python3 scripts/prepare.py --kdir "$(KDIR)" $(if $(KERNELRELEASE),--kernel "$(KERNELRELEASE)")
	+$(MAKE) -C "$(KDIR)" M="$(MODULE_DIR)" -j$(JOBS) modules

verify:
	@python3 scripts/verify.py "$(KDIR)"

info:
	@python3 scripts/source_selector.py --kdir "$(KDIR)" $(if $(KERNELRELEASE),--kernel "$(KERNELRELEASE)")
	@echo "KDIR=$(KDIR)"
	@echo "MODULE=$(MODULE_DIR)/trisense.ko"
	@if test -f "$(MODULE_DIR)/trisense.ko"; then modinfo "$(MODULE_DIR)/trisense.ko"; fi

clean:
	@python3 -c 'import pathlib, shutil; shutil.rmtree(pathlib.Path("build/module"), ignore_errors=True)'

# K02 userspace only; neither target loads a module or changes networking.
.PHONY: tools test-tools
tools:
	@case "$(JOBS)" in 1|2|3|4) ;; *) echo 'JOBS must be 1..4' >&2; exit 1;; esac
	@mkdir -p build/bin
	@GOMAXPROCS=$(JOBS) go build -p $(JOBS) -trimpath -ldflags "-X main.version=$$(cat VERSION) -X main.commit=$$(git describe --always --dirty)" -o build/bin/trisense-ctl ./cmd/trisense-ctl

test-tools:
	@case "$(JOBS)" in 1|2|3|4) ;; *) echo 'JOBS must be 1..4' >&2; exit 1;; esac
	@cd sdk && GOMAXPROCS=$(JOBS) go test -p $(JOBS) ./...
	@GOMAXPROCS=$(JOBS) go test -p $(JOBS) ./cmd/...

# K03: build/inspect only. Installation is an explicit, separate action.
PACKAGE_VERSION ?= $(shell cat VERSION)
export JOBS PACKAGE_VERSION
.PHONY: package package-kernel package-tools verify-package
package:
	@python3 scripts/package.py all
package-kernel:
	@python3 scripts/package.py kernel
package-tools:
	@python3 scripts/package.py tools
verify-package:
	@python3 scripts/verify-package.py

.PHONY: release
release:
	@python3 scripts/release.py
