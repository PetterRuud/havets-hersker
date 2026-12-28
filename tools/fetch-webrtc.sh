#!/usr/bin/env bash
# Puts Godot's webrtc-native extension (1.2.2, MIT) in addons/webrtc_native, checked against the SHA-256 GitHub
# keeps for the release file. Desktop builds of a game need it; this repository's tests do too. Not kept in git.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=1.2.2-stable
SHA256=98e9446921740d995bd9ca1be48798dc3c2ceed51e044a25ce18b3cff11f56e5
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
zip="$work/webrtc.zip"
curl -fsSL -o "$zip" "https://github.com/godotengine/webrtc-native/releases/download/$VERSION/godot-extension-webrtc_native.zip"
if command -v sha256sum > /dev/null; then got=$(sha256sum "$zip" | cut -d' ' -f1); else got=$(shasum -a 256 "$zip" | cut -d' ' -f1); fi
[ "$got" = "$SHA256" ] || { echo "webrtc-native: checksum mismatch ($got)" >&2; exit 1; }
# GitHub's Windows machines have 7z and no unzip.
if command -v unzip > /dev/null; then (cd "$work" && unzip -q webrtc.zip); else (cd "$work" && 7z x -y webrtc.zip > /dev/null); fi
rm -rf addons/webrtc_native
mv "$work/addons/webrtc_native" addons/
# Godot 4.8 crashes on its way out when it discovers a library during a checkout's first import, so it is told of it before.
mkdir -p .godot
known=.godot/extension_list.cfg
grep -qs webrtc_native "$known" || echo "res://addons/webrtc_native/webrtc_native.gdextension" >> "$known"
echo "webrtc-native $VERSION in addons/webrtc_native"
