#!/usr/bin/env python3
"""Extract named streets from an OpenStreetMap PBF into the CSV the pack builder reads.

Requires pyosmium (`python -m pip install osmium`). Only ways that carry a `highway` tag and a
`name` are included; the way is sampled every `--sample-meters` so a nearest-point index can answer
"which street is here" without storing every OSM node. Address points (with `addr:housenumber`) are
extracted separately by build_osm_addresses.py.

The result is a street-level fallback: the app can name the street when no mapped door number is
nearby, and says so instead of inventing a number.
"""
import argparse
import csv
import math

import osmium

# Streets a person would use to describe an address. Service roads, footways, paths and tracks are
# left out: they are not postal streets and would only add noise and size.
STREET_TYPES = {
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "unclassified",
    "residential",
    "living_street",
    "pedestrian",
    "road",
}


def haversine(lat1, lon1, lat2, lon2):
    radius = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(h))


def interpolate(lat1, lon1, lat2, lon2, fraction):
    return lat1 + (lat2 - lat1) * fraction, lon1 + (lon2 - lon1) * fraction


class StreetHandler(osmium.SimpleHandler):
    def __init__(self, writer, language, sample_meters, bbox):
        super().__init__()
        self.writer = writer
        self.language = language
        self.sample_meters = sample_meters
        self.bbox = bbox
        self.count = 0
        self.ways = 0

    def way(self, way):
        tags = way.tags
        if tags.get("highway") not in STREET_TYPES:
            return
        name = (tags.get("name") or "").strip()
        if not name:
            return
        try:
            coords = [(node.lat, node.lon) for node in way.nodes]
        except Exception:
            return
        if len(coords) < 2:
            return
        self.ways += 1
        emitted = 0
        # Walk the geometry once and drop a point every sample_meters, measured along the way, so a
        # way made of many short segments does not leave bigger gaps than requested.
        carry = 0.0
        for (lat1, lon1), (lat2, lon2) in zip(coords, coords[1:]):
            length = haversine(lat1, lon1, lat2, lon2)
            if length <= 0:
                continue
            position = 0.0
            while carry + (length - position) >= self.sample_meters:
                position += self.sample_meters - carry
                fraction = position / length
                lat, lon = interpolate(lat1, lon1, lat2, lon2, fraction)
                if not self.bbox or self._inside(lat, lon):
                    self.writer.writerow([name, self.language, f"{lat:.7f}", f"{lon:.7f}"])
                    emitted += 1
                    self.count += 1
                carry = 0.0
            carry += length - position
        if emitted == 0:
            lat, lon = coords[0]
            if not self.bbox or self._inside(lat, lon):
                self.writer.writerow([name, self.language, f"{lat:.7f}", f"{lon:.7f}"])
                self.count += 1

    def _inside(self, lat, lon):
        min_lon, min_lat, max_lon, max_lat = self.bbox
        return min_lat <= lat <= max_lat and min_lon <= lon <= max_lon


def parse_bbox(text):
    if not text:
        return None
    values = [float(part) for part in text.split(",")]
    if len(values) != 4:
        raise SystemExit("bbox must be minLon,minLat,maxLon,maxLat")
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pbf", required=True, help="OSM PBF extract, e.g. colombia-latest.osm.pbf")
    parser.add_argument("--csv", required=True, help="output CSV for tools/geo-pack/build_pack.py")
    parser.add_argument("--language", default="es", help="language of the labels")
    parser.add_argument("--sample-meters", type=float, default=60.0)
    parser.add_argument("--bbox", default=None, help="optional minLon,minLat,maxLon,maxLat filter")
    args = parser.parse_args()

    bbox = parse_bbox(args.bbox)
    with open(args.csv, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["label", "language", "latitude", "longitude"])
        handler = StreetHandler(writer, args.language, args.sample_meters, bbox)
        handler.apply_file(args.pbf, locations=True)
    print(f"street ways={handler.ways} sampled_points={handler.count}")


if __name__ == "__main__":
    main()
