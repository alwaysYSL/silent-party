#!/usr/bin/env bash
# Build APK Android (release, ditandatangani keystore project).
# Kebutuhan: Godot 4.4.1 + export templates, Android SDK (build-tools 34), JDK 17.
# Variabel yang bisa di-override: GODOT, ANDROID_HOME, JAVA_HOME.
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="${GODOT:-godot}"
: "${ANDROID_HOME:?set ANDROID_HOME ke folder Android SDK}"
: "${JAVA_HOME:?set JAVA_HOME ke JDK 17}"

# Editor settings berisi path SDK/JDK (dibaca Godot saat export)
CFG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/godot"
mkdir -p "$CFG_DIR"
cat > "$CFG_DIR/editor_settings-4.4.tres" <<CFG
[gd_resource type="EditorSettings" format=3]

[resource]
export/android/android_sdk_path = "$ANDROID_HOME"
export/android/java_sdk_path = "$JAVA_HOME"
CFG

# Keystore: dipakai ulang di setiap build supaya APK baru bisa di-install
# menimpa versi lama tanpa menghapus save game.
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$PWD/tools/keystore/silentparty-debug.keystore"
export GODOT_ANDROID_KEYSTORE_RELEASE_USER="silentparty"
export GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD="silentparty"
export GODOT_ANDROID_KEYSTORE_DEBUG_PATH="$GODOT_ANDROID_KEYSTORE_RELEASE_PATH"
export GODOT_ANDROID_KEYSTORE_DEBUG_USER="silentparty"
export GODOT_ANDROID_KEYSTORE_DEBUG_PASSWORD="silentparty"

mkdir -p build
"$GODOT" --headless --import
"$GODOT" --headless --export-release "Android" build/silent-party.apk
ls -lh build/silent-party.apk
