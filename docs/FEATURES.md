# Features and acceptance checks
Reasons are in `CONCEPT.md`. Usefulness and effort are judgements: H high, M medium, L low.

| ID | Feature | Rank | Use | Effort |
|---|---|---|---|---|
| M1 | One search box for places and aliases | Must | H | M |
| M2 | Select a building from search, 2D or 3D, with one shared card | Must | H | M |
| M3 | Route on the footpath graph, shown in 2D and 3D | Must | H | M |
| M4 | 2D map in step with the 3D world | Must | H | M |
| M5 | Light 2D phone version | Must | H | M |
| M6 | Accuracy labels | Must | H | L |
| M7 | Shareable place links | Must | M | L |
| M8 | Walk, run and collisions | Must | M | H |
| U1 | Search by task | Unique | H | L |
| U2 | Class code finder | Unique | H | L (data is the hard part) |
| U3 | Guided first-day route | Unique | H | M |
| L1 | Live GPS position on the phone map | Later, first | H | M |
| L2 | Report a mistake | Later | M | L |
| L3 | Stair-free routes (needs survey data) | Later | H | H |
| L4 | Routes from a pasted timetable | Later | M | M |
| L5 | Bike | Later for solving the problem; in the plan as polish | L | M |
| L6 | Indoor floor plans, Urdu interface, shuttle stops | Later | M | H |

Build order: M1, M2, M3, M4, M6, U1, U2, M7, M5, U3. M8 runs alongside in the engine.

## Test hooks
Engineers add these so tests do not depend on wording or layout.
- `data-testid`: `search-input`, `search-result`, `place-card`, `accuracy`, `route-button`, `route-info`, `copy-link`, `map-2d`, `map-button`, `map-route`, `arrived`, `first-day-start`, `first-day-step`, `first-day-next`.
- Results and card carry `data-place-id`; results also carry `data-kind` (`place`, `task` or `class`). Map buildings carry `data-building-id`; the selected one has `aria-current="true"`.
- In dev and test builds only, `window.__tour` has `state()` (selected IDs, route node IDs, player `x`,`y`, mode), `teleport(x,y)` in campus metres, and `clickBuilding(id)`, which sends a real pointer event at the building's screen position.

Tests read expected values from `data/*.json`. If the data has no case for a check (such as a null building), use a small test fixture; do not add false data to the app.

## Must-have checks
**M1 Search**
1. For every place, typing its exact name returns it in the first 3 results.
2. For every alias, that place is in the first 5 results.
3. Case, extra spaces and hyphens do not change the results.
4. Results update within 200 ms of the last key press.
5. `zzzzqq` shows a "nothing found" message and at least 3 task suggestions.
6. Arrow keys and Enter select a result. Typing `m`, `w` or `e` in the box does not open the map, move the player or mount the bike.

**M2 Select**
1. For the same building, a search result, a 2D click and `clickBuilding(id)` all give the same `selectedBuildingId`.
2. If a building holds several places, clicking it lists them all.
3. Escape closes the card and clears the selection in both views.

**M3 Route**
1. With the player at the main gate, "Show route" for any place with a building gives a route ending at one of that building's entrance nodes.
2. Every consecutive pair of route nodes is an edge in `layout.json`.
3. Route length equals the shortest path computed separately by the test, within 1 m.
4. `route-info` shows a distance within 5% of that length, and a time marked as approximate.
5. Moving the player within 8 m of the entrance shows `arrived` within 1 second.
6. Every building with a place can be reached from the main gate.
7. Standing over 15 m from the route recalculates it within 2 seconds.

**M4 In step**
1. M and `map-button` both open and close the map.
2. The map's player marker matches `state()` within 2 m after three teleports.
3. The route node IDs used by the map and by the world are identical.
4. Selecting on the map, then closing it, keeps the selection and route in 3D.

**M5 Phone (375 x 812)**
1. First load requests no `.glb` file and no three.js chunk, and transfers under 1 MB.
2. Search, card, route, link and first-day route all work.
3. There is no sideways scrolling, and tap targets are at least 44 x 44 px.
4. The open card does not cover the selected building's centre.

**M6 Accuracy**
1. Every card shows `confirmed`, `likely` or `approximate`, matching the data, in text and not only colour.
2. A null floor or room shows "not confirmed". No card contains `null` or `undefined`.
3. A place with a null building shows "Location not confirmed", has no route button and adds no map marker.
4. The card links to every source URL and shows the date checked.
5. "Unofficial" and the OpenStreetMap credit are visible with the 2D map open.
6. If place and building confidence differ, the card shows the lower one.

**M7 Links**
1. `?place=<id>` opens that place's card with no other input, on desktop and phone.
2. Copy link, opened in a new browser context, gives the same `selectedPlaceId`.
3. An unknown ID shows a short message and the working app, with no uncaught error.
4. The link holds only the place ID, never the player's or phone's position.

**M8 Movement**
1. Holding W for 2 seconds moves the player; adding Shift moves them at least 1.5 times as far.
2. Walking into a building from 5 m outside for 5 seconds never puts the player inside its footprint.
3. The app loads with no uncaught error and under 30 MB on first load.

## Unique feature checks
**U1 Search by task**
1. For every task, its title and each keyword return it in the first 3 results with `data-kind="task"`.
2. Selecting it opens the card for its `placeId`, with "what to bring" when that list is not empty.
3. "bus pass" leads to the Student Affairs place, not the transport or registrar office.
4. "documents" lists every matching task, each naming its office. It must not auto-select one.
5. **Main check:** from a fresh load, "bus pass" reaches a drawn route in at most 3 actions after typing, and an automated run takes under 30 seconds. If that place has no confirmed building, report this as **failed because of data**, not passed.
6. Every task has at least one source.

**U2 Class code finder**
1. For each class code in the data, `J1`, `j1`, `J-1` and `J 1` style spellings return it first with `data-kind="class"`.
2. An exact code beats partial matches: `J1` does not rank `J10` above it.
3. A code absent from the data says "We don't know this code yet" and suggests no building.
4. Selecting a code opens its building's card, including floor when known.

Codes are `classroom` places, with spellings as aliases. J1 to J4 are old hostels that became departments, and MBQ-I and MBQ-II are hostels, so none of them is a classroom.

**U3 First-day route**
1. `first-day-start` begins at the main gate and shows the stops in `firstDay` order, with step number and total.
2. Each stop shows its card and a valid route from the previous stop (M3 checks 1 and 2).
3. Next, Back and Exit work. Exit clears the route.
4. Arriving at a stop offers Next but does not skip ahead by itself.
5. A stop with no confirmed building is skipped, and the app says so.
6. Reloading keeps the current step on the same device.

Suggested order: main gate, main auditorium, the student's department (chosen from a list), Student Affairs, library, cafeteria. Only the auditorium and department steps are backed by the 2025 orientation report; the rest is our suggestion. Label it "Suggested first-day route", never an official programme. The gate and chosen department are added by the app, not listed in `firstDay`.

## Needs a person, not a browser test
Ask 3 to 5 people who do not know the campus to find where to get a bus pass. Target: at least 4 of 5 see the route in under 30 seconds without help. Until then, report it as "not tested with students".
