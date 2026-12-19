---
name: nasa-earthdata-retrieval
description: "Use to retrieve and subset NASA Earth observation data from Earthdata CMR, SVS, GEOS-CF OPeNDAP and GIBS. Normalize timestamps, units and source metadata into validated time-series observations for visualization or sonification."
---

# NASA Earthdata, SVS, GEOS-CF & GIBS Retrieval

## When to Use
- Discovering, subsetting, and normalizing NASA Earth Observation datasets into time-series records for visualization or sonification (such as *The Earth Information Jukebox* and *NASA SVS #5533*).
- Querying NASA Scientific Visualization Studio (SVS) JSON metadata, GMAO GEOS-CF atmospheric composition runs via OPeNDAP, NASA GIBS satellite imagery snapshots, or Earthdata CMR granule catalogs.
- Enforcing strict physical unit fidelity (distinguishing column Aerosol Optical Depth from surface $\text{PM}_{2.5}$).

## Core Data Sources & Protocols

### 1. NASA Scientific Visualization Studio (SVS)
- **Web Entry**: `https://svs.gsfc.nasa.gov/<id>` (e.g., SVS 5533: `https://svs.gsfc.nasa.gov/5533`)
- **Direct JSON Metadata API**: `https://svs.gsfc.nasa.gov/api/<id>` (returns title, time range, missions, instruments, citations, and media asset groups).
- **Media Assets Base URL**: `https://svs.gsfc.nasa.gov/vis/a000000/a005500/a00<id>/<filename>` (4K/5.7K/1080p MP4s and labeled/unlabeled keyframe PNGs).

### 2. NASA GMAO GEOS-CF Atmospheric Composition
- **Resolution & Cadence**: c24 (~25 km horizontal grid, 72 vertical layers, hourly assimilation & forecast).
- **NCCS DataShare Archive**: `https://portal.nccs.nasa.gov/datashare/gmao/geos-cf/v1/ana/Y<YYYY>/M<MM>/`
  - `PM25_RH35_GCC`: Surface Particulate Matter $\le 2.5\,\mu\text{m}$ ($\mu\text{g}/\text{m}^3$)
  - `CO`: Carbon Monoxide ($\text{mol/mol}$ or $\text{ppbv}$)
  - `O3`: Tropospheric Ozone ($\text{ppbv}$)
  - `NO2` / `NOX`: Reactive Nitrogen Oxides ($\text{ppbv}$)
- **OPeNDAP Remote Subsetting (Zero Multi-GB Download)**: `https://opendap.nccs.nasa.gov/dods/gmao/geos-cf/` for server-side `lat`/`lon`/`time` slicing via `xarray`.

### 3. NASA GIBS Snapshot API & Earthdata CMR Search
- **GIBS Direct REST Snapshot (Keyless)**: `https://wvs.earthdata.nasa.gov/api/v1/snapshot` with `REQUEST=GetSnapshot`, `TIME=YYYY-MM-DDTHH:mm:ssZ`, `BBOX=min_lat,min_lon,max_lat,max_lon`, `CRS=EPSG:4326`, `LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor` (or `VIIRS_SNPP_CorrectedReflectance_TrueColor`, `MODIS_Terra_AOD_Deep_Blue_Combined`), `FORMAT=image/jpeg`, `WIDTH=1200&HEIGHT=675`.
- **Earthdata CMR Granule Discovery**: `https://cmr.earthdata.nasa.gov/search/granules.json?short_name=<collection>&temporal=<start>,<end>&bounding_box=<w>,<s,<e>,<n>`.

## Implementation Blueprints

### 1. Canonical `Observation` TypeScript Data Contract
```typescript
export interface Observation {
  id: string;
  timestamp: string;       // ISO 8601 UTC (e.g. "2023-06-07T18:00:00Z")
  imageUrl: string;        // Verified NASA GIBS Snapshot or SVS Keyframe URL
  value: number;           // Finite physical measurement
  unit: string;            // Explicit unit: "µg/m³", "ppbv", or "dimensionless"
  variable: string;        // e.g. "Surface Particulate Matter (PM2.5)"
  description: string;     // Scientific narrative & atmospheric context
  isMock: boolean;         // MUST be false for verified NASA telemetry
  coordinates?: {
    lat: number;
    lon: number;
    regionName?: string;
  };
  provenance?: {
    satellite?: string;
    instrument?: string;
    processingLevel?: string;
    citationUrl?: string;
  };
}
```

### 2. Verified Python SVS + GIBS + GEOS-CF OPeNDAP Normalizer
```python
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
import httpx
import xarray as xr

GIBS_SNAPSHOT_URL = "https://wvs.earthdata.nasa.gov/api/v1/snapshot"
SVS_API_TEMPLATE = "https://svs.gsfc.nasa.gov/api/{svs_id}"


def build_gibs_snapshot_url(iso_time: str, bbox: tuple[float, float, float, float], layer: str) -> str:
    min_lat, min_lon, max_lat, max_lon = bbox
    query = urlencode({
        "REQUEST": "GetSnapshot",
        "TIME": iso_time,
        "BBOX": f"{min_lat},{min_lon},{max_lat},{max_lon}",
        "CRS": "EPSG:4326",
        "LAYERS": layer,
        "FORMAT": "image/jpeg",
        "WIDTH": 1200,
        "HEIGHT": 675,
    })
    return f"{GIBS_SNAPSHOT_URL}?{query}"


def fetch_svs_metadata(svs_id: int = 5533) -> dict[str, object]:
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        resp = client.get(SVS_API_TEMPLATE.format(svs_id=svs_id))
        resp.raise_for_status()
        return resp.json()


def subset_geos_cf_pm25(opendap_url: str, lat: float, lon: float, start_iso: str, end_iso: str) -> list[dict[str, object]]:
    ds = xr.open_dataset(opendap_url)
    series = ds["pm25_rh35_gcc"].sel(lat=lat, lon=lon, method="nearest").sel(time=slice(start_iso, end_iso))
    records: list[dict[str, object]] = []
    for ts, val in zip(series["time"].values, series.values, strict=False):
        iso_utc = datetime.fromisoformat(str(ts)[:19]).replace(tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        records.append({
            "id": f"geos-cf-pm25-{iso_utc}",
            "timestamp": iso_utc,
            "imageUrl": build_gibs_snapshot_url(
                iso_utc,
                (lat - 5.0, lon - 5.0, lat + 5.0, lon + 5.0),
                "MODIS_Terra_CorrectedReflectance_TrueColor",
            ),
            "value": round(float(val), 3),
            "unit": "µg/m³",
            "variable": "Surface Particulate Matter (PM2.5)",
            "description": "NASA GMAO GEOS-CF surface PM2.5 assimilation (RH 35%).",
            "isMock": False,
            "coordinates": {"lat": lat, "lon": lon},
            "provenance": {
                "instrument": "GEOS-CF v1 Assimilation",
                "processingLevel": "L4",
                "citationUrl": "https://svs.gsfc.nasa.gov/5533",
            },
        })
    return records
```

## Anti-Patterns to Avoid
- **Conflating Aerosol Optical Depth (AOD) with Surface $\text{PM}_{2.5}$ or AQI**: AOD is *dimensionless* total-column extinction and MUST never be labeled in $\mu\text{g}/\text{m}^3$ or treated as ground-level AQI.
- **Swapping GIBS `BBOX` Coordinate Order under `EPSG:4326`**: WMS 1.3.0 / GIBS `EPSG:4326` requires `min_lat,min_lon,max_lat,max_lon` (latitude first!), whereas CMR `bounding_box` uses `west,south,east,north` (longitude first).
- **Downloading Full Global NetCDF4 Granules for Point Time-Series**: Always subset server-side over OPeNDAP (`xarray.open_dataset`) so queries transfer kilobytes instead of gigabytes.
- **Shipping Synthetic Fallback Data with `isMock: false`**: Any interpolated demo fallback must explicitly set `isMock: true` so scientific integrity audits never misclassify synthetic rows.

## Verification Commands
```bash
curl -fsSL "https://svs.gsfc.nasa.gov/api/5533" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['id'], d['title'])"
curl -fsSI "https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME=2023-06-07T00:00:00Z&BBOX=38,-78,43,-71&CRS=EPSG:4326&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&FORMAT=image/jpeg&WIDTH=400&HEIGHT=225" | head -n 5
```
