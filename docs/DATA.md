# Shared data contract
Everything (Blender, 3D world, 2D map, search, routes, tests) reads these files. Change this document before changing a format.

## Coordinates
- Units are metres. Origin: lat 24.9327211, lon 67.1134025.
- `x` is east, `y` is north: `x = (lon-lon0)*111320*cos(lat0)`, `y = (lat-lat0)*110574`.
- Blender uses X east, Y north, Z up. glTF export (Y up) gives three.js `X = x`, `Y = height`, `Z = -y`.
- Models are exported in campus coordinates, so the app loads them without moving them.

## data/layout.json
    {
      "meta": {"origin": {"lat":0,"lon":0}, "attribution": "...", "updated": "YYYY-MM-DD"},
      "boundary": [[x,y], ...],
      "buildings": [{"id":"library","name":"...","kind":"landmark|department|lecture|food|mosque|service|hostel|other",
        "footprint":[[x,y],...], "levels":2, "height":8,
        "entrances":[{"id":"library-main","x":0,"y":0,"node":"n12"}],
        "confidence":{"position":"confirmed|likely|approximate","look":"confirmed|likely|approximate"},
        "sources":["url or osm:way/123"], "note":""}],
      "roads": [{"id":"r1","kind":"road|path","width":6,"points":[[x,y],...]}],
      "gates": [{"id":"gate-main","name":"...","x":0,"y":0,"node":"n1","confidence":"..."}],
      "areas": [{"id":"ground","kind":"grass|sports|parking|plaza","polygon":[[x,y],...]}],
      "graph": {"nodes":[{"id":"n1","x":0,"y":0}], "edges":[["n1","n2"]]}
    }
Footprints are counter-clockwise and not repeated at the end. Buildings must not overlap each other or roads. Graph edges must not cross buildings. Every entrance and gate has a graph node. `gate-ku` is the one gate outside `boundary`: a road whose id ends in `-lane` leads to it. `isphahani-road` is only there to be seen and is not on the graph.
`confidence.position` is about the name and place. `confidence.look` is about the 3D model: `confirmed` or `likely` when it follows video of that building (`research/looks.json`), `approximate` when it is a typical campus building.

## data/places.json
    {
      "places": [{"id":"registrar-academic","name":"...","aliases":["..."],"type":"department|office|lab|classroom|food|service|other",
        "buildingId":"admin-block or null","floor":null,"room":null,"confidence":"confirmed|likely|approximate",
        "sources":["..."],"checked":"YYYY-MM-DD","note":""}],
      "tasks": [{"id":"submit-documents","title":"...","keywords":["..."],"placeId":"registrar-academic","bring":[],"note":"","sources":["..."]}],
      "firstDay": ["place ids in walking order"]
    }
Unknown floors, rooms and buildings are `null`. Never guess them.

## Models
`web/public/models/<building-id>.glb`, `environment.glb`, `bike.glb`. The top object of each model is named after its ID.
