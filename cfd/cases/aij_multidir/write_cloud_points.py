"""Write OpenFOAM cloudPoints list for a regular 3D ENU grid around the isolated building."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    out_path = Path(sys.argv[1])
    # 23 x 23 x 12 = 6,348 regular ENU points covering [-44, 44] x [-44, 44] x [1, 45] m
    xs = [-44.0 + 4.0 * i for i in range(23)]
    ys = [-44.0 + 4.0 * j for j in range(23)]
    zs = [1.0 + 4.0 * k for k in range(12)]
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
