# How the main campus buildings look

Checked 2026-12-26. Photo descriptions are in our own words, and no photos are saved in the project. Building IDs match `data/layout.json`.

**Confidence**
- **Confirmed:** a named source states it, or the building's own sign is visible in an official photo.
- **Likely:** the photo or drawing is official, but it does not name the building.
- **Approximate:** read from a plan or a drawing only.

Storeys in photos are our own count.

## Sources

| Code | Source | Used for |
|---|---|---|
| MAP | [NED campus map](https://www.neduet.edu.pk/campus-map) (undated) | Plan shapes and names |
| SUS | [Sustainability and Impact Report 2025-26](https://www.neduet.edu.pk/sites/default/files/media_downloads/Sustainability_and_Impact_Report_2025-26.pdf) | Photos on pages 96, 97 and 114 |
| FAC | [Facilities page](https://www.neduet.edu.pk/facilities) | Photos, seat counts, mosque |
| UNI | [Our University page](https://www.neduet.edu.pk/our-university) | [Main campus photo](https://www.neduet.edu.pk/sites/default/files/images/main_2.jpg) |
| CIS | [CIS department site](https://cis.neduet.edu.pk/) | [Building photo](https://cis.neduet.edu.pk/sites/default/files/gva-sliderlayer-upload/cis_building_slider_0.jpg) |
| EED | [Electrical department site](https://eed.neduet.edu.pk/) | [Drawing of four landmarks](https://eed.neduet.edu.pk/sites/default/files/md-slider-image/welcome-final-4.png) |
| HB | [Student Handbook 2026](https://www.neduet.edu.pk/sites/default/files/users/student_affairs/Student_Hand_Book_2026.pdf) | Library floors |
| OSM | OpenStreetMap | Storey tags (added by volunteers) |

The EED picture is an artist-style drawing, possibly computer-made. Use it for overall shape, not for detail.

## The campus as a whole

| Fact | Source | Confidence |
|---|---|---|
| Teaching moved to University Road in 1975 | [Wikipedia](https://en.wikipedia.org/wiki/NED_University_of_Engineering_and_Technology), [Brandsynario](https://www.brandsynario.com/education/ned-university-karachi-university/). [Tribune](https://tribune.com.pk/story/975163/entertainment) says "late 1970s" | Likely |
| Architect Zahiduddin Pathan, with World Bank help | [Brandsynario](https://www.brandsynario.com/education/ned-university-karachi-university/) only | Approximate: one general-interest source |
| The older teaching area is rows of long, low blocks with green courts between them | MAP | Confirmed for the plan |
| Small eight-sided halls sit among the Civil, Mechanical, Electrical, CIS and Industrial blocks | MAP | Confirmed for the plan |
| Common colours in the photos: cream or white walls, with grey or brown concrete parts | SUS, FAC, CIS | Likely |

**Do not use Dawn 1100935 for NED.** That [photo feature](https://dawn.com/news/1100935) is about Habib University and the University of Karachi. An NED professor is quoted, but NED's own buildings are not described.

**Do not copy City Campus features.** Yellow stone walls, red roofs and the tall chimney belong to the old City Campus, not this one.

## Landmarks

### Administration Block (`admin-block`)

| Feature | What we found | Source | Confidence |
|---|---|---|---|
| Storeys | 3 | UNI, SUS p. 97 | Likely |
| Colour | White or pale grey walls, darker grey panelled towers | UNI, SUS p. 97 | Likely |
| Shape | Long front with wings behind, around open courts | MAP | Confirmed |
| Front | A square tower near each end, with tall green glass strips | UNI | Likely |
| Windows | Small and deep-set; sloping shades on the side wing | UNI, SUS p. 97 | Likely |
| Entrance | Flat-roofed car porch on thick square posts | UNI | Likely |
| Side wall | A tall, narrow outline with a rounded top | SUS p. 97, EED | Likely |
| Arches | None seen on the front | UNI | Likely |
| Year, architect | No source found | | |

The photos do not name the building. The plan shape, the drive and the road beside it match the map. The placeholder in `layout.json` has 2 levels; the photos show 3.

### Syed Mahmood Alam Auditorium (`auditorium`)

| Feature | What we found | Source | Confidence |
|---|---|---|---|
| Plan | A fan that widens towards a pointed front, facing the fountain | MAP | Confirmed for the plan |
| Upper part | A large, plain, many-sided mass that leans outward and overhangs the ground floor | EED | Approximate |
| Ground floor | Set back behind slim columns, with glazing | EED | Approximate |
| Sign in front | Large "I love NED" letters by the fountain | EED | Approximate |
| Seats | 550 | FAC | Confirmed |
| Inside | Raked seats, curved blue-carpeted stage steps. The photo is on the video hall item, so the room may be a different one | FAC | Approximate |
| Material, colour, year, architect | No source found | | |

The drawing does not label the building; its shape and place by the fountain fit the map.

### Engr. Abul Kalam Library (`library`, `library-circulation`)

| Feature | What we found | Source | Confidence |
|---|---|---|---|
| Storeys | Reference building: 3 floors. No count is given for the Circulation building; OSM tags it 3 | HB, OSM | Confirmed / Approximate |
| Shape | Two separate buildings side by side. A long, narrow walkway reaches the Reference building from the road | MAP | Confirmed for the plan |
| Entrance | Wide steps with a metal handrail, a deep grey concrete beam carrying the name in raised letters, and glass panels beside the door | FAC | Confirmed |
| Colour | Cream walls, grey concrete | FAC | Confirmed for the entrance |
| Year | Opened as the Central Library in 1977; renamed in 2014 | HB | Confirmed (building date not stated) |
| Architect | No source found | | |

### Main gate (`gate-main`)

| Feature | What we found | Source | Confidence |
|---|---|---|---|
| Shape | Heavy square posts carrying one long, flat beam with the university name | EED | Approximate |
| Openings | Separate gated lanes, with metal gates and a crest on the middle post | EED | Approximate |
| Material, colour, year | No source found | | |

### Mosque (`mosque`)

| Feature | What we found | Source | Confidence |
|---|---|---|---|
| Year | Building work started in 2015 | FAC | Confirmed |
| Size | Holds 2,400 people | FAC | Confirmed |
| Plan | Angled to the campus grid, with stepped edges | MAP | Confirmed for the plan |
| Inside | White, very high hall, square columns, an upper gallery, tall windows, and small round-topped windows high up | FAC | Likely |
| Outside, dome, minaret, architect | No source found | | |

A search result gave the name "Bait ul Mamoor Mosque", but the page did not open, so we do not use it.

### Water tower (no ID yet)

The EED drawing shows an eight-sided tank with the university crest, raised on a tall open concrete-looking frame with stairs. Confidence: approximate. Its position was not found.

## Departments

| Building | What we found | Source | Confidence |
|---|---|---|---|
| CIS (`cis-labs`, or a neighbour) | 3 storeys. A brown-grey front bay with six deep square window openings and large "CIS" letters. Cream walls and mustard vertical strips on both sides. Paved court in front | CIS | Confirmed look; which footprint is not confirmed |
| Long block beside CIS | Grey-brown concrete frame filled with patterned screen blocks in three bands | CIS | Likely; building not named |
| Chemical (`chemical`) | 2 storeys with a taller central bay of 3 window rows. Cream walls, beige-brown frame, green-tinted windows, sign over the entrance | SUS p. 114 | Likely: the sign is clear, but the caption does not name the campus |
| Mechanical (`mechanical-south`) | Entrance with white walls, a wooden double door and tall, closely spaced vertical concrete fins. Blue-grey sign | SUS p. 96 | Confirmed look; exact block not confirmed. Storeys: no source found |
| CSIT (`csit`) | 3 storeys. Look: no source found | OSM | Approximate |
| CSIT Labs (`csit-labs`) | 2 storeys. Look: no source found | OSM | Approximate |
| Civil class rooms, Urban (`civil-classrooms`, `urban`) | 1 storey. Look: no source found | OSM | Approximate |
| Polymer (`polymer`) | Fan-shaped plan with stepped, zigzag sides | MAP | Confirmed for the plan |
| Materials (`materials`) | Large, nearly square plan, slightly turned | MAP | Confirmed for the plan |
| Dean Offices (`dean-offices-1` to `-5`) | Four small diamond-shaped blocks joined to a centre by diagonal walkways | MAP | Confirmed for the plan |
| Electrical, Electronic, Telecom, Industrial, Textile, Automotive, Petroleum, Environmental, Metallurgy, Humanities | Plan shape only. Look: no source found | MAP | |
| Capt. Naseem-ul-Haque Academic Block (Physics, Chemistry) | Position and look: no source found | [Physics contact page](https://dph.neduet.edu.pk/contact-us) | |

One more photo (SUS p. 96) shows a white building with bright green vertical fins and a large glass entrance wall. The caption does not name it, so it is not used for any building.

## Services

| Building | What we found | Source | Confidence |
|---|---|---|---|
| Medical Centre (`medical`) | 1 storey. Plain cream walls, flat roof, a grey-beige band with the name, a dark-framed glass door and wide steps | FAC | Confirmed |
| Cafeteria (which one is not confirmed) | Tall cream block with a mustard scalloped canopy and a mustard entrance frame. Low side wings with dark windows. The sign reads "DMS Cafeteria" | FAC | Confirmed look; building not confirmed |
| Boys hostel (which block is not confirmed) | 3 storeys around a planted court. White walls with blue bands and posts, open corridors, and a curved balcony with a pale balustrade | FAC | Likely |
| Hostels on the plan (`hostel-mbq`, `boys-hostel-*`) | Wide, winged plans with stepped edges | MAP | Confirmed for the plan |
| Gymnasium (`gymnasium`) | Inside: high hall, blue walls, deep roof beams, wooden floor. Outside: no source found | FAC | Likely |
| Banks, Admission Centre, Student Affairs, Food Centre, IT Department | No source found | | |

## Sources that did not work

- Wikimedia Commons could not be reached from this machine.
- The 2021 prospectus and the international brochure links return "not found".
- YouTube was not used.

## Best next step

Take one front photo of each building marked "no source found", starting with the auditorium, main gate and mosque.
