# Progress
## Done
- Plan, data formats, concept, features and acceptance checks
- Layout: 135 buildings from open data (`data/check_layout.py` passes)
- 79 places and 15 student tasks
- Web engine: walking, running, bike, camera, collisions, routes, signs; 16 tests pass
- 130 department and service buildings, 5 landmarks, 3 gates and the bike, built with Blender scripts
- Map, search, place card, links, first-day route and phone version; 24 tests pass
## In progress
- Realistic sky and light, surfaces and people, trees
- Video study of the real buildings (`research/video-notes.md`, `looks.json`, `locations.md`)
## Next
- Rebuild building models with the real colours and shapes from `research/looks.json`
- Wave 4: full check against docs/FEATURES.md with all models, performance, accuracy report, fixes, docs/MORNING-REPORT.md
## Blocked, needs the owner
- youtube.com is blocked in the built-in browser. The owner connected Claude in Chrome and asked for YouTube research there, so use only that, and only to watch.
- campus.mohdabd.dev is still blocked. Do not work around it.
## Direction from the owner
- The first version looked too cartoon-like. The target is a photorealistic look with the real NED colours.
## Known problems
- Looks of most buildings are assumed; 53 buildings have no confirmed name
- Auditorium, Electrical and Mechanical positions are approximate
- J1 to J4 and several departments have no confirmed location
- FPS: about 58 while charging, 30 on battery in Low Power Mode (headless Chrome, 1280x720)
- No class codes in the data yet, so the class code finder only works in tests
- Student Affairs building (bus pass) is approximate
