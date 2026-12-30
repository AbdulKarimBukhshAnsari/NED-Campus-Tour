# Building models

Blender scripts that make every model in `web/public/models/`. Original geometry, plain colours, no image files.
Needs Blender 5.3 (set `BLENDER=/path/to/blender` if it is not in the default macOS place).

`run.sh` starts one Blender at a time and waits for `.lock/blender` if another one is running.

    blender/run.sh blender/departments/build.py --all                      # all but the landmarks
    blender/run.sh blender/departments/build.py --only cis-labs,building-04
    blender/run.sh blender/landmarks/build.py [library,mosque]             # the five landmarks
    blender/run.sh blender/landmarks/gates.py [gate-main]
    blender/run.sh blender/lib/preview.py --ids cis-labs --view front      # front, back, top or door
    blender/run.sh blender/lib/preview.py --eye "gate:240,-329,1.7:228,-301,3.4"   # name:from:to[:lens]
    blender/run.sh blender/lib/preview.py --overview --around cis-labs --reach 150

Previews are saved in `.tmp/`, which git ignores. Rebuild with `--all` after `data/layout.json` changes:
it names the models of buildings that left the layout, but never deletes a file. A model is exported to `.tmp/` and moved when complete.

## Where the look comes from
`research/looks.json` gives colours, storeys and features of the filmed buildings. Storeys marked confirmed or likely
replace those in the layout. `departments/looks.json` and `landmarks/looks.json` say for each model whether it is `seen`
(with evidence IDs) or `typical` (nobody has filmed it, so it gets the construction that is common on this campus). `STATUS.md` lists the state of every building.
After new evidence, compare the building with its entry, rebuild it, look at an eye-level preview and update `STATUS.md`.

## Files
- `lib/geom.py`: footprint maths (offset, corner margins, nearest edge).
- `lib/materials.py`: the palette. `Builder.colours` replaces colours for one building.
- `lib/builder.py`: `Builder` (walls with recessed openings, boxes, rings, prisms) and `Wall`.
- `lib/house.py`: `House`, a Builder with windows, grilles, doors, sills, hoods, pipes, AC units, vaults, stairs, tanks and solar panels.
- `lib/facade.py`: walls full of windows, flat roofs and what stands on them.
- `lib/parts.py`: steps, shades, box surrounds, roofs, stair heads.
- `lib/campus.py`: layout loading, clearance checks, GLB export and file statistics.
- `lib/garden.py`: outdoor objects for the environment to reuse: the I heart NED sign, the DMS garden, cafeteria tables and pots. No building model uses it.
- `landmarks/detail.py`: pieces for the landmarks: raised letters, panel joints, bronze windows with mesh, glass fronts, trays, shrubs, pots and beds.
- `departments/block.py`: one building in the making, with entrances, open corridors and the outer shell.
- `departments/specs.py`: settings for filmed buildings with ordinary shapes. `specials.py`: buildings with a shape of their own.
- `departments/filmed.py`: more filmed buildings with a shape of their own, one function each.
- `departments/vlogs.py`: buildings identified by the newer vlogs (`research/vlogs/`), with their colours.
- `departments/wings.py`: the Electronic, Textile, Petroleum and Environmental groups and the last buildings from `research/vlogs/departments.json`.
- `departments/closer.py`: buildings redone from the closer views in `research/vlogs/north2.json` and `south2.json`.
- `departments/names.py`: raised letters for names that were read in a video (strokes from `landmarks/detail.py`). The app must not draw those names again.
- `departments/labs.py`: the civil laboratories, survey-lab and csit-labs; merged after `feedback.py`.
- `departments/joined.py`: wings that belong to one block: shared walls without windows, roofs without a parapet between them, bridges over gaps.
- `departments/typical.py`: buildings nobody has filmed, in ten kinds of construction seen elsewhere on campus. Neighbours never share a kind if another one fits.

## Conventions
- X east, Y north, Z up, in metres and campus coordinates (`docs/DATA.md`). The object is named after its ID.
- Wall coordinates: `s` along the wall (to the right when seen from outside), `d` outward, `z` up. Faces are counter-clockwise seen from outside.
- Material names start with the surface: `plaster-`, `concrete-`, `glass-`, `metal-`, `wood-`, `brick-`, `tile-`, `paint-`, `roof-`, `paving-`, `leaf-`.
  The app chooses its weathered surfaces from these names (`kindOf` in `web/src/engine/surfaces.ts`).
- Window bars stand where the app's glass shader draws its frames: a post every 1.15 m and a rail at 68 % of the height.
- No letters or logos: the app draws names. Only landmarks and gates carry raised letters, and only words that were read in a video (`signs` in `landmarks/looks.json`).
- Random details use a fixed seed per ID, so rebuilds give the same result.
- Budgets in triangles: 30,000 for landmarks and gates, 12,000 for filmed buildings, 4,000 for others, and 20 MB for all files.
  `departments/build.py` first leaves out small parts, then widens the bays, until a building fits.
- Models use no texture or mesh decoder. Normals are 8-bit and positions 16-bit on one grid per building
  (`KHR_mesh_quantization`), which three.js reads itself.
