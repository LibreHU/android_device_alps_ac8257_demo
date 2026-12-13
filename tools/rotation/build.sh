#!/bin/sh
# Compile librehu_rotation (statique, sans libc, comme touchfix). Meme source dans la branche TWRP et les branches ROM
# (AC8257 et AC8227L) : sortie recovery/root/system/bin/librehu_rotation (TWRP) ou librehu/rotation/librehu_rotation
# (ROM). build.sh : aarch64 (AC8257) ; build.sh arm : ARM 32 bits EABI (AC8227L).
# Test sur PC du lecteur de MetaZone : cc -O2 -Wall -Wextra -o /tmp/lr_test test_host.c && /tmp/lr_test
set -e
cd "$(dirname "$0")"
if [ -d ../../recovery/root/system/bin ]; then OUT=../../recovery/root/system/bin/librehu_rotation
else OUT=../../librehu/rotation/librehu_rotation; fi
OUT=${LR_OUT:-$OUT}
if [ "$1" = arm ]; then TARGET="--target=armv7a-linux-gnueabi -marm -mfloat-abi=soft"
else TARGET=--target=aarch64-linux-gnu; fi
clang $TARGET -O2 -Wall -Wextra -ffreestanding -fno-stack-protector -nostdlib -static \
      -fno-builtin -fuse-ld=lld -Wl,-e,_start -Wl,--gc-sections -s -o "$OUT" librehu_rotation.c
echo "OK : $OUT ($(wc -c < "$OUT") octets)"
