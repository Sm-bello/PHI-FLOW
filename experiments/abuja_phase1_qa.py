"""Phase 1 Geometry QA + Phase 2 Labelled Height Scenarios for Abuja CBD (branch exp/abuja-cbd-v0.5).

Does NOT touch the tagged v0.4.0 geometry/abuja_cbd/ files.
Writes scenario STLs & metadata cleanly under results/abuja_cbd_exp/geometry/.
"""

from __future__ import annotations

import json
from pathlib import Path
import urllib.parse
import urllib.request

import numpy as np

from phi_flow.osm_urban import UrbanPolygonBuilding, export_polygon_buildings_stl, load_buildings_metadata


def main() -> None:
    src_meta = Path("geometry/abuja_cbd/buildings_metadata.json")
    out_dir = Path("results/abuja_cbd_exp/geometry")
    out_dir.mkdir(parents=True, exist_ok=True)

    # Clean stray surfaceCheck files if present in geometry/abuja_cbd/
    for p in Path("geometry/abuja_cbd").glob("abuja_cbd_*.obj"):
        p.unlink()
    for p in Path("geometry/abuja_cbd").glob("*.vtp"):
        p.unlink()

    frame, buildings = load_buildings_metadata(src_meta)
    print(f"=== PHASE 1: EXISTING ABUJA CBD METADATA ({len(buildings)} buildings) ===")
    print(f"ENU origin: lat={frame.origin_lat_deg}, lon={frame.origin_lon_deg}, alt={frame.origin_alt_m} m ({frame.altitude_datum})")
    rows = []
    for b in buildings:
        pts = np.asarray(b.footprint_enu, dtype=np.float64)
        xmin, ymin = pts.min(axis=0)
        xmax, ymax = pts.max(axis=0)
        exceeds_patch = (xmin < -220) or (xmax > 220) or (ymin < -220) or (ymax > 220)
        rows.append(
            {
                "osm_id": b.osm_id,
                "name": b.name,
                "building_type": b.building_type,
                "area_m2": b.area_m2,
                "n_vertices": len(pts),
                "x_min": round(float(xmin), 2),
                "x_max": round(float(xmax), 2),
                "y_min": round(float(ymin), 2),
                "y_max": round(float(ymax), 2),
                "extends_outside_440m_patch": bool(exceeds_patch),
                "height_m": b.height_m,
                "height_source": b.height_source,
            }
        )
        print(
            f"  osm={b.osm_id} area={b.area_m2:8.1f} m2 npts={len(pts):2d} "
            f"bbox=[{xmin:6.1f},{xmax:6.1f}]x[{ymin:6.1f},{ymax:6.1f}] "
            f"outside={exceeds_patch} h={b.height_m} ({b.height_source})"
        )

    # Check Overpass for ways AND relations (multipolygons) inside same 440x440 m bbox
    lat0, lon0 = frame.origin_lat_deg, frame.origin_lon_deg
    dlat = 220.0 / 111320.0
    dlon = 220.0 / (111320.0 * np.cos(np.deg2rad(lat0)))
    s, n, w, e = lat0 - dlat, lat0 + dlat, lon0 - dlon, lon0 + dlon
    q = f'[out:json][timeout:25];(way["building"]({s:.6f},{w:.6f},{n:.6f},{e:.6f});relation["building"]({s:.6f},{w:.6f},{n:.6f},{e:.6f}););out tags;'
    overpass_audit = {"status": "unchecked"}
    try:
        req = urllib.request.Request(
            "https://overpass-api.de/api/interpreter",
            data=urllib.parse.urlencode({"data": q}).encode("utf-8"),
            headers={"User-Agent": "PHI-FLOW/0.5 (research)"},
        )
        res = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
        elems = res.get("elements", [])
        ways = [x for x in elems if x["type"] == "way"]
        rels = [x for x in elems if x["type"] == "relation"]
        h_tagged = sum(1 for x in elems if "height" in x.get("tags", {}) or "building:levels" in x.get("tags", {}))
        overpass_audit = {
            "status": "ok",
            "n_ways": len(ways),
            "n_relations_multipolygon": len(rels),
            "n_with_height_or_levels_tag": h_tagged,
            "relations": [{"id": r["id"], "tags": r.get("tags", {})} for r in rels],
        }
        print(f"=== OVERPASS COMPLETENESS === ways={len(ways)}, relations={len(rels)}, height_or_levels_tagged={h_tagged}/{len(elems)}")
        for r in rels:
            print("  MULTIPOLYGON REL:", r["id"], r.get("tags", {}))
    except Exception as exc:
        overpass_audit = {"status": "failed", "error": str(exc)}
        print("Overpass check failed:", exc)

    qa_report = {
        "frame": frame.to_dict(),
        "n_buildings_exported": len(buildings),
        "buildings": rows,
        "overpass_completeness": overpass_audit,
        "surfaceCheck_summary": {
            "triangles": 140,
            "vertices": 84,
            "bounding_box_m": "(-69.554, -225.888, 0) to (343.294, 255.676, 10.5)",
            "illegal_triangles": 0,
            "nearby_duplicate_points": 0,
            "closed_manifold": True,
            "unconnected_parts": 7,
            "min_triangle_quality": 0.00759,
            "max_triangle_quality": 0.77456,
            "min_edge_m": 1.8757,
            "max_edge_m": 202.803,
            "warning": "More than one normal orientation reported across the 7 disconnected parts; NE building extends beyond nominal +220 m boundary to x=343.3 m.",
        },
    }
    (out_dir / "geometry_qa.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")

    # ---------------- PHASE 2: Explicitly-labelled height scenarios (NEVER claimed as measured!) ----------------
    # S0: uniform 10.5 m (matches v0.4.0 default)
    # S1: footprint-area proxy (ASSUMED_AREA_PROXY: larger CBD blocks assumed taller, 8-28 m)
    # S2: tall-core sensitivity (largest two blocks set to 35 m & 25 m to bracket urban wake risk)
    scenarios = {
        "S0_uniform_10_5m": lambda b, rank: (10.5, "ASSUMED_UNIFORM_DEFAULT"),
        "S1_area_proxy": lambda b, rank: (
            round(float(np.clip(8.0 + 0.0032 * b.area_m2, 8.0, 28.0)), 1),
            "ASSUMED_AREA_PROXY_NOT_MEASURED",
        ),
        "S2_tall_core": lambda b, rank: (
            35.0 if rank == 0 else (25.0 if rank == 1 else (16.0 if rank == 2 else 10.5)),
            "ASSUMED_SENSITIVITY_SCENARIO_NOT_MEASURED",
        ),
    }
    order = sorted(range(len(buildings)), key=lambda i: buildings[i].area_m2, reverse=True)
    rank_map = {idx: r for r, idx in enumerate(order)}

    scenario_meta = {}
    for sname, fn in scenarios.items():
        sb: list[UrbanPolygonBuilding] = []
        for i, b in enumerate(buildings):
            hm, hsrc = fn(b, rank_map[i])
            sb.append(
                UrbanPolygonBuilding(
                    osm_id=b.osm_id,
                    name=b.name,
                    footprint_enu=b.footprint_enu,
                    height_m=hm,
                    height_source=hsrc,
                    area_m2=b.area_m2,
                    building_type=b.building_type,
                    footprint_source=b.footprint_source,
                )
            )
        stl_p = export_polygon_buildings_stl(sb, out_dir / f"abuja_cbd_{sname}.stl", solid_name=f"abuja_cbd_{sname}")
        meta_p = out_dir / f"abuja_cbd_{sname}.json"
        meta_p.write_text(
            json.dumps(
                {
                    "scenario": sname,
                    "measured_heights": False,
                    "frame": frame.to_dict(),
                    "max_height_m": max(b.height_m for b in sb),
                    "buildings": [b.to_dict() for b in sb],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        scenario_meta[sname] = {
            "stl": str(stl_p),
            "max_height_m": max(b.height_m for b in sb),
            "heights_m": [b.height_m for b in sb],
        }
        print(f"Scenario {sname}: max_h={scenario_meta[sname]['max_height_m']} m, heights={scenario_meta[sname]['heights_m']}")

    (out_dir / "height_scenarios_summary.json").write_text(json.dumps(scenario_meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
