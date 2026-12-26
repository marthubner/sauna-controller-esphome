# src/model – 3D models (trimesh + manifold3d)

Parametric Python; edit the values at the top of a script and re-run it from the project root.
Coordinates: X width (0 = left edge of the old backplate, seen from the front), Y height (0 = bottom edge),
Z distance from the wall. M = measured · D = datasheet · P = from photo · A = assumption.

| Script | Writes |
|---|---|
| `common/backplate.py`, `common/backplate_drawing.py` | old backplate + internals, check drawing → `src/out/` |
| `common/displays.py` | shared display data and placement (imported only) |
| `7inch/cover_7.py` | `case/cover-7.stl`, `sensor-cassette.stl`, `screw-sleeve.stl` |
| `7inch/brackets_7.py` | `case/` trays M / A / B / ZMPT, CT holders L1–L3, washers; spacer checks. Boards come from `src/hardware/boards.py` |
| `7inch/drawing_7.py` | layout drawings → `src/out/` |
| `7inch/drill_template_7.py` | `hardware/drill-template-7.pdf` (print at 100 %) |
| `audit_print.py` | FDM check of every STL in `case/` (solid, one body, bed contact, overhangs, thin walls) |

Printing: trays and holders lie flat (plate side on the bed), no supports. Cover: front face on the bed.
`screw-sleeve.stl` stands on its flange.
