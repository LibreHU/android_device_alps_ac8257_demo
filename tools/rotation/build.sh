#!/bin/sh
# Compile librehu_rotation (aarch64, statique, sans libc, comme touchfix). Meme source dans la branche TWRP et les
# branches ROM : sortie recovery/root/system/bin/librehu_rotation (TWRP) ou librehu/rotation/librehu_rotation (ROM).
# Test sur PC du lecteur de MetaZone : cc -O2 -Wall -Wextra -o /tmp/lr_test test_host.c && /tmp/lr_test
set -e
cd "$(dirname "$0")"
if [ -d ../../recovery/root/system/bin ]; then OUT=../../recovery/root/system/bin/librehu_rotation
else OUT=../../librehu/rotation/librehu_rotation; fi
clang --target=aarch64-linux-gnu -O2 -Wall -Wextra -ffreestanding -fno-stack-protector -nostdlib -static \
      -fno-builtin -fuse-ld=lld -Wl,-e,_start -Wl,--gc-sections -s -o "$OUT" librehu_rotation.c
echo "OK : $OUT ($(wc -c < "$OUT") octets)"
