# Progress
## Done
- Plan, data formats, concept, features and acceptance checks
- Layout: 135 buildings from open data (`data/check_layout.py` passes)
- 79 places and 15 student tasks
- Web engine: walking, running, bike, camera, collisions, routes, signs; 16 tests pass
## In progress
- Department buildings in Blender (`blender/departments/`)
- Map, search, place card, first-day route (`web/src/map/`)
- Landmarks, gates, environment, bike (`blender/landmarks/`, `blender/environment/`)
## Next
- Rebuild the app after new models arrive (the model list is fixed at build time)
- Wave 4: full test pass from docs/FEATURES.md, performance, accuracy report, fixes, docs/MORNING-REPORT.md
## Blocked, needs the owner
- youtube.com and campus.mohdabd.dev are blocked by the built-in browser's site permissions. Do not work around this.
## Known problems
- Looks of most buildings are assumed; 53 buildings have no confirmed name
- Auditorium, Electrical and Mechanical positions are approximate
- J1 to J4 and several departments have no confirmed location
- FPS measured at 30 in Low Power Mode, which may cap it
