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
