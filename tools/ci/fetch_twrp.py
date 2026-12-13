#!/usr/bin/env python3
# Copyright (C) 2026 LibreHU
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Latest TWRP release of a LibreHU device repository, for the ROM zip (written to recovery by the zip only when it is
newer than the TWRP installed on the unit: decision of the owner, 13/12/2026).

    tools/ci/fetch_twrp.py <owner/repo> <tag prefix> <asset> <out dir> [--name REGEX]

Releases <tag prefix><N> (N = run number of the TWRP workflow); --name keeps only the releases whose title matches
(UJC201: "(twrp)$", builds of the twrp branch, not of twrp-1024x600 or of a CI branch). A release that is not a
prerelease (made stable by hand) wins; without one, the highest N. Writes <out dir>/twrp.img, twrp.build (N) and
twrp.version (TW_DEVICE_VERSION of that build, "<label>-b<N>-<commit>", the value of `getprop ro.librehu.twrp`), and
checks the image against the release's SHA256SUMS when it has one. Exit 0 with nothing written when no release fits
(the ROM zip is then made without TWRP)."""
import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request


def get(url, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "librehu-ci"})
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("prefix")
    ap.add_argument("asset")
    ap.add_argument("out")
    ap.add_argument("--name", default="")
    a = ap.parse_args()
    rels = []
    for page in range(1, 6):
        batch = json.loads(get(f"https://api.github.com/repos/{a.repo}/releases?per_page=100&page={page}"))
        rels += batch
        if len(batch) < 100:
            break
    cand = []
    for r in rels:
        m = re.fullmatch(re.escape(a.prefix) + r"(\d+)", r["tag_name"])
        if not m or r.get("draft"):
            continue
        if a.name and not re.search(a.name, r.get("name") or ""):
            continue
        assets = {x["name"]: x for x in r.get("assets", [])}
        if a.asset not in assets:
            continue
        cand.append((not r["prerelease"], int(m.group(1)), r, assets))
    if not cand:
        print(f"fetch_twrp: no {a.prefix}<N> release with {a.asset} in {a.repo}: ROM zip without TWRP")
        return 0
    stable, n, r, assets = max(cand, key=lambda c: (c[0], c[1]))
    img = get(assets[a.asset]["browser_download_url"], "application/octet-stream")
    digest = hashlib.sha256(img).hexdigest()
    if "SHA256SUMS" in assets:
        sums = get(assets["SHA256SUMS"]["browser_download_url"], "application/octet-stream").decode()
        want = [l.split()[0] for l in sums.splitlines() if l.split()[-1:] == [a.asset]]
        if want != [digest]:
            sys.exit(f"fetch_twrp: {a.asset} of {r['tag_name']} differs from its SHA256SUMS")
    # version shown by TWRP (ro.librehu.twrp): in the release notes, else from the run number and the commit
    m = re.search(r"\b((?:8227L|UJC201)-b%d-[0-9a-f]{7})\b" % n, r.get("body") or "")
    tgt = r.get("target_commitish") or ""
    ver = m.group(1) if m else (f"{'8227L' if '8227l' in a.prefix else 'UJC201'}-b{n}-{tgt[:7]}"
                                if re.fullmatch(r"[0-9a-f]{40}", tgt) else f"b{n}")
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "twrp.img"), "wb").write(img)
    open(os.path.join(a.out, "twrp.build"), "w").write(f"{n}\n")
    open(os.path.join(a.out, "twrp.version"), "w").write(ver + "\n")
    print(f"fetch_twrp: {r['tag_name']} ({'stable' if stable else 'prerelease'}), {a.asset} {len(img)} bytes, "
          f"sha256 {digest}, version {ver}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
