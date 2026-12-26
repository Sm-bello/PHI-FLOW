"""Write OpenFOAM cloudPoints list for a regular 3D ENU grid over Abuja CBD (S1_area_proxy)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np


def main() -> None:
    out_path = Path(sys.argv[1])
    # 25 x 25 x 12 = 7,500 regular ENU points covering [-110, 370] x [-250, 290] x [2, 57] m
    xs = np.linspace(-110.0, 370.0, 25)
    ys = np.linspace(-250.0, 290.0, 25)
    zs = np.linspace(2.0, 57.0, 12)
    lines = ["points", "("]
    for x in xs:
        for y in ys:
            for z in zs:
                lines.append(f"    ({x:.3f} {y:.3f} {z:.3f})")
    lines.append(");")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(xs)*len(ys)*len(zs)} points to {out_path}")


if __name__ == "__main__":
    main()
