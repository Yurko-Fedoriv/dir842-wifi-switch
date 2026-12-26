# Build environment for D-Link's 2.6.30 kernel (32-bit Realtek compilers, old make/perl habits).
FROM debian:bookworm-slim
RUN dpkg --add-architecture i386 && apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc-multilib libc6:i386 zlib1g:i386 libstdc++6:i386 liblzma5:i386 \
    bc bison flex gawk perl python3 file cpio rsync squashfs-tools xz-utils libncurses-dev zlib1g-dev \
    qemu-user-static ca-certificates && rm -rf /var/lib/apt/lists/*
