# What makes the campus look real
Target: an architectural visualisation that could pass for a photo at a glance. Not a cartoon: no outlines, candy colours or heavy glow.
Ranked by visual gain against cost on an 8 GB M2 at 1280x720. Floor: 40 FPS. Gain and cost are judgements unless a number is given.

| # | Improvement | Gain | Cost | State |
|---|---|---|---|---|
| 1 | One physical sky that also gives the sun colour, ambient light, haze and reflections | High | Low | Done |
| 2 | Filmic curve, exposure and white balance that follow the light; muted colours | High | Very low | Done |
| 3 | Pale, dusty air and distance haze in the colour of the sky behind it | High | Low | Done |
| 4 | Bounce light from the ground, so walls in shade stay readable | High | Very low | Done |
| 5 | Ambient occlusion: small scale on screen, large scale from a map of the buildings | High | Medium | Done |
| 6 | Two shadow maps: sharp to 17 m, wide to 115 m, drawn in turns | High | Medium | Done |
| 7 | Surfaces with wear, dust and bumps | High | Medium | Surfaces work |
| 8 | Real proportions and cloth for people, real leaves on trees | High | High | Surfaces and landmark work |
| 9 | Soft moving clouds, and their shadows on the ground | Medium | Low | Done |
| 10 | Street light pools, lit windows, moon and stars | Medium | Low | Done |
| 11 | Shadows that get softer with distance from what casts them | Medium | Medium | Later |
| 12 | Temporal anti-aliasing for leaves, fences and wires | Medium | Medium | Later |
| 13 | Light bouncing between walls (baked light maps from Blender) | High | High, bigger download | Later |
| 14 | Reflections of the buildings opposite in windows | Medium | Medium | Later |
| 15 | Rain with wet roads | Low, Karachi is mostly dry | Medium | Later |
| 16 | Bloom, lens flare, depth of field | Negative | Medium | Not wanted |

## How the light works
- `atmosphere.ts` computes light scattering on the processor (method of Hillaire, 2020): clean air, dust and ozone. The result is a 32 x 32 picture of the sky, redrawn in about 4 ms when the sun has moved. The graphics card only looks colours up.
- The positions of the sun and moon are computed for Karachi (24.93 N, 67.11 E). Presets find the time today when the sun is at a chosen height, so they fit every season.
- `sky.ts` adds up the same picture to get the light on a wall facing each way. Every lit material receives it without changes.
- `night.ts` paints a map of the campus from above: how open the sky is, and where street light falls. Lamps are all objects or materials whose name contains "lamp"; the four nearest are also real lights.
- `view.ts` adds screen-space ambient occlusion at half size. `tone.ts` turns light into screen colours. `quality.ts` steps down when frames are slow.
- Signs and the route keep the same brightness at every time of day (`steady` in `tone.ts`).

## Sources
- S. Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique", 2020: https://diglib.eg.org/handle/10.1111/cgf14050
- three.js r188 source: `SkyMesh`, `GTAONode`, `CSMShadowNode`, AgX tone mapping
- three.js WebGPU renderer manual: https://threejs.org/manual/en/webgpurenderer
