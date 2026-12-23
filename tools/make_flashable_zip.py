#!/usr/bin/env python3
"""TWRP zip of a LineageOS build for the UJC201, installed by tools/flashable/update-binary.sh.

LineageOS's own zip (16.0 and 17.1) (`mka bacon`, ota_from_target_files.py) cannot be made for this tree: no recovery
(TARGET_NO_RECOVERY: "target build has specified no recovery") and no kernel built (TARGET_NO_KERNEL). This one holds:
- system.img as a raw image cut in pieces of --chunk-mib MiB (each under 2 GiB: no zip64, which TWRP's unzip may not
  read), written to the partition at their offsets and checked against the SHA-256 of the whole image;
- boot.img / boot-bootmenu.img: prebuilt/boot-librehu*.img (tools/fetch_kernel.sh: LibreHU kernel, stock AVB footer,
  androidboot.selinux=permissive);
- modules/: the connectivity modules of that kernel (prebuilt/modules), for /vendor/lib/modules;
- viper/: the ViPERFX_RE driver of the ROM's ViPER4Android app (prebuilt/viper, tools/fetch_viper.sh), installed or
  updated in /vendor/lib[64]/soundfx and declared in vendor's audio_effects;
- gpu/librehu_gpu_ddk111_twrp.zip: LibreHU's Vulkan package (prebuilt/gpu, tools/fetch_vulkan.sh), installed by the
  zip at the end; mandatory, the ROM's kernel has the PowerVR DDK 1.11 driver;
- ecnr/: LibreHU's WebRTC ECNR library (prebuilt/ecnr, tools/fetch_ecnr.sh), put in place of the maker's ECNR library
  next to libecnrhelper.so in /vendor/lib[64] (left out when prebuilt/ecnr is missing);
- vendor-cleanup/: README.md (why the maker's apps, MediaTek's framework overlay and the uVoice ECNR are removed) and
  restore.sh, copied with the backup that update-binary makes before removing them (tools/flashable/vendor-cleanup).
- librehu/odm-sepolicy.sh: generator of the ODM SELinux policy (names, ioctls and devices of the vendor policy that
  LineageOS leaves without effect), run by update-binary on the unit's own vendor policy
  (tools/flashable/odm-sepolicy.sh).

    tools/make_flashable_zip.py <system.img (sparse or raw)> <prebuilt dir> <out.zip> [--build NAME] [--chunk-mib N]
        [--lineage-version V]
--lineage-version: ro.lineage.build.version of the system image (17.1), written to info/lineage_version: the
installer refuses an update from the LineageOS Updater app when the installed system is another version.
"""
import argparse
import hashlib
import os
import struct
import sys
import zipfile

SPARSE_MAGIC = 0xED26FF3A
VIPER_FILES = ("libv4a_re_armeabi-v7a.so", "libv4a_re_arm64-v8a.so", "LICENSE", "SOURCE", "version", "SHA256SUMS")
ECNR_FILES = ("libEcnrForCustomer_armeabi-v7a.so", "libEcnrForCustomer_arm64-v8a.so", "version", "NOTICE", "SHA256SUMS")
HERE = os.path.dirname(os.path.abspath(__file__))


def raw_blocks(path):
    """The raw image's bytes, in pieces: a sparse image (Android sparse format, libsparse) expanded, a raw one read."""
    with open(path, "rb") as f:
        head = f.read(28)
        if len(head) < 28 or struct.unpack_from("<I", head)[0] != SPARSE_MAGIC:
            f.seek(0)
            while True:
                b = f.read(1 << 20)
                if not b:
                    return
                yield b
        _, major, _, file_hdr, chunk_hdr, blk, total_blks, total_chunks, _ = struct.unpack("<IHHHHIIII", head)
        if major != 1:
            raise SystemExit(f"{path}: sparse version {major}")
        f.seek(file_hdr)
        zero = bytes(1 << 20)
        for _ in range(total_chunks):
            ctype, _, csz, tsz = struct.unpack("<HHII", f.read(12))
            f.seek(chunk_hdr - 12, 1)
            n = csz * blk
            if ctype == 0xCAC1:  # raw
                while n:
                    b = f.read(min(n, 1 << 20))
                    if not b:
                        raise SystemExit(f"{path}: truncated")
                    n -= len(b)
                    yield b
            elif ctype == 0xCAC2:  # fill
                fill = f.read(4) * (1 << 18)
                while n:
                    k = min(n, len(fill))
                    n -= k
                    yield fill[:k]
            elif ctype == 0xCAC3:  # don't care: zeros in a raw image
                while n:
                    k = min(n, len(zero))
                    n -= k
                    yield zero[:k]
            elif ctype == 0xCAC4:  # crc32
                f.read(4)
            else:
                raise SystemExit(f"{path}: unknown chunk 0x{ctype:x}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("system")
    ap.add_argument("prebuilt")
    ap.add_argument("out")
    ap.add_argument("--build", default="")
    ap.add_argument("--lineage-version", default="")
    # ROM of the system image (lineage or crdroid), written to info/rom: with info/lineage_version (the ROM's own
    # version: ro.lineage.build.version, or ro.crdroid.version for crDroid) the installer refuses an update by the
    # updater app from another ROM or version.
    ap.add_argument("--rom", default="lineage", choices=("lineage", "crdroid"))
    ap.add_argument("--chunk-mib", type=int, default=1024)
    # WPA3 supplicant (HAL 1.2) of the CI, after its VNDK 28 check: wifi/ in the zip, installed in /vendor by update-binary
    # (tools/flashable/wifi-wpa3.sh) unless LibreHU/no-wpa3 is in the internal storage
    ap.add_argument("--wifi", default="")
    a = ap.parse_args()
    chunk = a.chunk_mib << 20
    boots = {"boot.img": "boot-librehu.img", "boot-bootmenu.img": "boot-librehu-bootmenu.img"}
    mods = os.path.join(a.prebuilt, "modules")
    for p in [os.path.join(a.prebuilt, v) for v in boots.values()] + [os.path.join(mods, n) for n in ("SHA256SUMS", "kernel_version")]:
        if not os.path.isfile(p):
            raise SystemExit(f"{p} missing: run tools/fetch_kernel.sh first")
    viper = os.path.join(a.prebuilt, "viper")
    for n in VIPER_FILES:
        if not os.path.isfile(os.path.join(viper, n)):
            raise SystemExit(f"{os.path.join(viper, n)} missing: run tools/fetch_viper.sh first")

    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED, allowZip64=False) as z:
        def add_bytes(name, data, mode=0o644):
            info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.external_attr = mode << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)

        add_bytes("META-INF/com/google/android/update-binary", open(os.path.join(HERE, "flashable", "update-binary.sh"), "rb").read(), 0o755)
        add_bytes("META-INF/com/google/android/updater-script", b"# LibreHU: the installer is update-binary (tools/flashable/update-binary.sh)\n")

        # system: raw pieces of `chunk` bytes, the hash of the whole image
        whole = hashlib.sha256()
        names, size, part, out = [], 0, None, None

        def next_part():
            nonlocal part, out
            if out:
                out.close()
            part = f"system.img.{len(names):03d}"
            names.append(part)
            info = zipfile.ZipInfo(part, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            out = z.open(info, "w", force_zip64=False)

        in_part = 0
        for b in raw_blocks(a.system):
            whole.update(b)
            while b:
                if out is None or in_part == chunk:
                    next_part()
                    in_part = 0
                k = min(len(b), chunk - in_part)
                out.write(b[:k])
                in_part += k
                size += k
                b = b[k:]
        if out:
            out.close()

        boot_sums = []
        for name, src in boots.items():
            p = os.path.join(a.prebuilt, src)
            z.write(p, name)
            boot_sums.append(f"{sha256(p)}  {name}")
        for n in sorted(os.listdir(mods)):
            if n.endswith(".ko") or n in ("SHA256SUMS", "kernel_version", "release.txt"):
                z.write(os.path.join(mods, n), f"modules/{n}")
        for n in VIPER_FILES:
            z.write(os.path.join(viper, n), f"viper/{n}")
        for n in ("README.md", "restore.sh"):
            z.write(os.path.join(HERE, "flashable", "vendor-cleanup", n), f"vendor-cleanup/{n}")
        # SELinux: generator of the ODM policy, run by update-binary on the unit's own vendor policy
        # (tools/flashable/odm-sepolicy.sh, tested by tools/ci/test_odm_sepolicy.sh)
        z.write(os.path.join(HERE, "flashable", "odm-sepolicy.sh"), "librehu/odm-sepolicy.sh")
        ecnr = os.path.join(a.prebuilt, "ecnr")
        if all(os.path.isfile(os.path.join(ecnr, n)) for n in ECNR_FILES):
            for n in ECNR_FILES:
                z.write(os.path.join(ecnr, n), f"ecnr/{n}")
        else:
            print("prebuilt/ecnr incomplete: zip without the WebRTC ECNR (tools/fetch_ecnr.sh)")
        if a.wifi:
            for n in ("bin/wpa_supplicant", "lib64/android.hardware.wifi.supplicant@1.2.so", "SHA256SUMS",
                      "vendor_needed.txt", "version"):
                z.write(os.path.join(a.wifi, n), f"wifi/{n}")
            z.write(os.path.join(HERE, "flashable", "wifi-wpa3.sh"), "wifi/wifi-wpa3.sh")
        # noyau -lto32 (image de 32 Mio) : zip de migration de la partition boot 10 -> 32 Mio (release du noyau),
        # lance par update-binary quand la partition fait encore 10 Mio
        b32 = os.path.join(a.prebuilt, "boot32", "librehu_boot32_twrp.zip")
        if os.path.isfile(b32):
            z.write(b32, "boot32/librehu_boot32_twrp.zip")
            boot_sums.append(f"{sha256(b32)}  boot32/librehu_boot32_twrp.zip")

        # paquet Vulkan (espace utilisateur PowerVR DDK 1.11, release latest-rc-4.19.325 du noyau, tools/fetch_vulkan.sh) :
        # son installateur est lance par update-binary a la fin ; OBLIGATOIRE depuis le 29/11/2026 (le noyau de la ROM a
        # le pilote DDK 1.11 : ecran noir sans lui)
        gpu = os.path.join(a.prebuilt, "gpu", "librehu_gpu_ddk111_twrp.zip")
        if os.path.isfile(gpu):
            z.write(gpu, "gpu/librehu_gpu_ddk111_twrp.zip")
            boot_sums.append(f"{sha256(gpu)}  gpu/librehu_gpu_ddk111_twrp.zip")
        else:
            sys.exit("prebuilt/gpu missing: the ROM's kernel (PowerVR DDK 1.11) needs the Vulkan package "
                     "(tools/fetch_vulkan.sh)")

        add_bytes("info/build", (a.build or "unknown") + "\n")
        add_bytes("info/rom", a.rom + "\n")
        if a.lineage_version:
            add_bytes("info/lineage_version", a.lineage_version + "\n")
        add_bytes("info/system.size", f"{size}\n")
        add_bytes("info/system.chunk_mib", f"{a.chunk_mib}\n")
        add_bytes("info/system.chunks", " ".join(names) + "\n")
        add_bytes("info/system.sha256", whole.hexdigest() + "\n")
        add_bytes("info/SHA256SUMS", "\n".join(boot_sums) + "\n")
    print(f"{a.out}: system {size} bytes in {len(names)} pieces, sha256 {whole.hexdigest()}, {os.path.getsize(a.out)} bytes")


if __name__ == "__main__":
    main()
