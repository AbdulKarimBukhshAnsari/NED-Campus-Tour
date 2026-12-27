# Progress
## Done
- Layout, places, tasks, map, search, place cards, first-day route, phone version
- Realistic sky and light, weathered surfaces, people, buses, birds
- Video study of 11 key videos and samples of others: `research/video-notes.md`, `looks.json`, `details.json`, `locations.md`
- All filmed buildings rebuilt from footage; unseen ones have a typical campus style
- Trees, props, wires, boundary wall; the placement check passes
- F key interactions, visited places, brickwork, exterior label on cards
- Main buildings compared with the video notes in the running app
- Full test run, accuracy report (`docs/ACCURACY.md`) and `docs/MORNING-REPORT.md`
- Walking-vlog study of all four areas: `research/vlogs/*.json` and `.md`
- Solid people, cats, buses, trees and objects (`web/src/engine/props.ts`)
## In progress (27 December, morning): one batch that belongs together, not committed yet
Layout, places, ground, building models and environment must be committed together, or buildings and map will not match.
- `data/`: final layout with 139 buildings, all checks pass; 24 map tests pass
- Ground (`surfaces.ts`, `textures.ts`, `world.ts`): plaza, track, courts, roundabout, kerbs; engine and life tests pass
- `blender/departments`: department wings and last look corrections; state of every building in `blender/STATUS.md`
- `blender/environment`: fountain, NED letters, DMS garden, covered walks, car shade, courtyards, final placement
- `blender/landmarks`: close-up detail for the auditorium, gates, library and admin block
- Look of walls, light and sky in `web/src/engine` compared with footage
- New videos: `research/vlogs/south2.*` and `north2.*`
## Next
1. Check `git status` and the parts above; finish what is missing, one Blender at a time
2. `python3 -I data/check_layout.py`, `/usr/bin/python3 blender/environment/check.py`, type check, all test files
3. Screenshots of the plaza, library, departments and sports ground; measure the speed on a quiet Mac (before this batch: about 48 to 60 FPS)
4. Remove the models of places that are no longer buildings (list in `blender/STATUS.md`), then commit the batch in small steps and push
5. Refresh the running copy in `.tmp/live`, and update `docs/ACCURACY.md` and `docs/MORNING-REPORT.md`
6. Put the findings of `south2` and `north2` into the data and models
## Direction from the owner
- Photorealistic, true to the real NED, including small details. Not cartoon-like.
- YouTube only through Claude in Chrome, only to watch, always muted.
## Blocked
- youtube.com and campus.mohdabd.dev in the built-in browser. Do not work around this.
## Known problems
- Outside of the south gate and any road gate towards Karachi University not seen in any video yet
- Lecture halls J1 to J4 have no known building; Physics, Software and Economics are likely, not confirmed
- The mosque's two-part block may be on the wrong side
- On battery and overloaded, the Mac slows everything; keep one Blender and one test browser at a time
