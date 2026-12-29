# Check against the real campus

Independent check of `data/layout.json`, `data/places.json` and the app. Copy of the working tree taken on 29 December 2026, 08:09. Evidence is `videoId@mm:ss` or a file. Walks marked **watched** were stepped through again by the checker; **notes** means only the vlog notes were compared.

State: parts 1 and 2 complete, part 3 (eye check) follows.

## Certain errors, most noticeable first

| # | Place | What is wrong | Evidence | Should be | Confidence | Part |
|---|---|---|---|---|---|---|
| 1 | Student Affairs (`student-affairs`) | Points to `building-12`. Five tasks use it (bus pass, attestation, clearance, scholarship, concession) and it is on the first-day walk, so students are sent to the wrong door | A yellow banner DEPARTMENT OF STUDENT AFFAIRS hangs on an upper gallery with sloping white stair rails and a salmon wall on the left (SqJ0lHejuaM@01:28, 01:31). This is the same gallery and banner style as DIRECTORATE OF INDUSTRIAL LIAISON on the SFC (tzpDhLtVKkI@08:30 to 08:34). The tour label comes before the SFC yard, at its avenue end (tzpDhLtVKkI@08:02) | `food-centre`, upper gallery | High for the building; stair not settled | places |
| 2 | Girls Common Room (`girls-common-room`, `building-03`) | The place points to `building-03`, and that three-storey block carries the name | The wall letters GIRLS COMMON ROOM & CANTEEN are on `girls-common-room-1` (GVx59qI3cH4@00:50, in `vlogs/plaza.json`); the G.C.R CANTEEN sign is on the second low block (O-ei8xGKzY0@00:11, in `vlogs/south2.json`). `building-03` is a new block with no name seen (ii2OQ1fntF0@03:03 to 03:27, iaAcPn-oGZE@10:48 to 11:06) | Place to `girls-common-room-1`; canteen to `-2`; `building-03` name not confirmed. Raise `girls-common-room-1` from approximate | High for the sign; `-2` likely | places, layout |
| 3 | Stationery store (`stationery-store`) | Points to `food-centre` with "not confirmed", but the layout already names `building-34` NED Stationery Store | Shop sign and label (tzpDhLtVKkI@08:42) | `building-34`, confirmed | High | places |
| 4 | Mechanical west entrance | The avenue entrance with the blue sign MECHANICAL ENGG. DEPTT. is not marked. `mechanical` is now the inner row B front, `dept-mechanical` points to `mechanical-south`, and the row beside the entrance, `classrooms-c1`, is unnamed. `look: confirmed` on `mechanical` comes from footage of this entrance, not of row B | tzpDhLtVKkI@07:38, SqJ0lHejuaM@03:02; just after Mech Corner, which is opposite (07:26 to 07:32) | Entrance at about (-164, -136), at the start of the walk towards the auditorium; send `dept-mechanical` there | High for the entrance, medium for the exact point | layout, places, model |
| 5 | Walk from the Mechanical entrance (`osm-996232818`) | Is a 4 m road | It starts with wide low steps and a ramp and runs under a covered walk; the signboard beside it sends people on foot to Mechanical, Electrical, Auditorium and Staff Centre (tzpDhLtVKkI@07:38 to 07:42) | Path with a covered walk, no cars | Likely | layout, ground |
| 6 | Plaza to the car park and roundabout on foot | No route between `building-03` and `survey-lab`; the graph goes round by the civil labs (116 m for a 76 m walk) | The tour walks on from the civil walk, past a wall on the right, between a hedge on the left and a mesh fence on the right, straight into the car park by the DMS crossing (tzpDhLtVKkI@09:34 to 09:54). The gap in the layout is 6.7 m, wide enough | Path through the gap, about (-10, -112) to (30, -88) | Likely; line judged from the gap | layout, ground |
| 7 | Water tower (`building-53`) | Layout says 1 storey, 4.5 m. The map and card use this height | About 36 to 38 m, `vlogs/avenue.json`; it stands far above every tree (ii2OQ1fntF0@02:19) | Height about 37 m | High | layout |
| 8 | Petroleum (`dept-petroleum`) | Points to `petroleum-1` | DEPARTMENT OF PETROLEUM ENGINEERING on the band and over the door of the west wing (GtykR6xqPTk@00:18 to 00:28, in `vlogs/north2.json`) | `petroleum-3`, confirmed | High | places |
| 9 | Economics (`dept-economics-management`) | Note says no sign could be read | Full name readable on the front (tzpDhLtVKkI@05:01) and the letters EMD beside it (`vlogs/north2.json`) | Confirmed; remove "ask at the department"; same for the building name | High | places, layout |

## Doubts

| Place | What may be wrong | Evidence | Suggestion | Part |
|---|---|---|---|---|
| Electrical (`dept-electrical`) | Points to `cis-electrical-block`, seen only from the air. The only sign seen is on `electrical-labs`, at the plaza | KzVWRctprKQ@00:39, `video-notes.md` | Use `electrical-labs` until an office is seen | places |
| `electrical`, `mechanical` | Named as departments, but the notes say nobody knows who uses the rows | `vlogs/plaza.json` | "Name not confirmed", like the other rows | layout |
| `gymnasium` | 1 storey, 4.5 m, although described as a large high hall | `buildings.md`, `video-notes.md` | About 7 to 8 m | layout |
| `materials` | 2 storeys; the notes say 3 | `video-notes.md` (iaAcPn-oGZE@04:44) | 3, or 2 with a higher centre bay | layout, model |
| `csit` | 4 storeys, position confirmed; from the avenue it looked lower than `csit-offices` | Pt_EgNgqbJM@01:18, `vlogs/avenue.json` | Check which footprint has the sign wall (SqJ0lHejuaM@04:26) | layout |
| `library-circulation` | Named second library building; no sign seen | `buildings.md` | Keep likely | none |
| `gate-main` | Marked likely, but its name is on the beam | mY6aSNUCQWc@00:01 | Confirmed | layout |
| MBQ hostels | Place says it is not known which block is which; the notes give MBQ-I to the brick hostel and MBQ-II to `hostel-mbq` | `vlogs/departments.json` | Add as likely | places |

## The walks

Left and right are for a walker in the stated direction. Layout order was computed from the footprints along each line.

| # | Walk | Left in video | Right in video | Layout | Verdict |
|---|---|---|---|---|---|
| 1 | Main gate to roundabout (mY6aSNUCQWc@00:11 to 00:22, watched; ii2OQ1fntF0, notes) | tall white block, side road, low cream building with rows of square holes, then CSIT Labs, vaulted civil labs, `building-03` | sandy car park, ground fence, DMS | L: bank-nbp, csit-labs, civil-labs-3, -2, building-03. R: habib-metro, building-47, DMS | Order right. **Missing:** the low cream building at the side road, and the car park just inside on the right |
| 2 | Roundabout to plaza (ii2OQ1fntF0@02:29 to 03:43, watched) | `building-03`, trees, low common room | Mechanical workshops, then second Mechanical row, then Electrical; auditorium ahead, slatted IT block behind | same | Right |
| 3 | West avenue to plaza and Civil (tzpDhLtVKkI@08:59 to 09:30, watched) | IT block with open ground floor, then plaza | hedge, Urban, then Civil walk | same | Right |
| 4 | Civil walk to DMS crossing (tzpDhLtVKkI@09:34 to 09:54, watched) | plaza, hedge | wall, mesh fence, car park | no path through | **Wrong**, error 6 |
| 5 | Hostel junction south-east to Petroleum (iaAcPn-oGZE@07:36 to 10:00, watched) | Environmental, Economics, car yard, Electronic, Telecom, slatted stair box, Textile, Petroleum west wing | not filmed | same order | Right. The walker is in the yards, not on the avenue; Automotive lies on the unfilmed side |
| 6 | Junction to CIS (A8XFuZhuknQ@04:10 to 04:46, watched) | low block wall, cream hostel | screen walls, CIS bay, glass entrance, plain bay, blue car shade | same | Right |
| 7 | Yard to CIS by the lane (tzpDhLtVKkI@04:53 to 05:13, watched) | Economics, screened block, CIS back | Electronic, hooded front | same; gap 4.1 m at the narrowest | Right. Rough ground, planters and motorbikes, not a clean path |
| 8 | HPCC to mosque and admin (tzpDhLtVKkI@05:44 to 06:23, watched) | jet and HPCC, trees, library car park | Materials, mosque, two small blocks, planted island, admin | same | Right |
| 9 | Admin to Medical (tzpDhLtVKkI@06:26 to 07:14, watched) | bank machine, library path, side road, STEM | admin lawn, Dean Offices, Medical | same | Right |
| 10 | Medical to the SFC and south (tzpDhLtVKkI@07:17 to 08:50, watched) | Mechanical entrance, bamboo-pole staff canteen, garden, Urban lawn, unfinished block with drum | Humanities, Mech Corner, tree parking, side road, SFC, stationery shop, white and blue block | same, but no entrance and no staff canteen | Order right. **Missing:** entrance (error 4) and staff canteen at about (-155, -148) |

Also missing from the layout: the Environmental Photostate stall, a blue counter under a sheet roof beside the avenue near Environmental (tzpDhLtVKkI@04:50, 05:22). Position not measured.

## Checked and found right

- Order of all buildings on both main avenues, the parking street, the CIS lane and the mosque road.
- South side of the north-east road: DMS garden, cafeteria, two small blocks, girls gymnasium. North side: Central Store, roofless frame, Capt. Naseem block, small white cube, Petroleum labs (eAmoM-ba8C4@00:05, 00:14).
- SFC court opens to the south-east, with the stationery shop across the yard (tzpDhLtVKkI@08:22 to 08:42).
- Drum on the avenue side of the unfinished wing (-PHchS8sGPg@06:11).
- Library entrance on the avenue side; STEM front faces the avenue; Medical, Humanities and Mech Corner in that order.
- Places without a building and other campuses are honestly marked.
