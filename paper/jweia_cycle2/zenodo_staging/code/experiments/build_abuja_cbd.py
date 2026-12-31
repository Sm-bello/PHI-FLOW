"""Build PHI-FLOW's first real-city urban geometry: Abuja Central Business District (300x300 m).

Source: OpenStreetMap (Overpass API, ODbL 1.0).
Exports:
  - geometry/abuja_cbd/buildings_metadata.json (ENU polygons + height-source provenance)
  - geometry/abuja_cbd/abuja_cbd.stl           (watertight extruded triangles for OpenFOAM)
  - geometry/abuja_cbd/abuja_cbd_preview.png   (plan view coloured by height provenance)
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib.patches import Polygon
import matplotlib.pyplot as plt

from phi_flow.osm_urban import export_polygon_buildings_stl, fetch_osm_buildings_enu


def main() -> None:
    out_dir = Path("geometry/abuja_cbd")
    out_dir.mkdir(parents=True, exist_ok=True)

    # Abuja Central Business District (dense ministries / commercial core, 500x500 m search clipped cleanly)
    frame, buildings = fetch_osm_buildings_enu(
        origin_lat_deg=9.0550,
        origin_lon_deg=7.4900,
        origin_alt_m=476.0,
        half_size_m=220.0,
        min_area_m2=25.0,
        default_height_m=10.5,
        district_name="abuja_cbd",
    )
    if not buildings:
        raise RuntimeError("No buildings returned for Abuja CBD bounding box.")

    src_counts: dict[str, int] = {}
    for b in buildings:
        src_counts[b.height_source] = src_counts.get(b.height_source, 0) + 1

    meta = {
        "district": "abuja_cbd",
        "city": "Abuja, Nigeria",
        "footprint_source": "OpenStreetMap Overpass API (ODbL 1.0)",
        "surveyed_cad": False,
        "patch_size_m": "440 x 440",
        "n_buildings": len(buildings),
        "height_source_counts": src_counts,
        "frame": frame.to_dict(),
        "buildings": [b.to_dict() for b in buildings],
    }
    meta_path = out_dir / "buildings_metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    stl_path = export_polygon_buildings_stl(buildings, out_dir / "abuja_cbd.stl", solid_name="abuja_cbd")

    # Preview plot coloured by height provenance
    colors = {
        "osm_height_tag": "#16a34a",
        "osm_levels_x_3.5m": "#0284c7",
        "imputed_default": "#f59e0b",
    }
    fig, ax = plt.subplots(figsize=(7.2, 7.0), constrained_layout=True)
    for b in buildings:
        poly = Polygon(b.footprint_enu, closed=True, facecolor=colors.get(b.height_source, "#94a3b8"), edgecolor="#0f172a", lw=0.7, alpha=0.82)
        ax.add_patch(poly)
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=colors[k], label=f"{k} (n={src_counts.get(k, 0)})")
        for k in ("osm_height_tag", "osm_levels_x_3.5m", "imputed_default")
    ]
    ax.set_xlim(-230, 230)
    ax.set_ylim(-230, 230)
    ax.set_aspect("equal")
    ax.set_xlabel("East ENU (m)")
    ax.set_ylabel("North ENU (m)")
    ax.set_title(f"PHI-FLOW: Abuja CBD (440×440 m, {len(buildings)} buildings)\nOrigin: {frame.origin_lat_deg}°N, {frame.origin_lon_deg}°E — OSM (ODbL 1.0, NOT surveyed CAD)")
    ax.grid(alpha=0.25)
    ax.legend(handles=handles, fontsize=8, loc="upper right")
    fig.savefig(out_dir / "abuja_cbd_preview.png", dpi=150)
    plt.close(fig)

    print(f"Abuja CBD exported: {len(buildings)} buildings | height sources={src_counts}")
    print(f"STL:  {stl_path} ({stl_path.stat().st_size:,} bytes)")
    print(f"Meta: {meta_path}")


if __name__ == "__main__":
    main()
