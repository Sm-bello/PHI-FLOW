"""Parametric urban geometry generation, signed distance fields, and watertight STL export."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from phi_flow.contracts import CoordinateFrame


@dataclass(frozen=True)
class BuildingBox:
    """Axis-aligned rectangular prism building in local ENU meters (grounded at z=0)."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float
    height: float
    name: str = "building"

    def __post_init__(self) -> None:
        if self.x_max <= self.x_min or self.y_max <= self.y_min or self.height <= 0.0:
            raise ValueError(f"Invalid BuildingBox dimensions: {self}")

    @property
    def center_xy(self) -> tuple[float, float]:
        return (0.5 * (self.x_min + self.x_max), 0.5 * (self.y_min + self.y_max))

    @property
    def width_x(self) -> float:
        return self.x_max - self.x_min

    @property
    def width_y(self) -> float:
        return self.y_max - self.y_min


@dataclass
class UrbanGeometry:
    """Parametric collection of urban buildings inside an ENU bounding box."""

    name: str
    buildings: list[BuildingBox]
    domain_bounds: tuple[float, float, float, float, float, float]  # xmin,xmax,ymin,ymax,zmin,zmax
    frame: CoordinateFrame = field(default_factory=CoordinateFrame)

    @property
    def max_height(self) -> float:
        return max((b.height for b in self.buildings), default=0.0)

    def make_grid(self, nx: int = 36, ny: int = 24, nz: int = 16) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        x0, x1, y0, y1, z0, z1 = self.domain_bounds
        return (
            np.linspace(x0, x1, nx, dtype=np.float64),
            np.linspace(y0, y1, ny, dtype=np.float64),
            np.linspace(z0, z1, nz, dtype=np.float64),
        )

    def compute_sdf(self, x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Compute exact signed distance field (m): <0 inside building, >0 in fluid."""
        xx, yy, zz = np.meshgrid(x, y, z, indexing="ij")
        sdf = np.full(xx.shape, np.inf, dtype=np.float64)
        for b in self.buildings:
            cx, cy = b.center_xy
            cz = 0.5 * b.height
            hx, hy, hz = 0.5 * b.width_x, 0.5 * b.width_y, 0.5 * b.height
            qx = np.abs(xx - cx) - hx
            qy = np.abs(yy - cy) - hy
            qz = np.abs(zz - cz) - hz
            outside = np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2 + np.maximum(qz, 0.0) ** 2)
            inside = np.minimum(np.maximum(np.maximum(qx, qy), qz), 0.0)
            sdf_b = outside + inside
            sdf = np.minimum(sdf, sdf_b)
        return sdf

    def solid_mask(self, x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Boolean mask that is True inside or on the boundary of any solid building."""
        return self.compute_sdf(x, y, z) <= 0.0

    def export_stl(self, path: str | Path) -> Path:
        """Export all buildings as clean outward-oriented ASCII STL triangles for OpenFOAM."""
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        lines: list[str] = [f"solid {self.name}"]

        def _add_tri(v0: tuple[float, float, float], v1: tuple[float, float, float], v2: tuple[float, float, float]) -> None:
            a = np.array(v1) - np.array(v0)
            b = np.array(v2) - np.array(v0)
            n = np.cross(a, b)
            norm = np.linalg.norm(n)
            if norm > 0:
                n = n / norm
            lines.append(f"  facet normal {n[0]:.6e} {n[1]:.6e} {n[2]:.6e}")
            lines.append("    outer loop")
            for v in (v0, v1, v2):
                lines.append(f"      vertex {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}")
            lines.append("    endloop")
            lines.append("  endfacet")

        def _add_quad(
            v0: tuple[float, float, float],
            v1: tuple[float, float, float],
            v2: tuple[float, float, float],
            v3: tuple[float, float, float],
        ) -> None:
            _add_tri(v0, v1, v2)
            _add_tri(v0, v2, v3)

        for b in self.buildings:
            x0, x1, y0, y1, z0, z1 = b.x_min, b.x_max, b.y_min, b.y_max, 0.0, b.height
            # Outward normals for a closed manifold box
            _add_quad((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))  # bottom (-z)
            _add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))  # top (+z)
            _add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))  # south (-y)
            _add_quad((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0))  # north (+y)
            _add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))  # west (-x)
            _add_quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))  # east (+x)

        lines.append(f"endsolid {self.name}")
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return out_path


def make_isolated_building(height_m: float = 20.0, width_m: float = 10.0) -> UrbanGeometry:
    """Canonical AIJ Case A-style 1:1:2 isolated prism inside a compact local domain."""
    half = 0.5 * width_m
    b = BuildingBox(
        x_min=-half,
        x_max=half,
        y_min=-half,
        y_max=half,
        height=height_m,
        name="aij_prism",
    )
    return UrbanGeometry(
        name="isolated_building_1_1_2",
        buildings=[b],
        domain_bounds=(-40.0, 90.0, -45.0, 45.0, 1.0, 45.0),
        frame=CoordinateFrame(name="isolated_building_enu", altitude_datum="AGL"),
    )


def make_urban_canyon(
    height_m: float = 20.0,
    width_m: float = 10.0,
    canyon_gap_m: float = 20.0,
    length_m: float = 50.0,
) -> UrbanGeometry:
    """Two parallel buildings forming a street canyon (default H/W = 1.0 skimming regime)."""
    hy = 0.5 * length_m
    upwind = BuildingBox(-canyon_gap_m * 0.5 - width_m, -canyon_gap_m * 0.5, -hy, hy, height_m, "upwind_block")
    downwind = BuildingBox(canyon_gap_m * 0.5, canyon_gap_m * 0.5 + width_m, -hy, hy, height_m, "downwind_block")
    return UrbanGeometry(
        name=f"urban_canyon_hw_{height_m / canyon_gap_m:.2f}",
        buildings=[upwind, downwind],
        domain_bounds=(-55.0, 85.0, -50.0, 50.0, 1.0, 45.0),
        frame=CoordinateFrame(name="urban_canyon_enu", altitude_datum="AGL"),
    )


def make_building_cluster() -> UrbanGeometry:
    """High-rise tower surrounded by lower flanking structures (Campaign C)."""
    buildings = [
        BuildingBox(-8.0, 8.0, -8.0, 8.0, 32.0, "high_rise_core"),
        BuildingBox(-32.0, -18.0, -18.0, 2.0, 14.0, "west_low"),
        BuildingBox(18.0, 32.0, 4.0, 22.0, 12.0, "east_low"),
        BuildingBox(16.0, 28.0, -24.0, -10.0, 18.0, "se_mid"),
    ]
    return UrbanGeometry(
        name="highrise_cluster",
        buildings=buildings,
        domain_bounds=(-60.0, 90.0, -50.0, 50.0, 1.0, 52.0),
        frame=CoordinateFrame(name="highrise_cluster_enu", altitude_datum="AGL"),
    )
