#!/usr/bin/env python3
#
# Copyright (C) 2026 LibreHU
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Verifie que les APK des applis LibreHU sont signes avec une cle officielle (certificats lus dans l'APK Signing Block,
# schemas v2, v3 et v3.1) : un APK signe avec une cle de debug ou par quelqu'un d'autre n'entre pas dans la ROM. La
# signature elle-meme n'est pas recalculee (apksigner le fait dans la CI de chaque appli).
#   check_certs.py <apk>...      sortie 1 si un certificat n'est pas attendu
import hashlib
import os
import struct
import sys

# SHA-256 des certificats : cle commune d'origine, puis cle des applis LibreHU 2026 (rotation v3)
OFFICIAL = {
    "91a1e7a1ca2c51dacbfd638a1507187b40d9400394d2902a3215f610d3fc00dc",
    "a6953f51d21979450cfe38729eb0b71b7642a3a2536f5fa806eed5fd7c42afc4",
}
SCHEMES = {0x7109871A: "v2", 0xF05368C0: "v3", 0x1B93AD61: "v3.1"}
MAGIC = b"APK Sig Block 42"


def chunks(data):
    """Length-prefixed (uint32) elements of data."""
    pos = 0
    while pos + 4 <= len(data):
        n = struct.unpack_from("<I", data, pos)[0]
        if pos + 4 + n > len(data):
            raise ValueError("truncated signing block")
        yield data[pos + 4:pos + 4 + n]
        pos += 4 + n


def certificates(path):
    """{(scheme, SHA-256 of the signing certificate)} of an APK."""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        tail_at = max(0, size - 65557)
        f.seek(tail_at)
        tail = f.read()
        eocd = tail.rfind(b"PK\x05\x06")
        if eocd < 0:
            raise ValueError("not a zip")
        directory = struct.unpack_from("<I", tail, eocd + 16)[0]
        f.seek(directory - 24)
        end = f.read(24)
        if end[8:] != MAGIC:
            raise ValueError("no v2 / v3 signature")
        length = struct.unpack("<Q", end[:8])[0]
        f.seek(directory - length)
        pairs = f.read(length - 24)
    found, pos = set(), 0
    while pos + 12 <= len(pairs):
        n, key = struct.unpack_from("<QI", pairs, pos)
        if key in SCHEMES:
            for signer in chunks(next(chunks(pairs[pos + 12:pos + 8 + n]))):
                # signed data: digests, certificates (the first one is the signer's), then fields of each scheme
                signed = chunks(next(chunks(signer)))
                next(signed)
                found.add((SCHEMES[key], hashlib.sha256(next(chunks(next(signed)))).hexdigest()))
        pos += 8 + n
    if not found:
        raise ValueError("no v2 / v3 signature")
    return found


def main():
    bad = 0
    for path in sys.argv[1:]:
        try:
            certs = certificates(path)
        except (ValueError, struct.error, StopIteration, IndexError) as e:
            print(f"{path}: {e or type(e).__name__}", file=sys.stderr)
            bad += 1
            continue
        wrong = sorted(c for _, c in certs if c not in OFFICIAL)
        if wrong:
            print(f"{path}: unexpected certificate {' '.join(wrong)}", file=sys.stderr)
            bad += 1
        else:
            print(f"{path}: LibreHU key ({', '.join(sorted(s for s, _ in certs))})")
    sys.exit(1 if bad or len(sys.argv) < 2 else 0)


if __name__ == "__main__":
    main()
