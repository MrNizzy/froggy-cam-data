#!/usr/bin/env python3
"""Assemble a Froggy Cam catalog.json from a directory of pack zips.

Each zip must contain a flat `manifest.json` and `pack.sqlite`. The catalog's size and SHA-256 cover
the zip; the app verifies them before installation.
"""
import argparse
import hashlib
import json
import os
import zipfile
from urllib.parse import quote


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packs", required=True, help="directory with pack .zip files")
    parser.add_argument("--base-url", required=True, help="https URL prefix for the zips")
    parser.add_argument("--out", required=True, help="catalog.json path")
    args = parser.parse_args()

    if not args.base_url.startswith("https://"):
        raise SystemExit("base-url must be absolute https")

    entries = []
    for name in sorted(os.listdir(args.packs)):
        if not name.endswith(".zip"):
            continue
        path = os.path.join(args.packs, name)
        with zipfile.ZipFile(path) as archive:
            try:
                manifest = json.loads(archive.read("manifest.json"))
            except KeyError:
                raise SystemExit(f"{name}: missing manifest.json")
        entries.append(
            {
                "id": manifest["id"],
                "kind": manifest["kind"],
                "name": manifest["name"],
                "source": manifest["source"],
                "license": manifest["license"],
                "attribution": manifest["attribution"],
                "version": manifest["version"],
                "coverage": manifest["coverage"],
                "sizeBytes": os.path.getsize(path),
                "sha256": sha256_file(path),
                "url": args.base_url.rstrip("/") + "/" + quote(name),
            }
        )

    entries.sort(key=lambda entry: entry["id"])
    catalog = {"catalogVersion": 1, "packs": entries}
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(catalog, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(f"wrote {args.out} with {len(entries)} pack(s)")


if __name__ == "__main__":
    main()
