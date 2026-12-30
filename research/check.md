# Check against the real campus

Independent check of `data/layout.json`, `data/places.json` and the app. Copy of the working tree taken on 29 December 2026, 08:09. Evidence is `videoId@mm:ss` or a file. Walks marked **watched** were stepped through again by the checker; **notes** means only the vlog notes were compared.

State: parts 1 and 2 complete; part 3 complete, with limits listed at its end. Findings E1 to E6 in part 3 matter as much to a visitor as the errors in the first table.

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
| `materials` | 2 storeys in the layout. By eye the centre bay with the porch has 3 floors (o4qZFpq6RZA@02:00: porch floor and two window rows above); the corner entrance has 2 rows of glass (iaAcPn-oGZE@04:34, 04:43) | same frames, watched | 3 at the centre bay, 2 at the corner entrance; height of the rest not seen | layout, model |
| `csit` | Settled as far as footage allows: the footprint is right. The sign wall is a 4-floor white block with corridor balconies on its left (SqJ0lHejuaM@04:24 to 04:26, watched). Corrected on 30 December: the corridors are on the south-west side and appear at the viewer's left, so the sign is on the south-east end wall. The beige avenue block has only 2 floors, so it is not the signed one | also `vlogs/departments.md` walk 4 | Sign on the north-east end wall of `csit`; likely, not certain | model |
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

Estimated positions of the two missing objects (by eye, no scale in the frames):

- **Staff canteen:** first thing past the Mechanical entrance steps and its signboard, about 5 to 8 m in from the footpath. Centre about (-153, -140), give or take 5 m; this replaces the earlier (-155, -148). At least four columns, each a bundle of thin red-brown poles that spreads upwards from a round, low brick base; dark wavy roof; green and grey paved floor (tzpDhLtVKkI@07:41 to 07:45, watched).
- **Low cream building:** on the left just beyond the first side road, one storey, two or three rows of small square holes in the wall, a small raised part on the roof (mY6aSNUCQWc@00:19 to 00:20, watched). About (182, -258), give or take 10 m. Size not measured.

Also missing from the layout: the Environmental Photostate stall, a blue counter under a sheet roof beside the avenue near Environmental (tzpDhLtVKkI@04:50, 05:22). Position not measured.

## Part 3: same view, app and video

App pictures are from a copy refreshed between 08:37 and 08:41 on 29 December, at eye level, morning light. Errors already listed above are not repeated. Later changes to the working tree are not covered. Heights and shades are judged by eye.

### What makes it feel unlike the real campus

| # | Place | App | Video | Change | Confidence | Part |
|---|---|---|---|---|---|---|
| E1 | Ground everywhere between the buildings | Green lawn up to every wall, with tiled paths | Pale sand and dry soil in the yards, beside the avenues and in front of the SFC; cars and motorbikes stand on it; lawn only in kept gardens (iaAcPn-oGZE@08:35 to 09:18, tzpDhLtVKkI@05:01, 08:42, o4qZFpq6RZA@03:02) | Sand as the default ground. Keep lawn for the DMS garden, admin, STEM and the Food garden | High | ground |
| E2 | Parking street, roundabout to plaza | 4 m asphalt lane between kerbs, lawn and a row of palms | Wide pale concrete from wall to wall, no lawn and no palms, cars and motorbikes along both sides (ii2OQ1fntF0@03:10 to 03:43) | Concrete apron across the whole gap between `building-03` and the workshops | High | ground, environment |
| E3 | Front of the Mechanical workshops | Open vault ends show above the covered walk; no name | A tall flat cream wall hides the vaults from the street and carries the department name in raised letters; the covered walk is in front of it (ii2OQ1fntF0@03:10, 03:25, 03:43) | Add the front wall with the name; vaults show only from the side and above | High | model |
| E4 | Trees | Many small, light trees with separate leaf clusters, and thin tall columnar trees near many buildings | Large, dark, dense crowns that touch, and hide much of the avenue fronts (iaAcPn-oGZE@04:34 to 04:58, 08:50 to 09:12; ii2OQ1fntF0@02:29) | Bigger, denser, darker crowns along the avenues and in the yards; far fewer columnar trees | High | environment |
| E5 | Yellow blocks: Textile, Petroleum, Economics | Single windows with a thin awning; wide dark stains and peeling plaster | Windows in pairs inside deep grey concrete hoods that slope outwards, one grey band per floor; plaster mostly clean (iaAcPn-oGZE@09:12, 09:52; tzpDhLtVKkI@05:01) | Hooded window pairs; much less damage | High | model |
| E6 | Peeling paint on nearly all walls | Brown patches at the foot of the Food, SFC, stationery and Polymer walls | Those walls are clean in the frames (o4qZFpq6RZA@02:02, 02:14, 03:02; tzpDhLtVKkI@08:42) | Light dust and rain streaks only | High | model |

### Place by place

| Place | Right in the app | Differs from the video | Part |
|---|---|---|---|
| Main gate | Long concrete beam on wide piers, black gates, white block at the left behind it | A visitor cannot step outside, so the lettered front is never seen. App piers are light beige; the real gate is dark grey. The room in the right pier with two green windows and white sills, the striped bar gates and the paved forecourt were not visible from inside (mY6aSNUCQWc@00:01 to 00:12) | app, model |
| Main avenue | Two carriageways, median, tower at the end, lamp posts, striped kerbs | Median has flower beds near the gate; video shows clipped round hedges, sparse at first. No car park on the right (mY6aSNUCQWc@00:16 to 00:22) | environment, layout |
| Roundabout | Planter with white pots, tower behind | In the video the planter stands alone on wide bare asphalt, with one keep-left sign. The app has lawn and palms at the mouth of the parking street. The tower corner has a wavy timber shelter among dense trees (ii2OQ1fntF0@02:29 to 02:55) | ground, environment |
| DMS cafeteria | Yellow band and frame, blue fountain, curved paths, chess and ludo boards | Lawn should reach a low stepped pink stone wall at the road; app has bushes and a low red edge. Palms should have stone rings (ii2OQ1fntF0@01:44 to 02:14) | environment |
| Auditorium plaza | Two cream panels with grey centre, irregular paving, #I♥NED letters, pink rim | Two slim pale blue columns stand in front; app has thick beige ones. The soffit is mauve-grey and deeper (GVx59qI3cH4@00:43, 00:45) | model |
| Electrical vaults | Long low rows, vaults, covered walk on square posts beside the plaza | No blue DEPARTMENT OF ELECTRICAL ENGINEERING beam visible at the plaza end (KzVWRctprKQ@00:39, from the notes) | model |
| Library | Name on the grey beam, glazed doors, red frames at the left, ramp at the right, three cream floors | Side walls have peeling patches; lawn where the video has planted beds beside the ramp. From the avenue the ATM kiosk hides the door; in the video it stands beside the path (tzpDhLtVKkI@06:26 to 06:38) | environment |
| Admin block | White, three floors, higher right end with glass, palms, clipped shrubs | The higher solid stair tower at the left in the video was not seen in the app. Tall trees on the avenue side hide the front; the video shows a low island with lawn and small plants (tzpDhLtVKkI@06:17) | model, environment |
| Mosque | Low arcade with pergola, dome, minarets, hedge | Upper storey and dome are too large and white: they stand about twice as high as the arcade. In the video a low long front fills the view and the dome is a small cream cap behind it. Date palms are few (tzpDhLtVKkI@05:59) | model, environment |
| Food Engineering | White, three floors, open lawn garden | No dark grey band along the roof edge; video has one the full length, turning down at the end (o4qZFpq6RZA@02:14) | model |
| CIS | Good match: three floors, projecting grey bay, glazed entrance tower, yellowish strips, pots | A columnar tree covers the bay with the letters; no such tree in the video. Hedge and lawn where the video has a paved strip and open kerb (A8XFuZhuknQ@04:24 to 04:42) | environment |
| Textile | Yellow, three floors, grey bands | The marked door is a brown one in the middle. The filmed door is under a blue sign in a recess at the left end, beside a slatted grey stair box and a big round tree (iaAcPn-oGZE@09:12 to 09:18). Something blue is modelled in that recess, but the route goes to the brown door | layout, model |
| Polymer | Good match: leaning green glass front in a white frame, low wings, steps | Name is on the white top edge in the video (may be a video caption); none in the app. Orange glazing bars and the blue porch sign were not seen in the video (o4qZFpq6RZA@02:02, 02:04) | model |
| Economics | Yellow, three floors, projecting left part | Name band has no readable letters in the app; video shows the full name on a grey band above the ground floor (tzpDhLtVKkI@05:01) | model |
| STEM | Good match: green front, white fins, glazed ground floor, ramp with rail | Green should run from pale to dark across the front; app has one flat green. Hedge and benches hide the open lawn (tzpDhLtVKkI@06:56) | model, environment |
| Materials | White wall with tall narrow openings on the road | The corner entrance with two-storey green glass between plain cream walls was not seen in the app (iaAcPn-oGZE@04:34, 04:43) | model |
| CSIT | White, four floors, corridors at the south-west | The north-east wall has four rows of windows. The filmed sign wall is plain white with one row of paired windows near the top and large CSIT letters (SqJ0lHejuaM@04:24 to 04:26) | model |
| SFC | Curved court, round columns, gallery, sloping stairs | No name beam readable; the video has a wide beam on the columns with SHAIKH STUDENTS' FACILITIES CENTRE, broad steps along the whole court and sand with a pale path in front, not lawn (o4qZFpq6RZA@03:02) | model, ground |
| Chemical | Two floors, brown piers | At the marked door there is only a small porch. The filmed entrance is a three-floor bay with a tall round column, wide steps and the department name on the porch (o4qZFpq6RZA@02:06) | layout, model |
| Mechanical west entrance | Walk starts in the right place | No steps, covered walk, blue sign, signboard or staff canteen (tzpDhLtVKkI@07:38 to 07:45) | model, environment |

### Limits of part 3

- The front of the main gate, the corner entrance of Materials and the workshop front close up were not reached in the app.
- The workshop front (E3) was compared from the roundabout side and from the plaza, not from directly opposite.
- Walk 1 rests partly on notes, as marked in the table; the other nine were watched.

## Checked and found right

- Order of all buildings on both main avenues, the parking street, the CIS lane and the mosque road.
- South side of the north-east road: DMS garden, cafeteria, two small blocks, girls gymnasium. North side: Central Store, roofless frame, Capt. Naseem block, small white cube, Petroleum labs (eAmoM-ba8C4@00:05, 00:14).
- SFC court opens to the south-east, with the stationery shop across the yard (tzpDhLtVKkI@08:22 to 08:42).
- Drum on the avenue side of the unfinished wing (-PHchS8sGPg@06:11).
- Library entrance on the avenue side; STEM front faces the avenue; Medical, Humanities and Mech Corner in that order.
- Places without a building and other campuses are honestly marked.
- Shapes of CIS, Polymer, STEM, the library entrance and the DMS cafeteria are recognisable from the videos.
- `materials` and `csit` footprints: see the doubts table.
