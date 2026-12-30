# State of the building models

All 139 buildings in `data/layout.json` and the three gates have a model built from the current outlines and doors.
**seen**: follows its video evidence (86). **partly**: only the roof or one side was filmed, the rest is common campus
construction (33). **typical**: nobody has filmed it, so its look is not real (20). Evidence IDs are in the two `looks.json` files.

## Models no longer needed
These left the layout. The files are still in `web/public/models/`; nothing here deletes them: `building-17.glb`, `building-19.glb`, `building-20.glb`, `building-22.glb`, `building-27.glb`, `building-28.glb`, `building-31.glb`, `building-35.glb`, `building-36.glb`, `building-41.glb`, `building-49.glb`.

## Parts outside the mapped footprint
The player is only stopped inside the footprint. These models have parts between 0.4 and 2.1 m above the ground that reach further out (metres, over 0.8):
automotive-south 1.1, automotive 2.8, bank-nbp 1.2, building-02 1.9, building-03 1.0, building-04 1.5, building-10 1.1, building-13 1.1, building-23 1.1, building-29 1.1, building-34 1.0, chemical 5.1, cis-labs 4.5, civil-1 2.9, csit-offices 1.1, electronic-1 1.1, electronic-2 1.5, environmental-1 0.9, environmental-2 3.6, food-centre 1.9, girls-gymnasium 1.9, gymnasium 2.9, humanities 3.5, it-department 1.1, lecture-hall-2 1.1, library 5.2, materials-testing-lab 1.0, materials 3.7, mechanical-block 0.8, mechanical-south 1.1, medical 1.3, metallurgy-1 2.3, petroleum-1 1.0, petroleum-2 1.7, petroleum-labs 1.1, polymer 2.3, sports-cafeteria 2.4, students-cafeteria 1.0, textile-west 1.4, textile 1.3, video-conferencing 2.9.

- sports-cafeteria: steps, awning, canopy posts and spiral stair.
- students-cafeteria: terrace paving, 0.07 m high, with corners (-111.4, 207.9), (-98.3, 215.3), (-95.4, 210.2), (-108.5, 202.8). The low wall along its edge is a solid object of the environment, not part of the model.
- Bridges: the mapped outlines leave gaps of 1.5 to 6 m between some wings that are joined in the videos. The upper floors run
  across, and the ground below stays open and walkable: electronic-spine to electronic-1 and -2, electronic-north to electronic-labs,
  textile-west to textile, textile-east to textile, textile-2 to textile-east, automotive-south to automotive (`departments/joined.py`).
- library 5.6: the red-pink memorial, on the forecourt against the low wing (building-26): four fins, 3.0 m high, within x -245.9 to -242.0, y 51.4 to 54.2.
- gate-main has no footprint in the layout. Solid parts, all clear of the roads (`environment/check.py`): end piers, side rooms, centre block, open gate leaves,
  and the entrance board on the forecourt in front of the left side room.
- gate-south has no footprint: posts, open leaves, the board, three flagpoles, and the slate walls. The right wall runs from (3.9, -394.8) to (16.8, -413.5)
  and on to about (38.8, -401.7); the left wall from (-6.8, -401.0) to (-16.4, -410.6). Date palm for the environment: (20.2, -413.2).
- gate-ku has no footprint either: two posts, two open leaves, and a lamp pole beyond each post. It stands at the end of the north-west lane.
- north-west-lane (`environment/lane.py`): the lane walls, footpath, hump, lamps and trees. Its walls are solid through the outline in `solids.ts`, which the script prints; copy it again when the lane changes, and rebuild the environment, whose boundary wall ends at the lane.
- The others: porch posts, handrails, stair walls, sloping piers, potted plants, AC units.

## Outdoor objects for the environment
Not in the building models any more. Their geometry is in `lib/garden.py`.
- I heart NED sign (`ned_sign`): centre (-65, -111), 5.6 x 0.9 m, faces south-east (.53, -.85).
- DMS garden (`dms_garden`): lawn, brick wall, walks, bollard lamps, shrubs, fountain, palms, both boards, picnic tables. Positions are the constants at the top of the file.
- students-cafeteria, on the terrace paving:
  - round tables with two curved benches (`round_table`): (-108.1, 206.4), (-103.4, 209.1), (-98.6, 211.8)
  - flower pots (`flower_pot`): (-108.1, 203.9), (-105.2, 205.5), (-102.3, 207.1), (-99.5, 208.7), (-96.6, 210.3)

## Open points
- The fountain on the plaza, the covered walks (old building-36 and -41), the cricket nets (old building-20) and the hedge (old building-31) are not building models.
- auditorium: the lower block behind the hall is not in the layout.
- building-16: the small annex on its south-west side is outside the outline, so it is not modelled.
- building-42: the real canteen island is larger and further west than the outline.
- building-53: now about 37 m high, as measured from the air.
- csit: four storeys; the sign wall in SqJ0lHejuaM@4:24 shows them.
- petroleum-labs: which side was filmed is judged from the neighbours, not from a sign.
- The layout door of chemical, building-02 and petroleum-3 is now the filmed entrance. These still have a filmed entrance besides the layout door, which has a small plain porch: petroleum-2 (Physics, south-west recess, likely), environmental-1 (recess on the avenue side, likely), textile (left end of the south-west side; the note could also mean its right end), csit-offices (north-west end).
- mechanical and classrooms-c1: shallow end porches beside the covered walk of the signed west entrance, which the environment builds. mechanical now has one storey, as in the layout.
- girls-common-room-1: letters go on the plain concrete band of its long south-west side; no board. building-03 has no name board.
- gymnasium: 7.5 m hall with high windows; their position is a guess.
- petroleum-4: a note says three storeys at the west end, marked unsure; still two.
- automotive: the new raw concrete frame at the avenue end is not modelled.
- environmental-2: name wall, fountain, pool and palm stand 0.2 to 2.8 m outside the footprint, near (-77, 169). An approximate footpath passes just in front.
- automotive: the curved low wing on columns fills the lawn corner outside the footprint, up to 2.8 m.
- hostel-mbq: the block wall along the lane belongs to the environment. The spiral stair of a boys' hostel is left out, as its wing is not known.
- admission-centre: a white container stands on the grass at its north-west end (environment).
- Street front of the vaulted labs (mechanical-labs-1, -2, electrical-labs): the covered walk runs on over the open gaps to the next block, with posts on both sides, 11 and 10 m outside the footprints. Heights are judged by eye.
- textile-west carries the recessed main door between it and textile. Door point (27.9, 96.3); mouth of the recess (25.4, 94.7), 2.4 m wide. A floor 0.36 m high with treads at both ends runs through the open passage. How the recess ends at the roof was not seen.
- materials: two storeys with a higher centre bay by the footage, not three. The words "Material Engineering" may be a caption, so there are no letters. The folded corner is filmed at one end; the other end repeats it because its plan is the same.
- cis-labs: the ramp with its rail and the pierced white benches stand up to 4.6 m in front of the west end.
- chemical, petroleum-3: raised names as read in the videos. petroleum-1: deep hoods on the court side are taken from its neighbours.
- mosque: heights are proportions read from a street view and an aerial view, not measured: hall 7 m, dome top about 12 m, minarets 15.5 m, tower 11 m.
- csit, food-centre and the auditorium front were done in the feedback round, see below.

## Feedback round, 30 December (blender/departments/feedback.py)

- **csit:** the wall with the name (SqJ0lHejuaM@4:24 to 4:26) is the south-east end. In the frame the stacked corridors stand at the viewer's left; the corridors are on the south-west side, so only somebody who looks from the south-east sees them there. research/check.md says north-east; that does not fit. The door in this wall is assumed.
- **civil-walk.glb** is not a building of the layout. `blender/run.sh blender/departments/feedback.py` makes it: steps, platform, covered walk, name boards. Seen in OJ0Vxj4-234@2:01 to 2:32 and SqJ0lHejuaM@6:56. Heights (platform 0.40 m, walk 0.64 m), the places of the side steps, the second name board at the far end and the stretch with grilles and notice boards are approximate.
- **urban:** the beam with the name faces whoever comes along the walk (OJ0Vxj4-234@2:03). How long the porch is, and where its door is, are approximate.
- **food-centre:** name, broad steps, columns, two stairs and blue board from o4qZFpq6RZA@3:01; the yellow banner from tzpDhLtVKkI@8:30. The salmon screens of tzpDhLtVKkI are left out, because the other film shows the court without them; which film is newer is not known. On the blue board only CANTEEN could be read, so only that is written.
- **girls-common-room-1 and -2:** GVx59qI3cH4@0:49 and O-ei8xGKzY0@0:08. That the board belongs to -2 is likely, not proven.
- **auditorium:** front columns and the end walls of the recess are pale blue and the soffit is mauve-grey (GVx59qI3cH4@0:43 to 0:54).
- **NED LAB** (SqJ0lHejuaM@5:08): building unknown, not placed.
- house.py: the round ends of lying water tanks faced inwards. Fixed, but only models built after that have it.
- Civil laboratories and survey-lab (`departments/labs.py`): which filmed laboratory is which building is not proven, so all share the filmed walls, windows and doors. The words on the small blue signs were not readable; they carry a plain line. Benches and trees of the court belong to the environment.
- csit-labs: only the upper avenue front and the blank south-east end were seen; the ground floor is hidden by trees. The sloping volume at the south-east end is too unclear to model.
- gate-main is grey after mY6aSNUCQWc@00:02 to 00:11, filmed at dusk; in full sun the real panels may look lighter.
- gate-ku: follows a gate seen in iXk9HjFT96I@00:07. `research/vlogs/south2.md` places it on Abul Hasan Isphahani Road, and 6LDZPm5lzkk shows it at the end of the lane.
- gate-main: the left end pier now stands further out than before, so the boundary wall of the environment must be rebuilt when the gate plan changes.
- library-circulation: still no close view.
- gate-south: `gate_plan` gives `join`, the distance at which the boundary wall takes over. `environment/build.py` must use it (it has 7.5 written in), or the cream wall stands in front of the slate wall.

## Gates
| ID | State | Confidence | Not known |
|---|---|---|---|
| gate-main | seen | confirmed | Exact sizes, length of the railing, back of the side rooms. Security equipment is left out. |
| gate-south | seen | confirmed | Sizes, length of the walls. The mapped gate is set back from the road corner. |
| gate-ku | seen | likely | That it is this gate, sizes, the inner side. |

## Buildings
| ID | State | Confidence | Model |
|---|---|---|---|
| admin-block | seen | confirmed | hand-made landmark |
| admission-centre | seen | likely | pale blue-grey court block with skylights |
| atm-habib-metro | seen | likely | glass bank machine booth |
| auditorium | seen | confirmed | hand-made landmark |
| automotive | seen | confirmed | curved low wing on round columns, balcony corner and stair tower |
| automotive-south | seen | confirmed | workshop wing with wide doors |
| bank-habib-metro | seen | confirmed | own settings from research/looks.json |
| bank-nbp | seen | likely | plain white box with slots |
| boys-hostel-1 | seen | likely | own settings from research/looks.json |
| boys-hostel-2 | seen | likely | own settings from research/looks.json |
| boys-hostel-3 | seen | likely | own settings from research/looks.json |
| boys-hostel-4 | seen | likely | own settings from research/looks.json |
| boys-hostel-5 | seen | likely | own settings from research/looks.json |
| building-01 | partly | likely | roofless compound |
| building-02 | seen | confirmed | white tiled front under a tall grey band |
| building-03 | seen | likely | white with a blue glass corner |
| building-04 | seen | confirmed | white with grey bays and a glass entrance |
| building-05 | partly | likely | plain block with a light well |
| building-06 | typical | - | plain, not found in any video |
| building-07 | seen | unsure | unfinished concrete wing |
| building-08 | seen | likely | three-storey concrete frame under construction |
| building-09 | seen | unsure | raw concrete drum with an open ring beam |
| building-10 | partly | likely | long low block with a higher end |
| building-11 | typical | - | grey-beige, fins |
| building-12 | seen | likely | white with deep blue bands |
| building-13 | typical | - | cream, sloping hoods |
| building-14 | typical | - | cream piers, wide windows |
| building-15 | typical | - | high small windows |
| building-16 | seen | likely | roof with raised beams |
| building-18 | typical | - | high small windows |
| building-21 | seen | likely | cream block with piers and shuttered bays |
| building-23 | typical | - | white with beige strips |
| building-24 | seen | likely | own settings from research/looks.json |
| building-25 | partly | likely | white block with a lower part |
| building-26 | partly | likely | low terrace wing of the library |
| building-29 | typical | - | pale with a blue door band |
| building-30 | partly | unsure | long low cabin |
| building-32 | seen | likely | own settings from research/looks.json |
| building-33 | partly | likely | two huts side by side |
| building-34 | seen | likely | small shop under two stacked slabs |
| building-37 | partly | unsure | low cream block under a thick pale roof band |
| building-38 | typical | - | plain, not found in any video |
| building-39 | partly | likely | plain white cabin |
| building-40 | partly | likely | small cream hut |
| building-42 | seen | confirmed | canteen kiosk with canopies |
| building-43 | typical | - | plain, not found in any video |
| building-44 | seen | confirmed | blank white box |
| building-45 | typical | - | white with beige strips |
| building-46 | typical | - | plain, not found in any video |
| building-47 | typical | - | plain, not found in any video |
| building-48 | partly | likely | small cream hut |
| building-50 | partly | likely | low cream block under a thick pale roof band |
| building-51 | typical | - | plain, not found in any video |
| building-52 | typical | - | pale with a blue door band |
| building-53 | seen | likely | eight-sided water tower |
| bus-shed | seen | likely | open shed with a pale sheet roof |
| central-store | seen | likely | long hall with high openings |
| central-store-ruin | partly | likely | roofless frame |
| chemical | seen | confirmed | low wings round a court and a framed entrance bay |
| cis-classrooms | partly | likely | partly seen |
| cis-electrical-block | partly | likely | partly seen |
| cis-labs | seen | likely | STEM front with green wall and white fins |
| cis-lecture-hall | partly | likely | eight-sided pavilion |
| civil-1 | typical | - | open corridor |
| civil-2 | typical | - | grey-beige, fins |
| civil-classrooms | seen | likely | own settings from research/looks.json |
| civil-labs-1 | seen | likely | low block with grid windows and three roof boxes |
| civil-labs-2 | seen | likely | two barrel vaults over block walls with grid windows |
| civil-labs-3 | seen | likely | two barrel vaults over block walls with grid windows |
| civil-labs-row | seen | likely | vaulted laboratories with grid windows and a raised covered walk |
| classrooms-a2 | partly | likely | partly seen |
| classrooms-b2 | partly | likely | partly seen |
| classrooms-c1 | partly | likely | partly seen |
| classrooms-c2 | partly | likely | partly seen |
| csit | seen | confirmed | white, sign wall with four hooded window pairs and the raised name, corridors with solid rails |
| csit-labs | seen | likely | long beige block with deep windows under a blank strip |
| csit-offices | seen | likely | cream block with doors at both ends |
| dean-offices-1 | seen | likely | small pavilion under a wide slab |
| dean-offices-2 | seen | likely | small pavilion under a wide slab |
| dean-offices-3 | seen | likely | small pavilion under a wide slab |
| dean-offices-4 | seen | likely | small pavilion under a wide slab |
| dean-offices-5 | seen | likely | small pavilion under a wide slab |
| electrical | partly | likely | partly seen |
| electrical-labs | seen | confirmed | barrel vaults behind a flat named front |
| electrical-lecture-hall | partly | likely | eight-sided pavilion |
| electronic-1 | seen | confirmed | short hooded wing |
| electronic-2 | seen | confirmed | hooded front with a taller stair block |
| electronic-labs | partly | likely | two open corridors round the court |
| electronic-north | seen | confirmed | open corridor on the court side |
| electronic-spine | seen | confirmed | low link with an open corridor |
| electronic-west | seen | confirmed | long hooded yard front |
| environmental-1 | seen | likely | yellow with a dark parapet band and a named avenue front |
| environmental-2 | seen | confirmed | U round a court, screens towards CIS |
| food-centre | seen | likely | curved round a raised court with the name on a curved beam, two stairs and a gallery |
| girls-common-room-1 | seen | confirmed | wall of patterned blocks, raised name, slanted roof lights |
| girls-common-room-2 | partly | likely | cream block with a canteen board and a white part |
| girls-gymnasium | seen | confirmed | tall hall with sloping piers |
| gymnasium | seen | unsure | own settings from research/looks.json |
| hostel-mbq | seen | likely | pale cream frame with plain brick panels |
| hpcc | seen | confirmed | white band and tall framed windows |
| humanities | seen | confirmed | rough walls and a projecting name box |
| industrial | seen | confirmed | own settings from research/looks.json |
| industrial-labs | partly | likely | large plain roof with a corner terrace |
| it-department | seen | likely | fins over an open ground level |
| lecture-hall-1 | partly | likely | eight-sided pavilion |
| lecture-hall-2 | partly | likely | eight-sided pavilion |
| library | seen | confirmed | hand-made landmark |
| library-circulation | seen | likely | hand-made landmark |
| library-kiosk | typical | - | small cream kiosk |
| materials | seen | confirmed | two storeys with a higher centre bay and folded glass corners |
| materials-testing-lab | typical | - | paired windows |
| mechanical | seen | likely | partly seen |
| mechanical-block | seen | likely | own settings from research/looks.json |
| mechanical-labs-1 | seen | confirmed | barrel vaults behind a flat named front |
| mechanical-labs-2 | seen | likely | barrel vaults behind a flat named front |
| mechanical-south | partly | likely | partly seen |
| medical | seen | confirmed | own settings from research/looks.json |
| metallurgy-1 | seen | confirmed | pale grey-white block with fins and a folded corner entrance |
| metallurgy-2 | seen | likely | pale grey-white block with fins |
| mosque | seen | confirmed | hand-made landmark |
| petroleum-1 | seen | likely | cream grid with patterned screens |
| petroleum-2 | seen | confirmed | cream with a dark strip, a Physics front with balconies and a finned arm |
| petroleum-3 | seen | confirmed | named front with deep hoods and a stepped-back door |
| petroleum-4 | partly | unsure | plain low range with a blank west end |
| petroleum-labs | seen | confirmed | open corridors on round columns, slanted fins |
| polymer | seen | confirmed | low white block with a leaning green glass wall |
| sports-cafeteria | seen | confirmed | beige box with a yellow ribbed band |
| staff-centre | partly | likely | partly seen |
| students-cafeteria | seen | likely | white tower part, low cream wing and terrace |
| survey-lab | seen | likely | vaulted laboratories with grid windows and a raised covered walk |
| telecom-labs | partly | likely | flat block with paired square windows |
| textile | seen | confirmed | blank wall, screened door bay, deep hoods over a planter |
| textile-2 | seen | confirmed | three open corridors with double rails |
| textile-east | seen | confirmed | hooded pairs of windows |
| textile-labs-1 | partly | likely | tall workshop hall with solar bands |
| textile-labs-2 | partly | likely | tall workshop hall with roof ridges |
| textile-west | seen | confirmed | slatted stair, blank wall and the recessed main door |
| urban | seen | likely | four storeys, named porch beside the way to Civil |
| video-conferencing | typical | - | grey-beige, fins |
