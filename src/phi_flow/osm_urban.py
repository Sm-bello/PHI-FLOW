"""OpenStreetMap real-city building extraction -> ENU polygons -> watertight STL.

Zero heavy GIS dependencies (uses stdlib urllib + numpy). Projects WGS84 footprints
into local right-handed ENU meters via Contract 1 (`wgs84_to_enu`), filters tiny
sheds (< min_area_m2), and records per-building height provenance explicitly:
  - ``osm_height_tag``: explicit OSM ``height`` attribute
  - ``osm_levels_x_3.5m``: derived from ``building:levels`` tag
  - ``imputed_default``: fallback estimate when no height metadata exists

NOTE: Satellite/OSM-derived building geometry is NOT surveyed CAD geometry.
Always record source, resolution, and imputed-height counts in case provenance.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any
import urllib.parse
import urllib.request

import numpy as np

from phi_flow.contracts import CoordinateFrame, wgs84_to_enu


@dataclass
class UrbanPolygonBuilding:
    """Single real-world extruded polygon building in local ENU meters."""

    osm_id: str
    name: str
    footprint_enu: list[list[float]]  # closed or open [(x, y), ...]
    height_m: float
    height_source: str  # osm_height_tag | osm_levels_x_3.5m | imputed_default
    area_m2: float
    building_type: str = "yes"
    footprint_source: str = "openstreetmap"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _polygon_area_and_orient_ccw(pts: np.ndarray) -> tuple[float, np.ndarray]:
    """Compute signed shoelace area and return CCW-oriented open polygon."""
    if len(pts) > 2 and np.allclose(pts[0], pts[-1]):
        pts = pts[:-1]
    x, y = pts[:, 0], pts[:, 1]
    signed = 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    if signed < 0.0:
        pts = pts[::-1].copy()
        signed = -signed
    return signed, pts


def _parse_height(tags: dict[str, str], default_height_m: float = 10.5) -> tuple[float, str]:
    raw_h = tags.get("height", "").strip().lower().replace("m", "").strip()
    if raw_h:
        try:
            h = float(raw_h.split()[0])
            if 2.0 <= h <= 400.0:
                return h, "osm_height_tag"
        except ValueError:
            pass
    raw_lv = tags.get("building:levels", "").strip()
    if raw_lv:
        try:
            lv = float(raw_lv.split(";")[0])
            if 1.0 <= lv <= 100.0:
                return lv * 3.5, "osm_levels_x_3.5m"
        except ValueError:
            pass
    return float(default_height_m), "imputed_default"


def _ear_clip_triangulate(pts: np.ndarray) -> list[tuple[int, int, int]]:
    """Simple ear-clipping triangulation for CCW 2D polygons (no extra deps)."""
    n = len(pts)
    if n < 3:
        return []
    if n == 3:
        return [(0, 1, 2)]

    def cross2(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
        return float((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))

    def pt_in_tri(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> bool:
        c1 = cross2(a, b, p)
        c2 = cross2(b, c, p)
        c3 = cross2(c, a, p)
        return (c1 >= -1e-9) and (c2 >= -1e-9) and (c3 >= -1e-9)

    idxs = list(range(n))
    tris: list[tuple[int, int, int]] = []
    guard = 0
    while len(idxs) > 3 and guard < 4 * n * n:
        guard += 1
        clipped = False
        m = len(idxs)
        for i in range(m):
            i_prev = idxs[(i - 1) % m]
            i_cur = idxs[i]
            i_next = idxs[(i + 1) % m]
            a, b, c = pts[i_prev], pts[i_cur], pts[i_next]
            if cross2(a, b, c) <= 1e-8:
                continue
            if any(pt_in_tri(pts[k], a, b, c) for k in idxs if k not in (i_prev, i_cur, i_next)):
                continue
            tris.append((i_prev, i_cur, i_next))
            idxs.pop(i)
            clipped = True
            break
        if not clipped:
            # Degenerate polygon fallback: fan triangulation
            tris = [(0, i, i + 1) for i in range(1, n - 1)]
            return tris
    if len(idxs) == 3:
        tris.append((idxs[0], idxs[1], idxs[2]))
    return tris


def fetch_osm_buildings_enu(
    origin_lat_deg: float = 9.0579,
    origin_lon_deg: float = 7.4951,
    origin_alt_m: float = 476.0,
    half_size_m: float = 150.0,
    min_area_m2: float = 25.0,
    default_height_m: float = 10.5,
    district_name: str = "abuja_cbd",
    timeout_s: int = 25,
) -> tuple[CoordinateFrame, list[UrbanPolygonBuilding]]:
    """Fetch real OSM building footprints from Overpass API and project to ENU meters."""
    frame = CoordinateFrame(
        name=f"{district_name}_enu",
        origin_lat_deg=origin_lat_deg,
        origin_lon_deg=origin_lon_deg,
        origin_alt_m=origin_alt_m,
        altitude_datum="AGL",
    )
    d_lat = half_size_m / 111320.0
    d_lon = half_size_m / (111320.0 * max(np.cos(np.deg2rad(origin_lat_deg)), 0.1))
    south, north = origin_lat_deg - d_lat, origin_lat_deg + d_lat
    west, east = origin_lon_deg - d_lon, origin_lon_deg + d_lon

    query = f'[out:json][timeout:20];way["building"]({south:.6f},{west:.6f},{north:.6f},{east:.6f});out geom;'
    endpoints = (
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
    )
    payload = None
    last_err: Exception | None = None
    data_bytes = urllib.parse.urlencode({"data": query}).encode("utf-8")
    for url in endpoints:
        try:
            req = urllib.request.Request(url, data=data_bytes, headers={"User-Agent": "PHI-FLOW/0.4 (research)"})
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                break
        except Exception as exc:
            last_err = exc
    if payload is None:
        raise RuntimeError(f"Failed to reach Overpass API: {last_err}")

    buildings: list[UrbanPolygonBuilding] = []
    for elem in payload.get("elements", []):
        geom_pts = elem.get("geometry", [])
        if len(geom_pts) < 3:
            continue
        wgs = np.array([[p["lat"], p["lon"], origin_alt_m] for p in geom_pts], dtype=np.float64)
        enu = wgs84_to_enu(wgs, frame)[:, :2]
        area, ccw = _polygon_area_and_orient_ccw(enu)
        if area < min_area_m2 or len(ccw) < 3:
            continue
        tags = elem.get("tags", {})
        h_m, h_src = _parse_height(tags, default_height_m=default_height_m)
        buildings.append(
            UrbanPolygonBuilding(
                osm_id=str(elem.get("id", "")),
                name=str(tags.get("name", f"bldg_{elem.get('id', '')}")),
                footprint_enu=[[round(float(x), 3), round(float(y), 3)] for x, y in ccw],
                height_m=round(h_m, 2),
                height_source=h_src,
                area_m2=round(area, 2),
                building_type=str(tags.get("building", "yes")),
            )
        )
    return frame, buildings


def export_polygon_buildings_stl(
    buildings: list[UrbanPolygonBuilding],
    out_path: str | Path,
    solid_name: str = "urban_district",
) -> Path:
    """Export CCW extruded polygon buildings as outward-normal ASCII STL."""
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"solid {solid_name}"]

    def add_tri(v0, v1, v2) -> None:
        a = np.asarray(v1) - np.asarray(v0)
        b = np.asarray(v2) - np.asarray(v0)
        n = np.cross(a, b)
        nm = float(np.linalg.norm(n))
        if nm <= 1e-12:
            return
        n = n / nm
        lines.append(f"  facet normal {n[0]:.6e} {n[1]:.6e} {n[2]:.6e}")
        lines.append("    outer loop")
        for v in (v0, v1, v2):
            lines.append(f"      vertex {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}")
        lines.append("    endloop")
        lines.append("  endfacet")

    for b in buildings:
        pts = np.asarray(b.footprint_enu, dtype=np.float64)
        _, ccw = _polygon_area_and_orient_ccw(pts)
        h = b.height_m
        tris = _ear_clip_triangulate(ccw)
        # Roof (+z) & floor (-z)
        for i0, i1, i2 in tris:
            add_tri((ccw[i0, 0], ccw[i0, 1], h), (ccw[i1, 0], ccw[i1, 1], h), (ccw[i2, 0], ccw[i2, 1], h))
            add_tri((ccw[i0, 0], ccw[i0, 1], 0.0), (ccw[i2, 0], ccw[i2, 1], 0.0), (ccw[i1, 0], ccw[i1, 1], 0.0))
        # Side walls (outward normals)
        m = len(ccw)
        for i in range(m):
            j = (i + 1) % m
            p0, p1 = ccw[i], ccw[j]
            add_tri((p0[0], p0[1], 0.0), (p1[0], p1[1], 0.0), (p1[0], p1[1], h))
            add_tri((p0[0], p0[1], 0.0), (p1[0], p1[1], h), (p0[0], p0[1], h))

    lines.append(f"endsolid {solid_name}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def load_buildings_metadata(meta_path: str | Path) -> tuple[CoordinateFrame, list[UrbanPolygonBuilding]]:
    """Load saved urban district geometry metadata JSON (offline reproducible)."""
    raw = json.loads(Path(meta_path).read_text(encoding="utf-8"))
    frame = CoordinateFrame(**raw["frame"])
    bldgs = [UrbanPolygonBuilding(**b) for b in raw["buildings"]]
    return frame, bldgs
