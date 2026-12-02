# Art pipeline (no artist: everything is generated from code)

| Piece | How it's made | Source |
|---|---|---|
| Planets | Procedural Godot shaders. Terrain per tile type (forest, lava basalt, ice, dust, dead rock, gold ruin), tile relief, grid lines, drifting clouds, day/dusk atmosphere, and city lights on the night side around your buildings | `game/scripts/main.gd` (`_tile_shader`, `_cloud_shader`, `_atmo_shader`) |
| Ships | Blender 4.5 LTS driven by Python. Modular parts placed on the Shipwright hull grid, rendered with Cycles and exported as glTF into the game | `art/blender/ship_kit.py` → `game/assets/ships/frigate.glb` |
| Alien portraits | Blender metaball sculpting, translucent skin, bioluminescent shader patterns, crest and filaments, rendered with Cycles | `art/blender/lumenwyrm_portrait.py` |

## Reproduce
```bash
BL=/opt/tc/blender-4.5.17-linux-x64/blender
$BL -b -P art/blender/lumenwyrm_portrait.py -- art/renders/lumenwyrm_neutral.png [--preview] [--mood pleased|threatened]
$BL -b -P art/blender/ship_kit.py -- art/renders/ship [--preview]
```
Use `--preview` for a render in a few seconds; the final quality takes about 2–4 minutes on 4 CPU cores.

Art direction comes from `briefs/creative-briefs.html`, which now serves as the in-house style guide.
