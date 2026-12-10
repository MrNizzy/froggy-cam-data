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
- `osm-caribe-2026-11b.zip` — Colombia Caribe basemap (z0–z12), **OpenStreetMap** (ODbL 1.0), from a
  Protomaps PMTiles extract.
- `osm-andina-2026-11b.zip` — Colombia Andina basemap (z0–z12), same source and license.
- `osm-pacifica-2026-11b.zip` — Colombia Pacífica basemap (z0–z12), same source and license.
- `osm-orinoquia-2026-11b.zip` — Colombia Orinoquía basemap (z0–z12), same source and license.
- `osm-amazonia-2026-11b.zip` — Colombia Amazonía basemap (z0–z12), same source and license.
- `osm-insular-2026-11b.zip` — Colombia Insular basemap (z0–z12): San Andrés, Providencia and
  Malpelo, same source and license.

The map packs cover the country by natural region plus the insular department; the app picks a
downloaded region that contains the filtered captures, and the map dialog can switch to an online
Protomaps source when the user explicitly allows it.

Coverage is Colombia: latitude -4.3…13.6, longitude -82.0…-66.8. The address pack contains only
addresses actually mapped in OSM; gaps are honest and the app reports the street instead of inventing
a number.


## What the app expects

```text
catalog.json                 # a static JSON file
packs/<pack>.zip             # manifest.json + pack.sqlite (or pack.pmtiles for a map pack), flat
```

The catalog lists every pack with its source, license, attribution, coverage, zip size and SHA-256.
The app checks the zip's size and hash, then lets `GeoPackStore` validate the manifest and the data
file (`pack.sqlite`, or `pack.pmtiles` for a map pack) again before installing.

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
go-pmtiles extract https://build.protomaps.com/20261127.pmtiles andina.pmtiles `
  --bbox=-79.2,0.4,-72.0,8.8 --maxzoom=12
python tools\geo-pack\build_map_pack.py `
  --pmtiles andina.pmtiles --id osm-andina --name "Colombia Andina" `
  --source "OpenStreetMap (Protomaps)" --license "ODbL 1.0" `
  --attribution "© OpenStreetMap contributors (ODbL 1.0)" --version 2026-11 `
  --coverage "0.4,-79.2,8.8,-72.0" `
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
`https://raw.githubusercontent.com/MrNizzy/froggy-cam-data/main/catalog.json`. The store caches the
last catalog, shows it on open and refreshes on pull-to-refresh; the map dialog can also switch to an
explicitly enabled online Protomaps source. If your repository or domain differs, add the URL in the
app's catalog settings.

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

## Current catalog

- **Colombia**: Amazonía, Andina, Caribe, Insular, Orinoquía and Pacífica at street zoom, plus the
  places and address packs.
- **Cities at street zoom (z15, version 2026-12a)**: Ciudad de México, Guadalajara, Monterrey,
  Tijuana, Puebla, Querétaro, Mérida, Ciudad de Guatemala, San Salvador, Tegucigalpa, Managua,
  San José, Ciudad de Panamá, La Habana, Santo Domingo, Caracas, Quito, Guayaquil, Lima, La Paz,
  Santiago, Buenos Aires, Córdoba, Rosario, Mendoza, Montevideo, Asunción, São Paulo, Río de Janeiro,
  Belo Horizonte, Brasília, Salvador, Recife and Porto Alegre.
- **Country context (z10, version 2026-12a)**: one pack per country, tagged with a Contexto badge
  in the app, plus five Brazilian regions. They give a national overview outside the city packs;
  they are not street detail. City packs at z15 override them where both cover a point.

City packs are built from the daily Protomaps build with `pmtiles extract` for the city bbox at zoom
15, then packaged with `build_map_pack.py`. Country-wide *street* basemaps are not published: at zoom
15 they would be gigabytes per country, and a lower max zoom would overzoom blurry at street zoom.
The z10 tier is explicitly context, not navigation.

## Routing data (Sprintaria)

`routing.json` lists the offline routing tiles used by Sprintaria: 121 BRouter 1.7.10 segments of
5°x5°, one per tile, with size and SHA-256 pinned. The tiles are published as assets of the
`routing-2026-12-10` release instead of repository files, so cloning this repository stays small and
the catalog can verify exact bytes.

`countries` maps each country of the map catalog to the tiles that cover it. A tile can serve more
than one country (Uruguay, El Salvador and Puerto Rico share with a neighbour), so the app shows one
row per country but downloads each tile once.

To publish a new build: mirror the needed tiles from brouter.de, compute their SHA-256, create a new
release, and update `routing.json` with the new asset URLs and hashes. Data: OpenStreetMap
contributors (ODbL 1.0); BRouter is MIT.
