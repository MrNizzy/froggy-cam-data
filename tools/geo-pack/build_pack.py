#!/usr/bin/env python3
"""Build a Froggy Cam offline pack (.zip) from a small CSV.

The zip contains `manifest.json` and `pack.sqlite`; the app installs it as-is. This builder is
intentionally dependency-free so the data repository can republish packs from any machine.

Example:
  python build_pack.py --csv places.csv --id demo-place --kind place \
    --name "Demo places" --source "Demo" --license "CC0" \
    --attribution "Demo data, not real" --version 2026-11 \
    --coverage "3.9,-76.4,4.3,-76.0" --base-url "https://example.invalid/packs" \
    --out packs
"""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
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


def read_rows(path: str):
    rows = []
    with open(path, newline="", encoding="utf-8") as handle:
        for index, row in enumerate(csv.DictReader(handle), start=2):
            label = (row.get("label") or "").strip()
            if not label:
                raise SystemExit(f"row {index}: empty label")
            try:
                latitude = float(row["latitude"])
                longitude = float(row["longitude"])
            except (KeyError, ValueError):
                raise SystemExit(f"row {index}: latitude/longitude must be numbers")
            if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                raise SystemExit(f"row {index}: coordinate outside WGS84")
            rows.append(
                {
                    "label": label,
                    "language": (row.get("language") or "und").strip() or "und",
                    "latitude": latitude,
                    "longitude": longitude,
                }
            )
    if not rows:
        raise SystemExit("the CSV has no rows")
    return rows


def write_database(path: str, kind: str, rows) -> None:
    table = {"place": "places", "address": "addresses", "street": "streets"}[kind]
    database = sqlite3.connect(path)
    try:
        database.execute("CREATE TABLE meta(key TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL)")
        database.execute("INSERT INTO meta VALUES('schema','1')")
        database.execute(
            f"CREATE TABLE {table}("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "label TEXT NOT NULL, language TEXT NOT NULL, "
            "latitude REAL NOT NULL, longitude REAL NOT NULL)"
        )
        database.execute(f"CREATE INDEX {table}_lat ON {table}(latitude)")
        database.execute(f"CREATE INDEX {table}_lon ON {table}(longitude)")
        database.executemany(
            f"INSERT INTO {table}(label, language, latitude, longitude) VALUES(?,?,?,?)",
            [
                (row["label"], row["language"], row["latitude"], row["longitude"])
                for row in rows
            ],
        )
        database.commit()
    finally:
        database.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True, help="CSV with label,language,latitude,longitude")
    parser.add_argument("--id", required=True, help="stable pack id (safe directory name)")
    parser.add_argument("--kind", choices=["place", "address", "street"], required=True)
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

    rows = read_rows(args.csv)
    coverage = parse_coverage(args.coverage)
    os.makedirs(args.out, exist_ok=True)

    staging = tempfile.mkdtemp(prefix="froggy-pack-")
    try:
        pack_path = os.path.join(staging, "pack.sqlite")
        write_database(pack_path, args.kind, rows)

        manifest = {
            "id": args.id,
            "kind": {"place": "PLACE", "address": "ADDRESS", "street": "STREET"}[args.kind],
            "name": args.name,
            "source": args.source,
            "license": args.license,
            "attribution": args.attribution,
            "version": args.version,
            "coverage": coverage,
            "sizeBytes": os.path.getsize(pack_path),
            "sha256": sha256_file(pack_path),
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
            archive.write(pack_path, "pack.sqlite")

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
