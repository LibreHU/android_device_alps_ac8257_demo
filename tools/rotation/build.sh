#!/bin/sh
# Compile librehu_rotation (aarch64, statique, sans libc, comme touchfix) -> recovery/root/system/bin/librehu_rotation
# Test sur PC du lecteur de MetaZone : cc -O2 -Wall -Wextra -o /tmp/lr_test test_host.c && /tmp/lr_test
set -e
cd "$(dirname "$0")"
clang --target=aarch64-linux-gnu -O2 -Wall -Wextra -ffreestanding -fno-stack-protector -nostdlib -static \
      -fno-builtin -fuse-ld=lld -Wl,-e,_start -Wl,--gc-sections -s -o ../../recovery/root/system/bin/librehu_rotation \
      librehu_rotation.c
echo "OK : recovery/root/system/bin/librehu_rotation ($(wc -c < ../../recovery/root/system/bin/librehu_rotation) octets)"
