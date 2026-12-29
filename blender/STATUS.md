# State of the building models

All 139 buildings in `data/layout.json` and the three gates have a model built from the current outlines and doors.
**seen**: follows its video evidence (82). **partly**: only the roof or one side was filmed, the rest is common campus
construction (33). **typical**: nobody has filmed it, so its look is not real (24). Evidence IDs are in the two `looks.json` files.

## Models no longer needed
These left the layout. The files are still in `web/public/models/`; nothing here deletes them: `building-17.glb`, `building-19.glb`, `building-20.glb`, `building-22.glb`, `building-27.glb`, `building-28.glb`, `building-31.glb`, `building-35.glb`, `building-36.glb`, `building-41.glb`, `building-49.glb`.

## Parts outside the mapped footprint
The player is only stopped inside the footprint. These models have parts between 0.4 and 2.1 m above the ground that reach further out (metres, over 0.8):
automotive-south 1.1, automotive 1.1, bank-nbp 1.2, building-03 1.0, building-04 1.5, building-10 1.1, building-13 1.1, building-23 1.1, building-29 1.1, building-34 1.0, chemical 4.5, civil-1 2.9, civil-labs-1 1.1, csit-offices 1.1, electronic-1 1.1, electronic-2 1.5, food-centre 1.1, girls-gymnasium 1.9, gymnasium 2.9, humanities 3.5, it-department 1.1, lecture-hall-2 1.1, materials-testing-lab 1.0, materials 2.1, mechanical-block 0.8, mechanical-south 1.1, medical 1.3, metallurgy-1 2.3, petroleum-1 1.0, petroleum-3 1.1, petroleum-labs 1.0, polymer 4.1, sports-cafeteria 2.4, students-cafeteria 1.0, video-conferencing 2.9.

- sports-cafeteria: steps, awning, canopy posts and spiral stair.
- students-cafeteria: terrace paving, 0.07 m high, with corners (-111.4, 207.9), (-98.3, 215.3), (-95.4, 210.2), (-108.5, 202.8). The low wall along its edge is a solid object of the environment, not part of the model.
- Bridges: the mapped outlines leave gaps of 1.5 to 6 m between some wings that are joined in the videos. The upper floors run
  across, and the ground below stays open and walkable: electronic-spine to electronic-1 and -2, electronic-north to electronic-labs,
  textile-west to textile, textile-east to textile, textile-2 to textile-east, automotive-south to automotive (`departments/joined.py`).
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
- csit: a note that it may be lower than four storeys is marked unsure, so it is unchanged.
- textile: the video shows the entrance at the left end of the south-west side, where the model has it. The door in the layout is on the south-east side; it has a small plain porch.
- csit-offices: the door with the Mathematics and Chemistry boards is at the north-west end; the layout has only the south-east door. Both are modelled.
- petroleum-3, petroleum-labs: which side was filmed is judged from the neighbours, not from a sign.
- hostel-mbq: the block wall along the lane, and textile's planted beds and clay pots, belong to the environment.
- gate-ku: the road gate was not found in any video.

## Gates
| ID | State | Confidence | Not known |
|---|---|---|---|
| gate-main | seen | confirmed | Exact sizes, the panel bay on the left, the length of the railing. The crest's picture and the letters are lef |
| gate-south | seen | likely | Posts, sizes, the outer side. |
| gate-ku | typical | - | Plain posts and beam in the main gate's materials. |

## Buildings
| ID | State | Confidence | Model |
|---|---|---|---|
| admin-block | seen | confirmed | hand-made landmark |
| admission-centre | seen | likely | pale blue-grey court block with skylights |
| atm-habib-metro | seen | likely | glass bank machine booth |
| auditorium | seen | likely | hand-made landmark |
| automotive | seen | likely | own settings from research/looks.json |
| automotive-south | seen | confirmed | workshop wing with wide doors |
| bank-habib-metro | seen | confirmed | own settings from research/looks.json |
| bank-nbp | seen | likely | plain white box with slots |
| boys-hostel-1 | seen | likely | own settings from research/looks.json |
| boys-hostel-2 | seen | likely | own settings from research/looks.json |
| boys-hostel-3 | seen | likely | own settings from research/looks.json |
| boys-hostel-4 | seen | likely | own settings from research/looks.json |
| boys-hostel-5 | seen | likely | own settings from research/looks.json |
| building-01 | partly | likely | roofless compound |
| building-02 | seen | confirmed | cream panels, grey bands and a glazed stair bay |
| building-03 | seen | likely | white with a blue glass corner |
| building-04 | seen | confirmed | white with grey bays and a glass entrance |
| building-05 | partly | likely | plain block with a light well |
| building-06 | typical | - | plain, not found in any video |
| building-07 | seen | unsure | unfinished concrete wing |
| building-08 | seen | likely | concrete frame under construction |
| building-09 | seen | unsure | raw concrete drum with an open ring beam |
| building-10 | partly | likely | long low block with a higher end |
| building-11 | typical | - | grey-beige, fins |
| building-12 | seen | likely | white with deep blue bands |
| building-13 | typical | - | cream, sloping hoods |
| building-14 | typical | - | cream piers, wide windows |
| building-15 | typical | - | high small windows |
| building-16 | seen | likely | roof with raised beams |
| building-18 | typical | - | high small windows |
| building-21 | partly | likely | cream with a white parapet |
| building-23 | typical | - | white with beige strips |
| building-24 | seen | likely | own settings from research/looks.json |
| building-25 | partly | likely | white block with a lower part |
| building-26 | partly | likely | low terrace wing of the library |
| building-29 | typical | - | pale with a blue door band |
| building-30 | typical | - | plain, not found in any video |
| building-32 | seen | likely | own settings from research/looks.json |
| building-33 | partly | likely | two huts side by side |
| building-34 | seen | likely | small shop under two stacked slabs |
| building-37 | typical | - | cream, sloping hoods |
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
| building-50 | typical | - | white with beige strips |
| building-51 | typical | - | plain, not found in any video |
| building-52 | typical | - | pale with a blue door band |
| building-53 | seen | likely | eight-sided water tower |
| bus-shed | seen | likely | open shed with a pale sheet roof |
| central-store | seen | likely | long hall with high openings |
| central-store-ruin | partly | likely | roofless frame |
| chemical | seen | confirmed | block round a green court |
| cis-classrooms | partly | likely | partly seen |
| cis-electrical-block | partly | likely | partly seen |
| cis-labs | seen | likely | STEM front with green wall and white fins |
| cis-lecture-hall | partly | likely | eight-sided pavilion |
| civil-1 | typical | - | open corridor |
| civil-2 | typical | - | grey-beige, fins |
| civil-classrooms | seen | likely | own settings from research/looks.json |
| civil-labs-1 | partly | likely | low block with three roof boxes |
| civil-labs-2 | seen | likely | two barrel vaults |
| civil-labs-3 | seen | likely | two barrel vaults |
| civil-labs-row | seen | likely | barrel vaults |
| classrooms-a2 | partly | likely | partly seen |
| classrooms-b2 | partly | likely | partly seen |
| classrooms-c1 | partly | likely | partly seen |
| classrooms-c2 | partly | likely | partly seen |
| csit | seen | confirmed | white with paired windows and corridors |
| csit-labs | seen | likely | long beige block with window strips |
| csit-offices | seen | likely | cream block with doors at both ends |
| dean-offices-1 | seen | likely | small pavilion under a wide slab |
| dean-offices-2 | seen | likely | small pavilion under a wide slab |
| dean-offices-3 | seen | likely | small pavilion under a wide slab |
| dean-offices-4 | seen | likely | small pavilion under a wide slab |
| dean-offices-5 | seen | likely | small pavilion under a wide slab |
| electrical | partly | likely | partly seen |
| electrical-labs | seen | confirmed | barrel vaults |
| electrical-lecture-hall | partly | likely | eight-sided pavilion |
| electronic-1 | seen | confirmed | short hooded wing |
| electronic-2 | seen | confirmed | hooded front with a taller stair block |
| electronic-labs | partly | likely | two open corridors round the court |
| electronic-north | seen | confirmed | open corridor on the court side |
| electronic-spine | seen | confirmed | low link with an open corridor |
| electronic-west | seen | confirmed | long hooded yard front |
| environmental-1 | seen | likely | yellow with a dark parapet band |
| environmental-2 | seen | confirmed | U round a court, screens towards CIS |
| food-centre | seen | confirmed | curved round a paved court, with twin stairs |
| girls-common-room-1 | seen | unsure | patterned blocks under a flat roof |
| girls-common-room-2 | typical | - | patterned blocks under a flat roof |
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
| materials | seen | confirmed | piers with tall openings round a planted court |
| materials-testing-lab | typical | - | paired windows |
| mechanical | partly | confirmed | partly seen |
| mechanical-block | seen | likely | own settings from research/looks.json |
| mechanical-labs-1 | seen | confirmed | barrel vaults |
| mechanical-labs-2 | seen | likely | barrel vaults |
| mechanical-south | partly | likely | partly seen |
| medical | seen | confirmed | own settings from research/looks.json |
| metallurgy-1 | seen | confirmed | beige block with fins and a folded corner entrance |
| metallurgy-2 | seen | likely | beige block with fins |
| mosque | seen | confirmed | hand-made landmark |
| petroleum-1 | seen | likely | cream grid with patterned screens |
| petroleum-2 | seen | likely | cream with a dark centre strip |
| petroleum-3 | partly | unsure | hooded pairs towards the avenue |
| petroleum-4 | partly | likely | plain low range |
| petroleum-labs | seen | likely | open corridors on round columns, slanted fins |
| polymer | seen | confirmed | green glass front between lower wings |
| sports-cafeteria | seen | confirmed | beige box with a yellow ribbed band |
| staff-centre | partly | likely | partly seen |
| students-cafeteria | seen | likely | white tower part, low cream wing and terrace |
| survey-lab | seen | likely | barrel vaults |
| telecom-labs | partly | likely | flat block with paired square windows |
| textile | seen | confirmed | hooded pairs, slatted stair box and a diamond panel |
| textile-2 | seen | confirmed | three open corridors with double rails |
| textile-east | seen | confirmed | hooded pairs of windows |
| textile-labs-1 | partly | likely | tall workshop hall with solar bands |
| textile-labs-2 | partly | likely | tall workshop hall with roof ridges |
| textile-west | seen | confirmed | hooded pairs of windows |
| urban | seen | likely | own settings from research/looks.json |
| video-conferencing | typical | - | grey-beige, fins |
