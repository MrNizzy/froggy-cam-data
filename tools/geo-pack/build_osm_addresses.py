#!/usr/bin/env python3
"""Extract street addresses from an OpenStreetMap PBF into the CSV the pack builder reads.

Requires pyosmium (`python -m pip install osmium`). Nodes and ways with `addr:housenumber` are
included; building ways are represented by the centroid of their nodes. Relations with address tags
are not included in this version.
"""
import argparse
import csv
import osmium


class AddressHandler(osmium.SimpleHandler):
    def __init__(self, writer, language: str):
        super().__init__()
        self.writer = writer
        self.language = language
        self.count = 0
        self.skipped = 0

    def node(self, node):
        tags = node.tags
        if not tags.get("addr:housenumber"):
            return
        location = node.location
        if not location.valid():
            self.skipped += 1
            return
        self.write(tags, location.lat, location.lon)

    def way(self, way):
        tags = way.tags
        if not tags.get("addr:housenumber"):
            return
        latitudes = []
        longitudes = []
        for ref in way.nodes:
            try:
                location = ref.location
            except Exception:
                continue
            if location.valid():
                latitudes.append(location.lat)
                longitudes.append(location.lon)
        if not latitudes:
            self.skipped += 1
            return
        self.write(
            tags,
            sum(latitudes) / len(latitudes),
            sum(longitudes) / len(longitudes),
        )

    def write(self, tags, latitude: float, longitude: float):
        number = (tags.get("addr:housenumber") or "").strip()
        street = (tags.get("addr:street") or tags.get("addr:place") or "").strip()
        if not number:
            return
        label = f"{street} {number}".strip() if street else number
        city = (
            tags.get("addr:city")
            or tags.get("addr:town")
            or tags.get("addr:village")
            or tags.get("addr:municipality")
            or ""
        ).strip()
        if city:
            label = f"{label}, {city}"
        self.writer.writerow([label, self.language, f"{latitude:.7f}", f"{longitude:.7f}"])
        self.count += 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pbf", required=True, help="OSM PBF extract, e.g. colombia-latest.osm.pbf")
    parser.add_argument("--csv", required=True, help="output CSV for tools/geo-pack/build_pack.py")
    parser.add_argument("--language", default="es", help="language of the labels")
    args = parser.parse_args()

    with open(args.csv, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["label", "language", "latitude", "longitude"])
        handler = AddressHandler(writer, args.language)
        handler.apply_file(args.pbf, locations=True)
    print(f"addresses={handler.count} skipped_without_location={handler.skipped}")


if __name__ == "__main__":
    main()
