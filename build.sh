#!/bin/bash
# Build the firmware from nothing: container, sources, kernel, driver, programs, image.  Needs Docker, git, curl, rsync, python3 and about 5 GB.
# usage: ./build.sh      Result: build/router.bin.  Your own settings go into local/ first, see README.md
set -euo pipefail
cd "$(dirname "$0")"
step() { echo; echo "== $*"; }
[ -s local/authorized_keys ] || echo "NOTE: local/authorized_keys is missing: without it nobody can log in to the finished image."
step "container";              docker build -q -t dir842-build docker
step "sources";                tools/fetch-vendor.sh
step "image tool";             tools/build-hosttools.sh
step "kernel and driver tree"; [ -d build/client ] && echo "build/client exists, keeping it (delete it to start afresh)" || tools/prepare-client.sh > build/prepare.log
step "kernel and driver";      tools/build-client.sh
step "programs";               tools/build-userland.sh
step "image";                  tools/build-image.sh
step "done";                   ls -l build/router.bin; sha256sum build/router.bin
