# Starmap prototype (risk question 3)

**Question:** Is a rotatable 3D star cluster readable and enjoyable on a tablet, and does a flattened Chart Mode help?

`index.html` is a single-page Three.js (r128) prototype. Open it in Chrome on the tablet. The published copy is a private claude.ai artifact.

## What's in it
- A generated cluster of 48 systems with four lane types (Swift, Deep, Narrow, Dormant), four factions with territory glow, and two fleets. The Battle group is heavy and can't use Narrow lanes.
- Touch controls:
  - one-finger drag rotates (in Chart Mode it pans)
  - pinch zooms
  - two-finger drag pans
  - tap selects a star
  - double-tap flies to it
  - long-press inspects it
  - dragging a fleet icon onto a star plans a route and sends the fleet
- Depth cues: fog, drop-lines to a polar floor grid, and labels that fade with distance.
- **Chart Mode** animates the cluster into a flat, relaxed 2D map. **Lenses** switch between Normal, Territory and Lanes.
- **Test**: 8 timed tasks. Each of 4 task types appears once in 3D and once in Chart Mode, in random order:
  - fastest route
  - count the lanes at a star
  - find a border system
  - find a Deep lane

  The results screen compares the two views, asks 3 quick ratings, and produces a text summary to copy and send back.

## Running a session
1. Explore freely for 2–3 minutes, without explaining anything.
2. Press **Test** and run all 8 tasks.
3. Copy the summary from the results screen and paste it into `results/` (one file per tester) or send it over.

Decision rule: if 3D is much slower or less accurate than Chart Mode but rated as more enjoyable, keep 3D for atmosphere and make Chart Mode the default planning view. If 3D is slower *and* not rated as more enjoyable, simplify the 3D presentation.

## Results log

| Date | Tester / device | Test version | Avg 3D | Avg Chart | Accuracy 3D / Chart | Ratings (enjoy / find / chart) |
|---|---|---|---:|---:|---|---|
| 2026-12-01 | Tester 1 · Galaxy Tab S10 Ultra (in-app browser) | v1 | 6.8 s | 13.5 s | 3/4 · 3/4 | 5 / 5 / 3 |

**Tester 1 notes:**
- 3D was faster and rated highly. Chart Mode was only rated "useful" at 3.
- *Border system* failed in **both** views with 3 wrong taps each. Likely causes: star colours (spectral class) resembling faction colours, faction borders not being visible, and an ambiguity about dormant lanes.
- v1 didn't balance task order: 3 of 4 task types were seen in Chart Mode first, which favours 3D through practice.

**Changes in test v2:**
- Counterbalanced order: each task type is seen once early and once late, and each view goes first for half the types.
- Wrong taps explain themselves ("Velven is Halcyon, not Ixari") and are logged in the summary.
- The Territory lens tints stars by owner and draws lanes between factions in white.
- The border prompt now says "open lane (not dormant)".
