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
- 29 December: layout corrected from about 125 more videos and an independent check (`research/check.md`); 25 department buildings, both filmed gates and the Mechanical entrance rebuilt
- Walking and riding no longer stick: light touches cost little speed, one can always walk away from others, uneven frames are smoothed
- Cleaner walls, leafy clipped shrubs, softer lamps
## In progress (29 December): paused by the usage limit, unreviewed edits in the working tree
- Ground (`web/src/engine/world.ts`): sand where people park, concrete parking street; the agent's draft was in its own copy, not in the working tree
- `blender/environment`: bigger, denser trees (only started)
- `blender/departments`: fronts named in part 3 of `research/check.md` (only started)
## Next
1. Read `git diff`, keep what is sound, and finish the parts above, one Blender at a time
2. Findings E1 to E6 and the place table in part 3 of `research/check.md`; lawns, gardens and avenues stay green
3. Textile door in the left recess (`VIDEO_DOORS`), low cream building near (182, -258) if its size can be seen
4. Let the player step a few metres outside the gates, so that their outer faces can be seen
5. `python3 -I data/check_layout.py`, `/usr/bin/python3 blender/environment/check.py`, type check and all tests on a frozen copy, then small commits, push, refresh `.tmp/live`
6. Update `docs/ACCURACY.md` and `docs/MORNING-REPORT.md`
## Direction from the owner
- Photorealistic, true to the real NED, including small details. Not cartoon-like.
- YouTube only through Claude in Chrome, only to watch, always muted.
## Blocked
- youtube.com and campus.mohdabd.dev in the built-in browser. Do not work around this.
## Known problems
- The exact place of the north-west gate is not known
- Lecture halls J1 to J4 have no known building; Physics and Software are likely, not confirmed
- The mosque's two-part block may be on the wrong side
- On battery and overloaded, the Mac slows everything; keep one Blender and one test browser at a time
