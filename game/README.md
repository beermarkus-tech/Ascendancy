# Lumen Reach: Godot prototype

The first digital prototype, for risk question 1: is growing a colony on a hex globe fun by touch? It uses the **v0.2 paper rules**, so digital results compare with paper results.

## Layout
- `sim/`: pure game logic with no rendering. `planet_rules.gd` holds the v0.2 numbers, `planet_game.gd` the rules engine with undo, `goldberg.gd` the hex/pentagon globe (12 pentagons; 42 or 92 tiles), and `planet_gen.gd` the seeded planets.
- `scripts/main.gd`: 3D globe, touch input, drag-to-build preview, HUD and menus.
- `tests/run_tests.gd`: headless tests for geometry and every rule.

## Build (all done in the cloud session)
```bash
tools/build_android.sh     # runs the tests, then exports build/lumen-reach-prototype.apk
```
Toolchain: Godot 4.5.1, the Android export templates, Android SDK build-tools 35, and JDK 17+. There's no Gradle: this is Godot's direct APK export.

**Signing:** `signing/prototype-only.keystore` is committed **on purpose**, so every build installs as an update over the last one. It's for prototypes only and must **never** be used for a store release.

## Install on the tablet
1. Download the APK and tap it. The first time, allow your browser or Files app to "install unknown apps".
2. Updates: download the new APK and tap Install. Your data stays.

## Controls
- One-finger drag spins the globe; pinch zooms.
- Drag a building from the tray onto the globe. Read the yield preview before you let go; red means not allowed.
- Or tap a building, then tap tiles. Tap the building again to stop.
- Long-press a tile for details, or for a preview when a building is selected.
- Undo works within the current cycle. End cycle advances the game; there are 12 cycles.
