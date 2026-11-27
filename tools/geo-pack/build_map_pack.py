#!/usr/bin/env python3
"""Build a Froggy Cam MAP pack (.zip) from a PMTiles archive.

A map pack carries `manifest.json` and `pack.pmtiles`; the app installs the archive beside the place
and address packs and never writes it into the evidence tree. The PMTiles archive is built with
Planetiler/Tilemaker or extracted with the `pmtiles` CLI.

Example:
  python build_map_pack.py --pmtiles tulua.pmtiles --id osm-tulua --name "Tulua basemap" \
    --source "OpenStreetMap (Protomaps)" --license "ODbL 1.0" \
    --attribution "© OpenStreetMap contributors (ODbL 1.0)" --version 2026-11 \
    --coverage "4.05,-76.25,4.15,-76.15" --base-url https://example.invalid/packs --out packs
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
import zipfile
from datetime import date
from urllib.parse import quote

SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_coverage(text: str) -> dict:
    values = [float(part) for part in text.split(",")]
    if len(values) != 4:
        raise SystemExit("coverage must be minLat,minLon,maxLat,maxLon")
    min_lat, min_lon, max_lat, max_lon = values
    if not (-90 <= min_lat <= max_lat <= 90):
        raise SystemExit("invalid latitude coverage")
    if not (-180 <= min_lon <= max_lon <= 180):
        raise SystemExit("invalid longitude coverage")
    return {
        "minLatitude": min_lat,
        "minLongitude": min_lon,
        "maxLatitude": max_lat,
        "maxLongitude": max_lon,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pmtiles", required=True, help="PMTiles archive for the region")
    parser.add_argument("--id", required=True, help="stable pack id (safe directory name)")
    parser.add_argument("--name", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--license", required=True)
    parser.add_argument("--attribution", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--coverage", required=True, help="minLat,minLon,maxLat,maxLon")
    parser.add_argument("--base-url", default="https://example.invalid/packs")
    parser.add_argument("--out", required=True, help="directory for the .zip")
    args = parser.parse_args()

    if not SAFE_ID.match(args.id) or ".." in args.id:
        raise SystemExit("id must be a safe directory name")
    if not args.base_url.startswith("https://"):
        raise SystemExit("base-url must be absolute https")
    if not os.path.isfile(args.pmtiles):
        raise SystemExit("pmtiles archive is missing")

    coverage = parse_coverage(args.coverage)
    os.makedirs(args.out, exist_ok=True)

    staging = tempfile.mkdtemp(prefix="froggy-map-pack-")
    try:
        map_path = os.path.join(staging, "pack.pmtiles")
        shutil.copyfile(args.pmtiles, map_path)
        manifest = {
            "id": args.id,
            "kind": "MAP",
            "name": args.name,
            "source": args.source,
            "license": args.license,
            "attribution": args.attribution,
            "version": args.version,
            "coverage": coverage,
            "sizeBytes": os.path.getsize(map_path),
            "sha256": sha256_file(map_path),
            "builtAt": date.today().isoformat(),
        }
        manifest_path = os.path.join(staging, "manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=2)
            handle.write("\n")

        zip_name = f"{args.id}-{args.version}.zip"
        zip_path = os.path.join(args.out, zip_name)
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.write(manifest_path, "manifest.json")
            archive.write(map_path, "pack.pmtiles")

        entry = {
            "id": args.id,
            "kind": manifest["kind"],
            "name": args.name,
            "source": args.source,
            "license": args.license,
            "attribution": args.attribution,
            "version": args.version,
            "coverage": coverage,
            "sizeBytes": os.path.getsize(zip_path),
            "sha256": sha256_file(zip_path),
            "url": args.base_url.rstrip("/") + "/" + quote(zip_name),
        }
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        print(f"\nwrote {zip_path}")
    finally:
        shutil.rmtree(staging, ignore_errors=True)


if __name__ == "__main__":
    main()
