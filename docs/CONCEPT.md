# Concept: does this solve the student's problem?

## The problem
A new student knows **what** they need ("bus pass", "class in J1", "my department") but not **where** it is, or which office handles it. The app must turn that need into a place, a route and a picture of what they will see on arrival. A pretty walk around campus alone does not solve this.

**For:** first-year students at the NED main campus, before day one (laptop, exploring) and on the day (phone, in a hurry). Also parents and visitors. Other campuses are out of scope.

## Evidence
| Finding | Source | Strength |
|---|---|---|
| A student writer tells freshers "You'll get lost", and describes the gate card check, the shuttle, medical reports and the hunt for shortcuts | [NEDian issue 14][n14], "Sweet Struggles of Fresh Bees" | One student's article, read directly |
| At Orientation 2025 students lined up by department outside the main auditorium; the day ended with guided department tours | [NEDian issue 14][n14], "A Fresh Start" | Read directly |
| A student community made a tour titled "Class Locations, Routes & Tips" | [Video][v1] | Title checked. Its description is reported to say new students get lost finding classes; not re-checked here |
| Another video is devoted to the lecture hall, J1 to J4 and MBQ1 and 2 | [Video][v2] | Title only, from `research/videos.json` |
| Student Affairs handles bus passes, document attestation, clearance certificates and scholarships | [Handbook 2026][hb] | Official |
| The Registrar's Academic Section handles transcripts, certifications and student records | [Handbook 2026][hb] | Official |
| Internet accounts are opened at the ITD Help Desk, listed in the "Main IT Building" | [Handbook 2026][hb] | Official |
| Library membership needs two passport-size photographs; the library is two adjacent buildings | [Handbook 2026][hb] | Official |
| A first-year 2026 timetable has a "Room No" field, and it is blank | [Biomedical timetable][bt] | Read directly; one department only |

**What the evidence does not show:** how many students get lost, which places are hardest to find, where medical reports or admission documents are submitted, or where ID cards are issued. No survey or comments were read.

## Our inferences
- "Submit documents" is not one place. Attestation goes to Student Affairs and records go to the Registrar, so search must show the choices, not pick one silently.
- Short room codes mean nothing to a newcomer, so they need their own search path.
- Students standing on campus will use a phone, so the 2D map is a main product, not a fallback.
- Handbook text names offices but rarely locates them. Many places will start as "location not confirmed", and the app must stay useful when that happens.

## Other products
| Product | What was seen | What we take |
|---|---|---|
| COMSATS 3D tour (campus.mohdabd.dev) | **Not studied.** The browser's site permissions blocked it | Nothing. No claim here is based on it |
| [MazeMap at VUB][vub] | Search as you type, directions, categories, direct links to a place, links from timetables, an error-report button, runs in a phone browser | Search first; every place has a link; class code to map in one step |
| [Concept3D article][c3d] (vendor's own) | Categories switched on and off; start and end icons dragged to make a path | Categories help browsing. Dragging is awkward on a phone, so we use "From" and "To" |
| [Wright State student project][gctc] | Plans routes from an uploaded schedule, 3D landmarks, clickable information spheres; unclear if finished | Schedule routing is useful but later; class codes give most of the value |
| NUS Virtual Campus | Only search summaries were seen; the site was blocked | Nothing relied on |

These come from help pages and articles, not hands-on use.

**Gap we fill:** none of the pages read describes searching by errand or an ordered first-day route. That is a small sample, not proof that nobody does it.

## Map concept
**One source, four views.** `data/places.json` and `data/layout.json` feed the 2D map, 3D world, search and routes. No view keeps its own list of names, positions or paths.

    task or class code -> place id -> building id -> entrance -> graph node -> route

One shared state object holds `selectedPlaceId`, `selectedBuildingId`, `route`, `playerPosition` and `mode` (`2d` or `3d`). Views read it and send actions (`select`, `routeTo`, `clear`); they never call each other. That is what keeps map and world in step.

### The five moments
1. **Open.** The search box shows at once with "What do you need?" and a few common tasks. The 2D map works before any 3D model has loaded. On desktop, M opens and closes the map; there is also a visible button. M must not fire while typing.
2. **Search.** One box covers places, aliases, tasks and class codes. Results say what kind they are and which building. Ambiguous words list every match.
3. **Select.** A search result, a 2D tap and a 3D click all run the same `select` action and open the same card: name, building, floor and room if known, what to bring, accuracy, sources, "Show route" and "Copy link".
4. **Route.** Starts from the player in 3D. In 2D it starts from the main gate unless "From" is changed. One path calculation gives both the map line and the ground line, with distance and approximate walking time.
5. **Arrive.** Within 8 m of the entrance, the app says "You have arrived", clears the ground line and keeps the card open, showing the floor and room or "not confirmed".

### When something is unknown
- `buildingId` is null: show the card with "Location not confirmed" and no route button. Never drop a pin or guess.
- Floor or room is null: route to the building and say "Floor and room not confirmed. Ask at the entrance."
- No path: say so. Never draw a straight line through buildings.
- Nothing found: say so and offer the task list.

### Phone version
Below 768 px wide, load only the light 2D map: search, card, route, first-day route and links. Do not download three.js or any `.glb`. A "Try 3D" button may load it on request. The card is a bottom sheet that leaves the selected building visible.

## Verdict
The concept covers the whole problem **outdoors**: need, place, route, arrival at the right entrance. It does not cover the last step inside a building unless the floor and room are confirmed. The biggest risk is data, not graphics: if common offices have no confirmed building, the app fails its main purpose however good the 3D looks. Confirming the task offices and class codes should come before model detail.

[n14]: https://uafa.neduet.edu.pk/NEDian_Newspaper/08-12-2025/NEDIAN_NEWSPAPER_14.pdf
[hb]: https://www.neduet.edu.pk/sites/default/files/users/student_affairs/Student_Hand_Book_2026.pdf
[bt]: https://bmd.neduet.edu.pk/sites/default/files/BMD/time%20table/Revised%20FE%20BM%20Timetable%20Spring%202026.pdf
[v1]: https://www.youtube.com/watch?v=tzpDhLtVKkI
[v2]: https://www.youtube.com/watch?v=iaAcPn-oGZE
[vub]: https://www.vub.be/en/explore-vub-campus-with-mazemap
[c3d]: https://concept3d.com/blog/campus-map/how-universities-are-utilizing-3d-mapping-for-campus-wide-solutions/
[gctc]: https://itsmejimmie.github.io/GCTC
