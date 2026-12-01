# Working Title: **LUMEN REACH**
### A tablet-first 4X space strategy game in the spirit of *Ascendancy* (1995)

This is a design and production plan for an **original** game. It builds on the *principles* that made *Ascendancy* captivating and fixes the weaknesses that held it back. It does not reuse the original's name, species, art, music, UI or content. See §15, Originality guardrails.

Companion document: [`ascendancy-research.md`](./ascendancy-research.md)

---

## 0. Elevator pitch

> Spin a living star cluster between your fingers. Grow strange worlds tile by tile on glowing globes. Design every ship you fly, part by part, and watch it fight exactly the way you built it. Meet eleven other species, each with its own voice, song and secret, in a dark and beautiful cluster that remembers what you did.

**Platform:** Android tablets and iPad first. The reference test device is a **Samsung Galaxy Tab S10 Ultra** (14.6", 2960×1848). Phone and PC/Steam follow, built from the same codebase.
**Genre:** single-player turn-based 4X, with async multiplayer after launch.
**Session shape:** 15–40 minute play sessions. A full game takes 3–4 hours on a small cluster and 8–12 hours on a standard one.
**Business model:** premium, with no ads, no energy timers and no loot boxes. Paid expansions add new factions.

---

## 1. Design pillars

These five pillars come straight from what made *Ascendancy* loved. Every feature has to serve at least one of them.

| # | Pillar | The *Ascendancy* root | What it means here |
|---|---|---|---|
| **P1** | **The universe is in your hands** | A rotatable 3D cluster map, believed to be the first in a 4X | The cluster, systems and planets are physical objects you touch, spin and pinch. Touchscreens suit this far better than a 1995 mouse did. |
| **P2** | **You author your empire** | Square-by-square planet building and hand-made ship design | Every colony is a small spatial puzzle. Every warship is your own design, and the design is visible in its model and in how it fights. |
| **P3** | **Strange, memorable others** | 21 species, each with its own portrait, music and special power | 12 deeply distinct factions at launch. Each has its own theme music, ship architecture, voice, AI personality and a rule-bending ability. |
| **P4** | **Quiet wonder** | A dark, lonely, melodic atmosphere that reviewers said had "more soul" than its peers | Restraint: deep blacks, jewel-tone light, melancholic melody and sparse sound. Exploring feels like diving into an abyss. |
| **P5** | **Respect the player's time** | Light bureaucracy and approachable depth | No upkeep spreadsheets. The game automates the boring parts and surfaces only the decisions that matter. |

### The original's weaknesses we must fix
| Weakness in *Ascendancy* | Fix in *Lumen Reach* |
|---|---|
| Weak AI: ships idled while being destroyed | A layered AI with real planning, adaptation and personality, built in from day one (§9) |
| Late-game micromanagement grind | Colony Plans (templates), Governors, batch actions and an inbox that only raises real decisions (§10) |
| Clunky diplomacy | Readable attitudes with stated reasons, memory, and proposals that make sense (§8) |
| A confusing 3D map | A readability toolkit: depth cues, lane filters and a flattened "Chart Mode" (§3) |
| Races that played "nearly identical" | Each faction has a rule-bender ability, its own victory flavour and its own AI style (§7) |
| Vague victory conditions | Clear, trackable victory paths, while the mystery lives in the world itself (§11) |
| Combat favoured the biggest hull | Lane mass limits, signature and targeting rules, and role counters keep small hulls useful (§6) |
| Flat sprites when the view rotated | Full real-time 3D for planets, ships and the cluster |

---

## 2. Core loop

```
            ┌──────────── EXPLORE ─────────────┐
            │  scout lanes, reveal systems,    │
            │  find relics & anomalies         │
            ▼                                  │
   COLONIZE & SHAPE ──► RESEARCH ──► DESIGN ──► PROJECT POWER
   place buildings on    unlock new    craft ships    fleets, lanes,
   hex-tiled globes      tiles, parts, from new parts  diplomacy, war
            ▲            oddities                      │
            └──────────── the cluster reacts ◄─────────┘
                  (AI rivals, events, the Unfolding)
```

**Turn structure:** each turn is one **cycle**. On your turn you issue orders: build, research, move fleets, carry out diplomacy. Then you press **End Cycle**, and every faction's orders resolve together, with combat resolved where fleets meet. The AI does its thinking in the background while you play your turn.

**Pacing targets**

| Phase | Cycles | Feel | Target time per turn |
|---|---|---|---|
| Dawn | 1–40 | Exploration and the first colonies; wonder | 10–20 s |
| Expansion | 40–120 | Land grab, first contacts, first designs | 20–45 s |
| Contest | 120–220 | Borders harden, wars and alliances form | 30–60 s |
| Unfolding | 220+ | An endgame crisis and a decisive push toward victory | 30–60 s (kept down by automation) |

---

## 3. The cluster: a star map you can hold (P1)

### 3.1 Structure
- **25–90 star systems**, depending on cluster size, arranged in true 3D as a procedurally generated orrery-like cluster with arms, knots and voids.
- Systems connect through **lanes**, which shape strategy:

| Lane type | Visual | Rule |
|---|---|---|
| **Swift lane** | Bright cyan thread | Fast travel (1–2 cycles) |
| **Deep lane** | Slow, pulsing violet | Long travel (3–5 cycles). Links distant regions. |
| **Narrow lane** | Thin, flickering gold | **Mass limit**: only small and medium hulls can pass, which gives small ships a strategic role |
| **Dormant lane** | Faint dotted line | Closed until a relic or tech wakes it. Creates surprises mid-game. |

- Some lanes are **hidden** until scouted, so exploration always carries a question.
- Lane control technology: **Anchors** seal a lane, **Piercers** force through an anchor, and **Wakers** open dormant lanes.

### 3.2 Touch interaction
| Gesture | Action |
|---|---|
| One-finger drag | Orbit or rotate the cluster, with inertia so it keeps spinning |
| Pinch | Zoom smoothly from the whole cluster down to a system, then into a planet. **One continuous zoom with no loading screens.** |
| Two-finger drag | Pan |
| Tap | Select a system, fleet or lane |
| Double-tap | Fly to and focus on the target |
| Long-press | **Inspect**. A rich info card replaces mouse-hover tooltips. |
| Drag a fleet onto a system | Move order. A ghost path previews the route and ETA in cycles. |

### 3.3 Readability toolkit (fixing "true 3D, perhaps a bit confusing")
- **Depth cues:** fog by distance, size attenuation, and drop-lines from each star to a faint galactic plane grid.
- **Chart Mode:** a one-tap toggle that animates the cluster into a flattened 2D schematic, a metro-map-style lane graph. Every 3D action also works here, and many players will plan in Chart Mode and admire the 3D view.
- **Lens filters:** territory, lane types, threats, resources and unexplored areas.
- **Snap views:** a tap on the compass rose returns you to a canonical angle.
- Faction territory appears as soft volumetric glow around owned systems, not hard borders.

---

## 4. Planets: hex globes you build on (P2)

### 4.1 The globe
- Every planet is a **real 3D sphere** tiled as a hex globe (a Goldberg polyhedron). This is a natural, original evolution of square grids, and it looks beautiful on a sphere.
- Each globe has exactly **12 pentagon tiles**. These are **Nodes**: special sites that hold relics, anomalies or wonder slots. They give every planet a few "jewel" spots to fight over or plan around.
- Planet sizes: Shard (12 tiles), Small (32), Medium (42), Large (72), Titan (92).

### 4.2 Tile types
| Tile | Colour and visual | Bonus |
|---|---|---|
| **Fertile** | Green, soft glow | +Growth for habitat buildings |
| **Forge** | Ember red | +Industry for production buildings |
| **Resonant** | Ice blue | +Insight for research buildings |
| **Plain** | Pale grey | Any building, no bonus |
| **Barren** | Charcoal, unlit | Cannot be built on. Later tech or certain factions convert or use it. |
| **Node** (pentagon) | Gold rim | Special: relics, wonders, anomalies |

**Accessibility:** every tile type also has a distinct **pattern and icon**, so the board never relies on colour alone.

### 4.3 Buildings and adjacency (the modern deepening)
- About 30 building types, grouped into Habitat, Industry, Research, Defense, Orbital and Wonder families.
- **Adjacency synergies** turn every colony into a small puzzle without adding bookkeeping. For example:
  - A *Foundry* next to another *Foundry* gives +1 Industry.
  - A *Lab* touching a *Node* gets +50%.
  - *Habitats* suffer next to heavy industry unless a *Filter Spire* sits between them.
- Placement shows a **live yield preview** while your finger hovers over a tile: green and red numbers float on the neighbouring tiles.
- **Planets visibly change** as you build. City lights spread across the night side, foundries glow, orbital rings appear. Your empire looks the way you built it.

### 4.4 Economy (deliberately lean)
| Resource | Scope | Purpose |
|---|---|---|
| **Growth** | Per planet | Population growth up to a cap set by habitat tiles |
| **Industry** | Per planet | Build speed. This is local, as in the original, so every world matters. |
| **Insight** | Empire-wide | Research |
| **Exotics** | Empire-wide, scarce | Found at Nodes, relics and anomalies. Needed for oddities and wonders. Creates conflict over special places. |

- **No money, no upkeep spreadsheets, no corruption.** This is pillar P5.
- The mid-game tech **Freight Conduits** lets planets share a portion of their Industry along owned lanes. This softens the "dead small colony" problem without removing the identity of local production.

### 4.5 Touch interaction on a planet
- Spin the globe with one finger.
- Drag a building from the bottom **build tray** onto a tile. It snaps into place with a haptic tick and a soft chime.
- Tapping a built tile opens a small radial menu: upgrade, demolish, info.
- Undo works freely within the current turn.
- **"Suggest layout"** asks the colony planner AI (§9) for an optimised placement, shown as ghosted buildings. You can accept them all, accept some, or ignore them.

---

## 5. Research: the Constellation (P2, P3)

- The tech web is drawn as **a constellation in the sky**. Each tech is a star, and discovered techs light up the lines between them.
- About 90 techs in 6 domains: Biosphere, Industry, Physics, Lanes, Xenology and Esoterics.
- **Draw-based discovery:** when you choose what to research, you pick 1 of **3–4 offered techs** in a domain. These are weighted draws from the techs you're eligible for, not the full list. This adds variety between games while still letting you steer.
- **Curiosities** are rare, odd techs with whimsical names and unusual effects. They keep the original's "what on earth is this?" delight, for example *Patient Geometry*, *Borrowed Gravity* and *The Second Shadow*.
- Each faction has **2–3 signature techs** that only it can research.
- Some techs only appear after you **study a relic** or **meet a specific faction**, which ties research to exploration and diplomacy.

---

## 6. Ship design: the centerpiece (P2)

This is the feature people still remember the original for, so it gets the most love here.

### 6.1 The Shipwright
- **Hulls are shaped grids**, not lists of slots:

| Hull class | Grid | Mass | Passes Narrow lanes? | Role |
|---|---|---|---|---|
| Skiff | 2×3 | 1 | ✅ | Scouting, swarming, lane raids |
| Corvette | 3×4 | 2 | ✅ | Escort, interception |
| Frigate | 4×5 irregular | 4 | ✅ | Line combat |
| Cruiser | 5×6 irregular | 8 | ❌ | Fleet backbone |
| Dreadnought | 6×8 irregular | 16 | ❌ | Flagship, siege |
| Leviathan (late) | Faction-shaped | 32 | ❌ | Endgame statement |

- **Parts have shapes** (1×1, 1×2, L-shapes, T-shapes) and you drag them onto the hull grid. Fitting them together is a satisfying spatial puzzle that touch handles very well.
- Each design has two budgets: **Power** (generators supply it, parts consume it) and **Heat** (weapons produce it, radiators remove it). This creates real trade-offs without spreadsheets.
- Part families: Drives, Generators, Radiators, Weapons (Kinetic, Beam, Exotic), Defenses (Plating, Shields, Point-Defense), Sensors, Hangars and **Oddities**.

### 6.2 Oddities: where the personality lives
Oddities are strange devices with tactical rule-breaking effects. Examples, all original:

| Oddity | Effect |
|---|---|
| **Tether Lance** | Drags an enemy ship into your formation's focus range |
| **Mirror Lattice** | Reflects the first beam hit each combat back at its source |
| **Phase Sail** | Lets the fleet skip one lane hop per 10 cycles |
| **Lane Anchor** | Seals the lane the ship sits on until it is destroyed |
| **Quiet Hull** | Invisible to enemy sensors until it fires |
| **Swap Knot** | Swaps the positions of two ships, friend or foe |
| **Choir Beacon** | Turns derelicts and disabled ships into your own salvage |
| **Gravity Seed** | Creates a slowing field that drains enemy movement |

### 6.3 Keeping small and medium hulls viable (fixing "biggest hull wins")
1. **Narrow lanes** are closed to big hulls, so small fleets control a whole network of routes.
2. **Signature:** big hulls are spotted from further away, and some weapons (*Lancers*) do more damage the bigger the target.
3. **Swarm evasion:** small hulls get evasion bonuses when they outnumber their targets.
4. **Cost curve:** hull cost rises faster than hull capacity, so many small ships can match one big one for the same Industry.
5. **Counter triangle:** Kinetic beats Shields, Beam beats Plating, and Exotic ignores both but is power-hungry and scarce.

### 6.4 Visible authorship
- **The 3D model is assembled procedurally from the parts you placed.** Weapons appear where you put them, drives glow at the back, and oddities have unmistakable silhouettes. Each faction supplies its own visual kit for each part, so one design looks different when built by different species.
- You can name each design, pick a paint scheme, and add a hull sigil.
- **Design Codes** let players share designs as short strings or QR codes. The community trades loadouts, which extends the strongest pillar beyond a single game.

### 6.5 Combat
- Combat plays out in the system arena in real 3D. Players **plan in rounds** by dragging movement arrows and tapping targets, then watch the round resolve in a short cinematic of 3–6 seconds.
- **Auto-resolve** shows a predicted outcome bar first ("~75% win, expected losses: 2 skiffs"), so you only play the fights that matter.
- **Formation presets** (screen, spearhead, englobe) cut down on repeated setup.
- Combat is **deterministic given orders**, so a loss always has a readable cause.

---

## 7. Factions: strange, memorable others (P3)

There are **12 factions at launch**, chosen for depth over count. Each one has:
- a **portrait**: an animated 2.5D painted creature with idle motion and reactions
- a **theme** of 60–90 seconds with adaptive stems (see §13)
- a **ship architecture kit** that gives a unique silhouette for every part
- a **rule-bender ability**, either *periodic* (on a visible cycle timer) or *passive*
- 2–3 signature techs
- an **AI personality** (§9)
- a **faction victory flavour** (§11)

| Faction (original) | Concept | Ability | Type |
|---|---|---|---|
| **Sumpwell Accord** | Fungal collective mind | Can build on Barren tiles, and its colonies slowly spread onto adjacent tiles by themselves | Passive |
| **Ixari Cartographers** | Many-eyed archivists | Know every lane, hidden ones included, from the start, and see any fleet travelling a lane they've charted | Passive |
| **Thrennic Driftfolk** | Nomads living in grown ships | Can **uproot** a colony and replant it elsewhere | Periodic (every 60 cycles) |
| **Halcyon Murmur** | Sentient gas clouds | Expel all foreign ships from their territory | Periodic (every 70 cycles) |
| **Oru-Kesh Forgeborn** | Living alloy | Complete any ship under construction instantly | Periodic (every 40 cycles) |
| **Lumenwyrm Deep** | Bioluminescent abyssal serpents | Invisible inside nebulae, and travel Deep lanes at Swift speed | Passive |
| **Pell Archivists** | Tiny scholarly symbionts | Copy one tech from any faction they've met | Periodic (every 50 cycles) |
| **Grashk Brood** | Insectoid hive | Double population growth, but tiles yield 25% less | Passive |
| **The Quiet Tide** | Fluid beings that flow | Swap the positions of any two of their own fleets | Periodic (every 30 cycles) |
| **Veyl Concordants** | Diplomat-empaths | Read AI intentions and get +attitude with everyone. Unique path to the Concord victory. | Passive |
| **Ashwing Kindred** | Moth-like light-eaters | Fully repair all ships and stations | Periodic (every 45 cycles) |
| **Tessellate** | Geometric crystal lattice | Adjacency bonuses are doubled | Passive |

Every ability **changes what you want to do**, not just how much you get. The Driftfolk play a different map game from the Tessellate, who are planet-puzzle maximisers. A visible **ability ring** fills up on the HUD for periodic powers, which gives the game its pulse of anticipation.

---

## 8. Diplomacy: readable, persistent, alive

- **The attitude meter shows its reasons**, for example: "+15 traded techs", "−20 your fleet sits on our border", "−10 you are the leader".
- **Memory:** factions remember broken treaties, past help and betrayals for the whole game.
- **Proposals:** open borders, research pact, defense pact, lane rights, tribute, joint war, and *Concord* (a peace federation).
- **Diplomatic scenes** are short, full-screen meetings: the faction's portrait, its theme playing, and a voice made of **constructed alien vocal sounds** with subtitles. Each meeting feels like an event.
- AIs **make their own proposals**, form coalitions against a runaway leader, and explain their requests ("Your Lumenwyrm neighbours frighten us. Shall we stand together?").

---

## 9. AI: the biggest upgrade

The goal is opponents that feel **intentional, adaptive and characterful**, and that are beaten by better play rather than exploited.

### 9.1 Architecture: layered decision-making
| Layer | Technique | Responsibility |
|---|---|---|
| **Strategic** | Goal-oriented planner with utility scoring and personality weights | Expand, tech, militarise or ally. Picks a victory path and reconsiders it every N cycles. |
| **Operational** | Influence maps over the **lane graph** (threat, value, opportunity) | Where to send fleets, which chokepoints to hold, when to anchor lanes |
| **Tactical (combat)** | Monte-Carlo Tree Search over the deterministic combat simulator, with a time budget | Focus fire, use oddities, retreat sensibly. **Never sits idle while being destroyed.** |
| **Colony planner** | Local search (simulated annealing) over tile placement | Good layouts. The same engine powers the player's "Suggest layout". |
| **Shipwright** | Evolutionary search plus counter-modelling | Designs ships and **adapts to the player's observed designs**. If you rely on beams, they add plating. |
| **Diplomat** | Utility, trust and memory model | Treaties, grievances, coalitions, explanations |

### 9.2 Personality
Each faction's AI has trait weights (aggression, curiosity, greed, loyalty, patience, risk). Two AIs of the same faction can still differ through small random variance and their own "temperament".

### 9.3 Difficulty without cheating
- The difficulty tiers (*Wanderer*, *Navigator*, *Admiral*, *Ascendant*) scale **search depth, planning horizon and coordination** first.
- Optional resource bonuses exist only at the top tier and are **labelled openly**.

### 9.4 How we make sure it's good
- A **headless deterministic simulation** lets AIs play thousands of self-play games every night in CI.
- **AI ladder:** each new AI build has to beat the previous one with ≥55% win rate before it merges.
- **Exploit hunting:** scripted "cheese" strategies (lane anchor spam, skiff swarms) run against the AI as regression tests.
- **Turn-time budget:** ≤ 2 s of AI compute per turn on a mid-range tablet. The AI mostly runs during the player's turn on a worker thread.

---

## 10. The late game: no more micromanagement grind (P5)

| Tool | What it does |
|---|---|
| **Colony Plans** | Save a layout pattern (for example "Forge world" or "Research jewel") and apply it to any planet. The planner adapts it to that globe's tiles. |
| **Governors** | Delegate a planet or sector with a priority (Growth, Industry, Insight, Defense). They follow your Colony Plans. |
| **Batch orders** | "Build Shield Array on every colony bordering the Halcyon" in one action |
| **Standing fleet orders** | Patrol, guard a lane, auto-reinforce from a shipyard |
| **The Inbox** | Each turn shows **only decisions that need you**: idle shipyards, first contacts, threats, finished research. Everything else is summarised. |
| **Ship auto-upgrade** | When better parts arrive, "Refit to latest pattern" updates a whole class of ships |

**Design rule:** after cycle 150, an average turn should need **≤ 5 deliberate decisions**.

---

## 11. Victory and the long arc

### 11.1 Clear, trackable victory paths
| Victory | Condition | Tracked on |
|---|---|---|
| **Dominion** | Control 60% of the cluster's populated systems, or eliminate every rival | The Victory panel |
| **Concord** | Bring every surviving faction into a shared peace federation that holds for 30 cycles | The Victory panel |
| **Ascension** | Research the final Esoterics tech and build the **Lumen Engine** wonder on a Node | The Victory panel |
| **Revelation** | Solve the cluster's mystery (§11.2) by gathering all relic shards and finishing the final act | The Victory panel |

Each faction gets a **flavour bonus** toward one path, but every path is open to everyone.

### 11.2 The mystery layer: wonder that lasts
- Every cluster hides an **ancient Relic Network**: ruins at planet Nodes, derelict megastructures and dormant lanes.
- Gathering **relic shards** reveals one of **4 cluster storylines** at launch (more come with expansions), chosen by the seed. Each storyline has its own events, reveals and final act. For example, the cluster turns out to be a garden someone is coming back to tend, a prison, or a single sleeping organism.
- This gives exploration a long-term payoff and gives replay a "what is it *this* time?" hook.

### 11.3 The Unfolding: an endgame that climaxes instead of deflating
Around cycle 200–250, the cluster's storyline escalates into a crisis: an awakening, an incursion or a collapse of the lane network. Factions have to respond, re-ally or race. The leader becomes a target, and the game ends with a peak instead of a slow mop-up.

---

## 12. Art direction: "Bioluminescent Abyss" (P4)

### 12.1 Mood
Space should feel like **the deep ocean at night**: vast black, where life and light are rare and precious. Every light source means something.

### 12.2 Visual pillars
- **Palette:** a near-black blue base (#05070D to #0B1020). Jewel-tone light carries meaning: cyan lanes, ember forges, ice research, gold relics, and each faction's signature hue.
- **Diorama quality:** systems feel like **lit miniatures** in a dark display case, with rim lighting, soft bloom and shallow depth-of-field when zoomed in.
- **Planets:** shader-driven procedural globes with atmospheric scattering, clouds, oceans and city lights. The hex tiles appear as a glowing overlay when you're building and fade out when you're admiring.
- **Ships:** modular kitbashed meshes built from the parts you placed, with emissive accents. Each faction looks organic and distinct: grown coral hulls, alloy lattices, gas bladders.
- **Aliens:** hand-painted, **genuinely strange** designs that are not humanoids in costume. They are animated with 2.5D rigging (Live2D-style or a lightweight 3D rig) and use breathing, blinking and pulsing for subtle life.
- **UI:** a dark smoked-glass console with fine luminous linework and slightly organic curves. It should feel like **piloting an instrument, not filling in a spreadsheet**. Use a readable humanist sans for UI text and a distinctive display face for titles.

### 12.3 Tablet rendering targets
- Target devices: Android tablets with Snapdragon 8 Gen 1 / Dimensity 9000 or equivalent and newer (reference: **Galaxy Tab S10 Ultra**, Dimensity 9300+); iPad with A14 or M1 and newer.
- Lay out for both a 14.6" 16:10 Android tablet and an 11" iPad, and test on a mid-range Android tablet as the minimum spec.
- 60 fps for UI and map interaction, with a 30 fps fallback for heavy combat on lower devices.
- GPU instancing for stars and ships, LODs for ships and planets, baked lighting for portraits.
- **Battery Saver mode:** 30 fps, reduced bloom, and the render loop pauses when idle.
- Thermal monitoring that adjusts quality dynamically.

---

## 13. Audio direction (P3, P4)

### 13.1 Music
- **Brief for the composer:** *"Melodic, lonely, spacious. Ambient electronic pads meet solo instruments with a hint of western-epic melancholy: reverb-drenched guitar, a distant voice, a slow cello. Beautiful, never busy."*
- **The main cluster score** is adaptive and layered. It thins out when you're exploring and gains tension stems near threats.
- **One theme per faction (12):** 60–90 s, with **Calm, Tense and War stems**. Each faction's theme plays at first contact, in diplomacy scenes, and when you view its territory.
- **Leitmotif weaving:** as you meet factions, fragments of their motifs **weave into the cluster score**, so the soundtrack of each game reflects who you've met.
- A **Jukebox** in the Xenoarchive (§14) unlocks each faction's theme once you meet it.

### 13.2 Sound design
- **Sparse and tactile.** UI sounds are soft glass, chimes and woody ticks. Each building family has its own placement chime.
- **Alien voices** are constructed languages built from processed animal sounds and granular synthesis, distinct for each faction.
- **Combat** uses weighty but restrained impacts. Oddities each get a **signature sound** that players learn to recognise.
- **Haptics** are paired with audio for tile snaps, part fitting, lane jumps and ability triggers.

---

## 14. Why players come back (retention without manipulation)

| Hook | Mechanism |
|---|---|
| **Authored empires** | Planet puzzles and ship design, so every game produces things *you* made |
| **Variety** | 12 factions × 4 storylines × procedural clusters × draw-based tech |
| **Collection** | **Xenoarchive**: a codex of factions, portraits, music, oddities, relics and storyline lore. Purely cosmetic and lore unlocks, filled by playing. |
| **Mastery** | A strong AI that adapts, difficulty tiers, and faction-specific achievements |
| **Community** | Ship **Design Codes**, shared seeds, and a **weekly challenge cluster** with a fixed seed, faction and leaderboard by cycle count |
| **Pick-up-and-play** | Instant resume, a "while you were away" summary, and cloud saves across devices |
| **Later: multiplayer** | Async play-by-cycle with friends, and pass-and-play hotseat |

**Explicitly excluded:** energy systems, daily login rewards, loot boxes and pay-to-win. This respects pillar P5 and the original's spirit.

---

## 15. Originality guardrails

- No names, species, characters, art, music, UI layouts or text from *Ascendancy* or any other existing game.
- We take **principles**: 3D tangible map, per-planet tile building, modular ship design, distinct species with audiovisual identity, and quiet atmosphere. These are genre-level ideas, expressed here in original ways: hex globes with Nodes, shaped part grids, lane mass limits, the Relic Network, adaptive leitmotifs.
- All factions, oddities, techs and storylines here are original, and legal and IP review is scheduled before the vertical slice is shown publicly.

---

## 16. Touch UX specification

### 16.1 Layout (landscape primary)
```
┌──────────────────────────────────────────────────────────────┐
│ [Insight ▸ tech]   [Exotics]   [Cycle 87]   [Victory]  [≡]   │ ← thin top bar
│                                                              │
│                                                              │
│               3D VIEW (cluster / system / planet)            │
│                                                              │
│  [Lens]                                                      │
│  [Chart]                                        [Inbox ③]    │
│  [⌖ snap]                                                    │
│ ┌────────────── context dock (drawer, swipe up) ───────────┐ │
│ │ build tray / fleet cards / part palette                  │ │
│ └──────────────────────────────────────────────────────────┘ │
│ [◉ ability ring]                               [ END CYCLE ] │ ← thumb zones
└──────────────────────────────────────────────────────────────┘
```
- Primary actions sit in the **bottom corners** (the thumb zones). End Cycle is a big button at bottom right, and the ability ring is at bottom left.
- Touch targets are at least **44 pt**. Nothing depends on hover. **Long-press is "inspect" everywhere.**
- **Undo** is always available within the current turn.
- **Radial menus** for context actions on a selected object, opened with a long-press and released onto an option.
- **Apple Pencil and stylus:** precise part placement and drawing fleet paths. Optional.
- **Portrait mode:** supported for planet building and diplomacy, which are relaxed "couch" moments. Map play stays landscape.
- **Phone layout** (post-launch): the same scenes with the dock collapsed into tabs.

### 16.2 Onboarding
- A **guided first game** on a small seed with an *Ixari*-style "know the lanes" faction, so the map is easy to read.
- Systems are introduced in order: explore → colonise → build → research → design → fight → diplomacy, each taught by doing.
- Contextual **"Why?" cards** on long-press explain any number in the game.

### 16.3 Accessibility
- Colour-blind safe palettes, with pattern and icon redundancy on all tiles and lanes.
- Scalable text (100–200%), reduced-motion mode, and haptics on or off.
- Optional one-handed mode that mirrors the UI for left-handed players.
- VoiceOver and TalkBack labels on all UI. Full map screen-reader play is a stretch goal.

---

## 17. Technical architecture

### 17.1 Engine recommendation: **Unity 6 (URP)**
- Mature iOS and Android toolchain, strong mobile 3D performance, a large hiring pool, and an easy route to PC and console later.
- Alternative: **Godot 4** if licensing or openness matters more. It is viable, but expect more mobile 3D optimisation work.

### 17.2 Simulation core separate from presentation
```
┌──────────────────────────────┐     ┌────────────────────────────┐
│  LumenSim (pure C# library)  │     │  Unity presentation layer  │
│  • deterministic game state  │◄────│  • rendering, input, audio │
│  • commands → resolution     │────►│  • reads state snapshots   │
│  • combat simulator          │     │  • issues commands         │
│  • AI (all layers)           │     └────────────────────────────┘
│  • no engine dependencies    │
└──────────────────────────────┘
        ▲               ▲
        │               └── Headless runner: AI self-play, CI tests, balance sims
        └── Saves = seed + command log + periodic snapshots (tiny, replayable)
```
- **Determinism** (fixed-point maths or carefully controlled floats, seeded RNG) makes possible replays, async multiplayer, bug reproduction and AI self-play.
- **Data-driven content** (JSON/YAML definitions for techs, parts, buildings and factions) speeds up balancing and opens the door to modding on PC.
- **Localisation from day one:** English, German, French, Spanish, Japanese, Korean, Simplified Chinese and Brazilian Portuguese.
- **Cloud saves** via iCloud or Google Play Games, and later cross-platform via our own lightweight account.
- **Opt-in privacy-respecting telemetry** for balance only: tech pick rates, faction win rates, average decisions per turn.

---

## 18. Content scope

| | **Vertical Slice** | **Launch (1.0)** | **Post-launch** |
|---|---|---|---|
| Factions | 3 | 12 | +3 per expansion |
| Cluster storylines | 1 | 4 | +1–2 per expansion |
| Techs | ~30 | ~90 | +15 per expansion |
| Buildings | ~12 | ~30 | +6 |
| Ship parts / oddities | ~20 / 4 | ~60 / 16 | +12 / +4 |
| Victory paths | Dominion | All 4 | Faction-specific variants |
| Modes | Single-player | Single-player, weekly challenge | Async multiplayer, hotseat, phone, PC |

---

## 19. Production plan

Assumed team: a small studio of **10–14 people** at peak.

| Phase | Duration | Goal | Exit criteria |
|---|---|---|---|
| **0. Concept** | 2 months | Pillars, paper prototype of planet and ship puzzles, art and music targets | A paper prototype is fun. Art target frame and one faction theme approved. |
| **1. Prototype** | 3 months | Answer the **three big risk questions** (below) on real tablets | Every question answered "yes" in playtests with ≥ 15 testers |
| **2. Vertical Slice** | 5 months | Full loop with 3 factions, a small cluster, AI v1, final-quality art and audio for one faction | 2-hour session playtests: ≥ 70% want to keep playing |
| **3. Production** | 10–12 months | All launch content, AI v2 and v3, late-game tools, storylines, localisation | Content complete. AI ladder passes. Perf targets met on min-spec. |
| **4. Beta** | 3 months | TestFlight / Play beta with 1–3k players, balance, polish | Crash-free ≥ 99.5%. Turn-time and retention targets met. |
| **5. Launch and live** | Ongoing | Launch, weekly challenges, patches, first expansion at about 6–9 months | |

**Total to launch: about 23–25 months.**

### The three big prototype questions
1. **Is building on a hex globe fun by touch?** Can players place buildings precisely while the globe spins, and does the adjacency puzzle hold their attention?
2. **Is shaped-part ship design fun by touch?** Does fitting parts feel like crafting rather than inventory management? Do players care about their designs?
3. **Is a 3D cluster readable and pleasurable on a 10–11" screen?** Can players plan routes quickly, with and without Chart Mode?

### Team composition at peak
Creative director/designer, systems designer, AI engineer (×2), gameplay engineers (×2), tools and build engineer, technical artist, 3D artist (ships, planets), 2D concept and portrait artist, UI/UX designer, composer and sound designer (contract), producer, QA (contract, scaling up in beta).

---

## 20. Key risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The AI isn't good enough, the original's main failure again | Medium | High | Deterministic sim from day one, 2 AI engineers, a self-play ladder in CI, exploit regression tests |
| 3D map unreadable on tablets | Medium | High | Chart Mode, lens filters, prototype question #3, early usability tests |
| Late-game turns get slow | High | High | Decision budget rule (≤ 5 per turn), automation tools, Inbox, telemetry |
| Tablet performance and thermals | Medium | Medium | Min-spec device lab from prototype onward, Battery Saver mode, dynamic quality |
| Factions feel samey | Low–Medium | High | Rule-bender abilities, per-faction AI and victory flavour, balance sims to confirm distinct play patterns |
| Premium mobile market is small | Medium | Medium | Ship PC/Steam soon after mobile, target the strategy-gamer audience, highlight "no IAP" |
| Scope creep | High | Medium | Locked content tables (§18), and new ideas are triaged into the expansion backlog |

---

## 21. Success metrics

| Metric | Target |
|---|---|
| Day-7 retention (premium) | ≥ 35% |
| Average session length | 20–40 min |
| Players who finish at least one full game | ≥ 45% |
| Games in which players build at least one **custom ship design** | ≥ 85% (validates pillar P2) |
| Design Codes shared per 1,000 players per week | ≥ 50 (community health) |
| Median turn time after cycle 150 | ≤ 60 s |
| AI-related negative store reviews | < 5% of negative reviews |

---

## 22. Next steps

1. Approve the pillars and the working title. Change the name freely; *Lumen Reach* is only a placeholder.
2. Build a **paper prototype** of the hex-globe planet puzzle and the shaped-part shipwright. Cheap, and both can be tested this month.
3. Commission an **art target frame** (one system, one planet and one faction's ship at final quality) and a **one-minute faction theme demo**.
4. Spin up the **LumenSim** repository skeleton: deterministic core, a command log and a headless runner.
5. Start prototype 1: a hex globe with touch placement in Unity on an Android tablet (Galaxy Tab S10 Ultra).

**Status:** paper prototypes for Q1 and Q2 are in `prototypes/paper/`. A browser prototype for Q3, the 3D cluster, is in `prototypes/starmap/`.
