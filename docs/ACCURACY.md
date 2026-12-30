# How accurate is it?
Every card in the app shows two things: how sure we are of the **location**, and how the **exterior** was modelled.
Numbers come from `data/layout.json`, `data/places.json` and `research/looks.json`.

## Buildings (135)
| | Confirmed | Likely | Approximate |
|---|---|---|---|
| Name and position | 13 | 116 | 6 |
| Exterior | 20 | 33 | 82 |

- **Footprints** are open map data (OpenStreetMap, Google Open Buildings). The Main Auditorium and a few others have no open footprint, so their outline is a placeholder.
- **Exterior confirmed or likely** means colours, storeys and main features follow public videos of that building. Sizes of windows and details are judged by eye.
- **Exterior approximate** means nobody has filmed it, or the match is weak. It gets a building style common on this campus.
- 49 buildings have no confirmed name, and the app says so.
- Heights and doors are assumed, except where a video shows them.

## Places (80)
- No place has a confirmed room number. 5 have a known floor. The app says "not confirmed" for the rest.
- All 15 tasks (bus pass, fees, transcript and so on) lead to a place with a building.
- Places without a building show "Location not confirmed" and offer no route. Three of these are other campuses, and three are departments at Thar.

## Scenery
- Roads, lawns and sports areas are from open data. Walkways between buildings are routed through open ground.
- Trees, benches, bins, poles, parked cars and litter are typical, not surveyed. Lawns are greener than in some videos, by choice.
- North-west gate: OpenStreetMap places it on Abul Hasan Isphahani Road, 414 m beyond the campus outline, at the end of a walled lane. The lane and the gate follow two vlogs; widths, heights, trees and lamps are estimates.

## Photos that would help most
1. South gate, and the north-west gate on Abul Hasan Isphahani Road, each from inside and outside
2. Main Auditorium from two sides, for its true outline
3. Any sign for Software, English, Physics, Chemistry, Mathematics, and Economics and Management
4. Any old J1, J2, J3 or J4 sign on the former hostels, with something nearby in view
5. The Students' Affairs office door
6. Civil, Textile, Petroleum and Electrical blocks: one clear front view each
7. The campus map board, straight on

## Added on 30 December
- Seen in videos: CSIT name wall, Civil steps and corridor, auditorium columns, SFC court with its canteen, G.C.R CANTEEN board, concrete parking street.
- Assumed: the G.C.R canteen's door, the mosque's exact heights, the place of the timber shelter, and the sign text of labs whose words could not be read (left as a plain line).
