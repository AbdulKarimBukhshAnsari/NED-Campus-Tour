# NED Campus Tour

An unofficial 3D tour of the NED University main campus that runs in the browser. Walk or cycle around, search for a place and follow the route.

**Status:** in development. See [the plan](docs/PLAN.md), [progress](docs/PROGRESS.md) and [how accurate it is](docs/ACCURACY.md).

## Run it
    cd web
    npm install
    npm run dev

Open the address it prints in a desktop browser. Phones get a light 2D map. Tests: `npx playwright test` (needs Google Chrome).

## What is here
- `data/`: campus layout and places, shared by Blender and the app
- `blender/`: Python scripts that generate the models
- `web/`: the Three.js app
- `research/`: notes and sources

Locations are labelled confirmed, likely or approximate. This project is not affiliated with NED University. Map data © OpenStreetMap contributors.
