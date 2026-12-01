#!/usr/bin/env bash
# Build the signed prototype APK into build/. Usage: tools/build_android.sh
# Needs: Godot 4.5.1 + Android export templates + Android SDK (see game/README.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GODOT="${GODOT:-/opt/tc/Godot_v4.5.1-stable_linux.x86_64}"
cd "$ROOT/game"
# Version code must grow so Android accepts the APK as an update.
CODE=$(git -C "$ROOT" rev-list --count HEAD 2>/dev/null || echo 1)
CODE=$((CODE + 1))
NAME="0.1.$CODE"
sed -i "s/^version\/code=.*/version\/code=$CODE/; s/^version\/name=.*/version\/name=\"$NAME\"/" export_presets.cfg
# Prototype-only signing key (committed on purpose so every build can update the last one).
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$ROOT/game/signing/prototype-only.keystore"
export GODOT_ANDROID_KEYSTORE_RELEASE_USER="lumenproto"
export GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD="lumen-prototype"
mkdir -p "$ROOT/build"
"$GODOT" --headless --path . --import >/dev/null 2>&1 || true
"$GODOT" --headless --path . -s res://tests/run_tests.gd
"$GODOT" --headless --path . --export-release "Android" "$ROOT/build/lumen-reach-prototype.apk"
ls -la "$ROOT/build/lumen-reach-prototype.apk"
echo "Built version $NAME (code $CODE)"
