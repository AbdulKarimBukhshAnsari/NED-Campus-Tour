# Building models

Blender scripts that make every model in `web/public/models/`. Original geometry, plain colours, no image files.
Needs Blender 5.3 (set `BLENDER=/path/to/blender` if it is not in the default macOS place).

`run.sh` starts one Blender at a time and waits for `.lock/blender` if another one is running.

    blender/run.sh blender/departments/build.py --all                      # all but the landmarks, about 15 s
    blender/run.sh blender/departments/build.py --only cis-labs,chemical
    blender/run.sh blender/lib/preview.py --ids cis-labs --view front      # front, back, top or door
    blender/run.sh blender/lib/preview.py --overview --around cis-labs --reach 150

Previews are saved in `.tmp/`, which git ignores. Rebuild with `--all` after `data/layout.json` changes:
it also deletes the models of buildings that left the layout.

## Files
- `lib/geom.py`: footprint maths (offset, corner margins, nearest edge).
- `lib/materials.py`: the shared colour palette.
- `lib/builder.py`: `Builder` (walls with recessed openings, boxes, rings, prisms) and `Wall`.
- `lib/parts.py`: doors, steps, canopies, galleries, fins, shades, screens, roofs, tanks, stair heads.
- `lib/campus.py`: layout loading, clearance checks, GLB export and file statistics.
- `departments/build.py`: facade styles and one builder per kind of building.
- `departments/looks.json`: whether each look is `sourced` (`research/buildings.md`) or `assumed`.

## Conventions
- X east, Y north, Z up, in metres and campus coordinates (`docs/DATA.md`). The object is named after its ID.
- Wall coordinates: `s` along the wall, `d` outward, `z` up. Faces are counter-clockwise seen from outside.
- Styles and colours use a fixed seed per ID, so rebuilds give the same result.
- Budgets: 6,000 triangles for a department, 1,500 for an unidentified building. Bays widen until it fits.
- Models use no texture or mesh decoder. Normals are 8-bit (`KHR_mesh_quantization`), which three.js reads itself.
