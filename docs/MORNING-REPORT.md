# Morning report, 27 December 2026

## Try it
    cd web
    npm install
    npm run dev

Open the address it prints. W A S D to move, Shift to run, E for the bike, M for the map, F to ask, look or pet a cat.

## What works
- Walk, run and cycle through a campus of 135 buildings, with sky, time of day, lamps, people, buses, birds and cats
- Search by place or task, click any building, follow a drawn route, first-day route, shareable links, 2D map, light phone version
- 54 buildings and the main gate, admin, library, auditorium and mosque follow real footage. The rest use a typical campus style

## New since last night's push
- Remaining filmed buildings rebuilt: hostels, cafeterias, CSIT, HPCC, Chemical, Polymer, Metallurgy, Materials, Dean Offices and more
- New trees, hedges, wires, bins, signs, cars and boundary wall; greener lawns
- F key: campus tips from students, building cards and cats, plus a count of places visited
- Hostels show real brickwork instead of red paint
- Each card now says how the exterior was modelled
- Electronic Engineering block 2 follows a department tour video. The match is unsure, and the app calls it typical
- Food Engineering, Industrial Liaison and the stationery shop now have a building, from signs in the videos
- The camera no longer slips outside the campus wall
- The placement check could never finish, because it misread the gate models. It now takes about 15 seconds. It found the wall touching one road and one building, and both are fixed

## Checks
- All 56 automated tests passed. After the last place and model changes, the tests they affect were run again and passed, and the app builds
- 60 frames per second, 16.6 MB on first load (the limit is 30 MB). Phones load 65 kB
- Placement check: nothing stands on a road, path or doorway
- About 30 buildings were compared by eye with the written video notes, in the running app. The videos were not replayed. The auditorium front was mostly hidden, so it still needs a look

## What is approximate
See [ACCURACY.md](ACCURACY.md), which also lists the photos that would help most.

## Not done
- Two more videos were sampled. Those still marked "to do" in `research/video-notes.md` were not watched
- J1 to J4, Software, English, Physics and Chemistry still have no confirmed building
- South and Karachi University gates are guesses
- Finding the bus pass office has not been tried with real students
- Speed was measured on this Mac only, at 1280 x 720 and on mains power

## Decisions for you
- Are the greener lawns right, or closer to the drier look in the videos?
