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
- 30 December: big full trees, parked cars, concrete parking street, sandy yards, both filmed gates can be walked out of; fronts and labs named in part 3 of `research/check.md`; Civil walk with steps, CSIT name wall, SFC court and stairs, G.C.R canteen; the auditorium front, fountain and steps are solid and stairs can be climbed (`web/src/engine/floors.ts`); all six places to eat are marked on the map
- A visitor between a person and a bench no longer gets held (`web/tests/steps.spec.ts`), and collision checks cost less
- Riding: quicker start, kerbs and people cost little speed; the picture gets lighter within about a second when frames are slow (`quality.ts`)
- Main avenue: no corner shading and slightly less sharp there only (`web/src/engine/avenue.ts`). That pass cost a fifth of each frame; lighter trees and simpler shadows gained nothing
- North-west lane: 414 m between two walls to the gate on Abul Hasan Isphahani Road, which can be ridden out of (`blender/environment/lane.py`)
- All 78 tests, the layout check and the placement check passed on 30 December
## Next
1. Main avenue: 53 to 56 FPS at 1440 x 790 on a double-density screen in Low Power Mode, with a few late frames. Measure again on mains power
2. More video research: NED LAB, the wording on the blue lab signs, which old hostel was J1, J2, J3 and J4
3. Polymer entrance: a tight fit by bike
4. Low cream building near (182, -258) if its size can be seen
## Direction from the owner
- Photorealistic, true to the real NED, including small details. Not cartoon-like.
- YouTube only through Claude in Chrome, only to watch, always muted.
## Blocked
- youtube.com and campus.mohdabd.dev in the built-in browser. Do not work around this.
## Known problems
- The north-west gate model stands at the campus end of its lane; the real gate is about 414 m farther out
- J1 to J4 were hostels, now departments; which is which is not known. Physics and Software are likely, not confirmed
- The mosque's two-part block may be on the wrong side, and its heights are by eye
- The G.C.R canteen's door, the timber shelter's place and the plain lab signs are assumed
- On battery and overloaded, the Mac slows everything; keep one Blender and one test browser at a time
