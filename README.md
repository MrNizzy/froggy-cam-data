# Froggy Cam data repository

This is the **public data repository** for Froggy Cam offline packs. The app repository can stay
private: only this data repository needs to be reachable. It ships the Colombia place, address, street
and map packs; the demo CSV remains as a build example.

## Included packs

- `geonames-co-2026-11c.zip` — 35,945 populated places across Colombia, labelled with their municipality and department, from **GeoNames** (CC BY 4.0).
- `osm-address-co-2026-11.zip` — mapped street addresses across Colombia, from **OpenStreetMap**
  (ODbL 1.0).
- `osm-streets-co-2026-11.zip` — named streets across Colombia, sampled every ~60 m, from
  **OpenStreetMap** (ODbL 1.0). The app uses it as a street-level fallback when no door number is
  mapped nearby.
- `osm-tulua-2026-11.zip` — Tuluá basemap (z0–z14) as a PMTiles archive extracted from the Protomaps
  OpenStreetMap build, **OpenStreetMap** (ODbL 1.0). It is the first regional basemap; the app paints
  it offline with MapLibre.

Coverage is Colombia: latitude -4.3…13.6, longitude -82.0…-66.8. The address pack contains only
addresses actually mapped in OSM; gaps are honest and the app reports the street instead of inventing
a number.


## What the app expects

```text
catalog.json                 # a static JSON file
packs/<pack>.zip             # manifest.json + pack.sqlite (or pack.pmtiles for a map pack), flat
```

The catalog lists every pack with its source, license, attribution, coverage, zip size and SHA-256.
The app checks the zip's size and hash, then lets `GeoPackStore` validate the manifest and
`pack.sqlite` again before installing.

```json
{
  "catalogVersion": 1,
  "packs": [
    {
      "id": "geonames-co",
      "kind": "PLACE",
      "name": "Colombia places",
      "source": "GeoNames",
      "license": "CC BY 4.0",
      "attribution": "Place data © GeoNames (CC BY 4.0)",
      "version": "2026-11",
      "coverage": {
        "minLatitude": -4.3,
        "minLongitude": -79.0,
        "maxLatitude": 13.0,
        "maxLongitude": -66.8
      },
      "sizeBytes": 12000000,
      "sha256": "<sha256 of the zip>",
      "url": "https://raw.githubusercontent.com/<account>/froggy-cam-data/main/packs/geonames-co-2026-11.zip"
    }
  ]
}
```

## Build a pack

The CSV columns are `label,language,latitude,longitude`. The label is the final text the app shows
(for example `Envigado, Antioquia`); `language` is its language (`es`, `en`, `und`).

```powershell
python tools\geo-pack\build_pack.py `
  --csv example\places.csv `
  --id demo-place --kind place `
  --name "Demo places" --source "Demo" --license "CC0" `
  --attribution "Demo data, not real" `
  --version 2026-11 `
  --coverage "3.9,-76.4,4.3,-76.0" `
  --base-url "https://raw.githubusercontent.com/<account>/froggy-cam-data/main/packs" `
  --out packs
```

Address packs use the same command with `--kind address`.

## Build a country address pack from OSM

OSM street addresses come from a Geofabrik extract and need pyosmium:

```powershell
python -m pip install osmium
python tools\geo-pack\build_osm_addresses.py --pbf colombia-latest.osm.pbf --csv addresses.csv --language es
python tools\geo-pack\build_pack.py --csv addresses.csv --id osm-address-co --kind address `
  --name "Colombia addresses" --source "OpenStreetMap" --license "ODbL 1.0" `
  --attribution "© OpenStreetMap contributors (ODbL 1.0)" --version 2026-11 `
  --coverage "-4.3,-82.0,13.6,-66.8" `
  --base-url "https://raw.githubusercontent.com/MrNizzy/froggy-cam-data/main/packs" --out packs
```

Only addresses actually mapped in OSM are included; gaps are reported by the app as "no nearby address".

## Build a country street pack from OSM

When OSM has no door number, the app can still name the street. The street extractor samples named
`highway` ways (residential, tertiary, secondary, …) about every 60 m:

```powershell
python tools\geo-pack\build_osm_streets.py --pbf colombia-latest.osm.pbf --csv streets.csv --language es --sample-meters 60
python tools\geo-pack\build_pack.py --csv streets.csv --id osm-streets-co --kind street `
  --name "Colombia streets" --source "OpenStreetMap" --license "ODbL 1.0" `
  --attribution "© OpenStreetMap contributors (ODbL 1.0)" --version 2026-11 `
  --coverage "-4.3,-82.0,13.6,-66.8" `
  --base-url "https://raw.githubusercontent.com/MrNizzy/froggy-cam-data/main/packs" --out packs
```

The app shows this layer as a fallback with "sin número"; a real door number always wins.

## Build a map pack from Protomaps

A map pack is a PMTiles archive plus the same manifest. The archive is extracted from a Protomaps
build for the region; the CLI only downloads the needed ranges:

```powershell
go install github.com/protomaps/go-pmtiles@latest
go-pmtiles extract https://build.protomaps.com/20261127.pmtiles tulua.pmtiles `
  --bbox=-76.25,4.05,-76.15,4.15 --maxzoom=14
python tools\geo-pack\build_map_pack.py `
  --pmtiles tulua.pmtiles --id osm-tulua --name "Tuluá basemap" `
  --source "OpenStreetMap (Protomaps)" --license "ODbL 1.0" `
  --attribution "© OpenStreetMap contributors (ODbL 1.0)" --version 2026-11 `
  --coverage "4.05,-76.25,4.15,-76.15" `
  --base-url "https://raw.githubusercontent.com/MrNizzy/froggy-cam-data/main/packs" --out packs
```

The app's map style uses the Protomaps v4 layer schema; the pack stays outside the evidence tree.

## Build the catalog

```powershell
python tools\geo-pack\build_catalog.py `
  --packs packs `
  --base-url "https://raw.githubusercontent.com/<account>/froggy-cam-data/main/packs" `
  --out catalog.json
```

Commit `catalog.json` and the zips, or attach the zips to a GitHub Release and point the base URL at
the release assets. GitHub Pages works too; the URLs must be absolute **https**.

## Connect the app

The app's default catalog URL is
`https://raw.githubusercontent.com/MrNizzy/froggy-cam-data/main/catalog.json`. If your repository or
domain differs, open **Offline data → Catalog URL → Change** in the app and paste the new URL. The
app fetches the catalog only when the user asks for it; capture and review remain offline.

## Large data

GitHub Releases are convenient for a small app; they are not a CDN for heavy traffic. For big regions
or many users, put the zips on an object store or a static server (Caddy/nginx/MinIO) and keep the
catalog URL configurable. A private data repository needs signed URLs or a backend that holds the
credentials; never embed a GitHub token in the APK.

## Licenses and attribution

- **GeoNames**: CC BY 4.0; credit GeoNames.
- **Who's On First**: CC BY-equivalent; credit and link the license.
- **OpenStreetMap**: ODbL; credit "© OpenStreetMap contributors"; share-alike applies to a derivative
  database. Review the distribution with a legal advisor.
- The demo CSV is illustrative, not real evidence.
