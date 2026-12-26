# NED Campus Tour: overnight build plan

## Context
New NED students often know which office or class they need but not where it is. We will build a 3D NED **Main Campus** that runs in the browser: walk, ride a bike, search for a place and be shown the way. It is inspired by the COMSATS campus project, but all code and models will be our own.

**Result by morning:** a working app in `~/Downloads/NED-Campus-Tour`, pushed to `main` in small commits. City, LEJ and Thar campuses are out of scope tonight.

## Agents: 1 master + 13 workers
The master is this session. It assigns work, reviews each result, resolves conflicts, and is the **only one that commits and pushes**. Each worker owns its own files, so agents never overwrite each other.

| # | Agent | Job | Output |
|---|---|---|---|
| 0 | **Master** | Assign, review, merge, commit, push, track limits | `docs/PROGRESS.md` |
| 1 | **Product and concept** | Study the COMSATS campus and similar projects, define the problem, choose the features (details below) | `docs/CONCEPT.md`, `docs/FEATURES.md` |
| 2 | Video finder | Find and rank NED videos (about 80 found already) | `research/videos.json` |
| 3 | Video analyst | Watch the best videos; note buildings, signs, routes, timestamps | `research/video-notes.md` |
| 4 | Map and layout | OpenStreetMap roads, footprints, gates; estimate what is missing | `data/layout.json` |
| 5 | Web and photo research | Look, colours, floors and materials of each building | `research/buildings.md` |
| 6 | Departments and offices | NED website and handbook: departments, labs, offices, services | `data/places.json` |
| 7 | Blender toolkit | Check Blender; shared scripts for walls, windows, materials, export | `blender/lib/` |
| 8 | Landmark builder | Main gate, admin block, library, auditorium | `blender/landmarks/` |
| 9 | Department builder | Department blocks, lecture halls, cafeterias, mosque | `blender/departments/` |
| 10 | Environment builder | Ground, roads, trees, walls, lamps, benches, bike | `blender/environment/` |
| 11 | Web engine | Rendering, walking, running, bike, camera, collisions | `web/src/engine/` |
| 12 | Map and navigation | Map, search, click a building, route guidance, phone 2D map | `web/src/map/` |
| 13 | Tester | Automated tests, screenshots, speed, accuracy report | `web/tests/` |

**Running order.** Thirteen at once would exhaust 8 GB of memory and the Pro limit, so they run in waves of up to 3, with only **one Blender process** at a time:
1. **Concept and research:** 1, 2, 4, then 3, 5, 6
2. **Foundation:** 7 and 11, following the feature list from agent 1
3. **Build:** 8, 9, 10 (Blender runs take turns), with 12 alongside
4. **Check and fix:** 13 tests, then the owner of each problem fixes it. Agent 1 returns to check that the app really solves the problem

### Agent 1: Product and concept
It owns the question "does this solve the student's problem as a whole?"
- **Study how the COMSATS campus works:** open it in the browser and use it like a new student. Note how the map opens, how search and building clicks work, how the route is drawn, how the 2D map and 3D world stay in step, and what is confusing or slow. Learn the ideas only; do not copy its code, models or design.
- **Compare** 3 to 5 other campus maps or virtual tours, such as the NUS virtual campus.
- **Understand NED students:** use first-day vlogs, video comments and NED notices to list the places and tasks people struggle with, with sources.
- **Design the map concept:** one shared set of place IDs and paths for the 2D map, 3D world, search and routes, so they always agree.
- **Choose features:** rank each as must-have, unique or later, by usefulness and effort. At most 3 unique features tonight.
- **Write acceptance checks** that agent 13 tests, such as "a new student finds where to submit documents in under 30 seconds".

Unique ideas it will evaluate first: search by task, a guided first-day route, class code finder (for example J1 or MBQ1), shareable links to a place, and honest accuracy labels.

## How it is built
- **Shared contract first.** The master defines the formats before any building starts: units in metres, one campus origin, stable building IDs. `data/layout.json` and `data/places.json` drive Blender, the map and the tests.
- **Models:** Blender Python scripts, run without the window, export compressed `.glb` files. Everything can be rebuilt from scripts.
- **App:** Vite, TypeScript and Three.js with WebGPU, falling back to WebGL 2.
- **Controls:** WASD or arrows, mouse look, Shift to run, E for bike, M for map.
- **Navigation:** shortest path over a footpath graph, drawn as a line on the ground and on the map.
- **Unique features:** up to 3 chosen by agent 1. Default if research is inconclusive: search by task ("submit documents", "bus pass"), first-day route and class code finder.
- **Targets:** under 30 MB first load, about 30 FPS or better on this M2. Phones get the light 2D map.

## Accuracy rules
- Every building records its sources and a confidence: `confirmed`, `likely` or `approximate`. The app shows this.
- Never invent room numbers, office locations or timings. Unknown stays "not confirmed".
- Newer footage beats older footage.
- Videos and Google Maps photos are for **looking only**: no downloading of videos, no frames in the repo, no tracing from Google. Layout comes from OpenStreetMap and open data, with credit shown.
- Skip security details, hostel interiors and identifiable people.

## Priority if limits run short
1. Walkable campus with roads, main gate, admin block, library and simple blocks for the rest
2. Map, search and routes, plus the unique features chosen by agent 1
3. Detailed department buildings
4. Bike, trees, lighting and polish

The app works from step 1 onward, so there is something usable whenever work stops.

## Git
- Clone into `~/Downloads/NED-Campus-Tour`; push directly to `main`, as requested. Never force-push.
- One small commit per finished piece, only when the app still builds.
- The repo is public, so commits use the GitHub no-reply email, and each push is checked for secrets, personal data and copied media.
- Pushing code is the only publishing. No website deployment tonight.

## Working through the night
1. After every piece, update `docs/PROGRESS.md` with what is done, what is next and known problems, then push.
2. Schedule one-time resume runs for about 9:10 PM, 2:15 AM and 7:20 AM, matching the expected limit resets. Each reads `PROGRESS.md` and continues.
3. A lock file stops two runs from working at once. A stale lock is cleared only after checking that nothing is running.
4. Long Blender jobs run in the background and use no Claude tokens.
5. No questions overnight. Make a sensible choice, record it in `docs/DECISIONS.md` and continue. If something is blocked by a permission, skip it and list it for the morning.

If the weekly limit runs out, work stops until Monday 5:00 AM.

## First steps after approval
1. Clone the repo; add README, this plan, `.gitignore` and the folder structure; first push.
2. Test Blender with one small export.
3. Create the resume runs.
4. Write the data formats, then start wave 1.

## Verification
- **Build:** `npm run build` and type checks pass from a fresh clone.
- **Data:** every place points to a real building ID and every building is reachable by path.
- **Automated browser tests:** app loads, player walks from the main gate to each entrance, walls block movement, bike ride works, search draws a route.
- **Problem check:** every must-have acceptance check in `docs/FEATURES.md` passes, or is reported as failed.
- **Visual:** screenshots of each landmark compared with reference videos.
- **Performance:** first-load size and FPS measured and written down.
- **Morning report:** what works, what is approximate, what failed, and the command to run it.

