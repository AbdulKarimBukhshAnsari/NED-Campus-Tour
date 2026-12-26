# Decisions

- Commits go straight to `main` in small pieces.
- Only the main campus is in scope for the first version.
- The bike stays in the first version, because the owner asked for it. It is built after search, map and routes.
- One state store drives the 3D world, 2D map, search and links. One routing function serves all of them.
- "Submit documents" is split into separate tasks per office, since attestation and admission records are handled in different places.
- The owner asked for a realistic world: sky with time of day, clouds, better light, real-looking surfaces, and people, buses and birds. This comes before extra building detail.
- The owner wants every useful NED main campus video studied, with audio always muted, and everything matched to the real place, gates included. The status table in `research/video-notes.md` shows what is left.
- Small details matter as much as buildings: bins, light litter, road patches, painted kerbs, poles and wires, stains, signs. Real ones are recorded in `research/details.json` and marked "seen"; the rest are marked "typical".
- Order after the video study: gates and main avenue first, then landmarks, then departments, each rebuilt from evidence and compared with the video frames.
- The owner finds the campus too dry. Lawns and planting are now fresh yellow-green and colours richer, still realistic. This is greener than some footage; planting not seen in videos is marked "typical".
- More interaction: F asks a student for a tip taken from the campus data, opens the nearest building, or pets a cat. Visited places are counted on the device only.
- Food Engineering and Industrial Liaison are placed as "likely" because their signs are visible in videos. The stationery shop is "approximate": a shop was seen, but not its name.
- Cards show the accuracy of the location and of the exterior separately, since a building can be in the right place and still look typical.
- The placement check ignores gate parts under 8 cm, because the gate stops lie flat in the road on purpose. It now needs numpy.
