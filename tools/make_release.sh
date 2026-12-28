#!/usr/bin/env bash
# Exports the game for Windows, macOS and Linux and packs the three downloads of a release in builds/release:
#
#   tools/make_release.sh            # a trial
#   tools/make_release.sh v1.0.0     # for that tag: it must be the version in project.godot, and LICENSE and CREDITS.md must be there
#
# Beside the program in each lie recomplauncher.json, the license, the credits and the licenses of what the game is
# made with. GODOT may point at another Godot binary; it needs the export templates of its version.
# .github/workflows/release.yml runs this on Linux; the Mac app is signed afterwards (tools/sign_macos.sh).
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="${GODOT:-/Applications/Godot.app/Contents/MacOS/Godot}"
TAG="${1:-}"

version=$(sed -n 's/^config\/version="\(.*\)"$/\1/p' project.godot)
[ -n "$version" ] || { echo "project.godot has no config/version" >&2; exit 1; }
if [ -n "$TAG" ] && [ "$TAG" != "v$version" ]; then
	echo "The tag is $TAG, but config/version in project.godot says $version" >&2
	exit 1
fi
beside=(recomplauncher.json)
for file in LICENSE CREDITS.md; do
	if [ -f "$file" ]; then
		beside+=("$file")
	elif [ -n "$TAG" ]; then
		echo "A release needs $file" >&2
		exit 1
	else
		echo "warning: there is no $file yet, so this can only be a trial" >&2
	fi
done

[ -d addons/webrtc_native ] || tools/fetch-webrtc.sh
rm -rf builds/release
work=builds/release/work
mkdir -p "$work/windows" "$work/macos" "$work/linux" "$work/beside/licenses"
"$GODOT" --headless --path . --import > "$work/import.log" 2>&1 || { tail -20 "$work/import.log" >&2; exit 1; }

# The presets' names, and where each program goes.
export_game() {
	"$GODOT" --headless --path . --export-release "$1" "$2" > "$work/$1.log" 2>&1 || true
	if [ ! -s "$2" ] || grep -q "^ERROR\|SCRIPT ERROR" "$work/$1.log"; then
		grep -A2 "ERROR" "$work/$1.log" | head -40 >&2
		echo "The export for $1 failed" >&2
		exit 1
	fi
}
export_game Windows "$work/windows/Havets Hersker.exe"
export_game macOS "$work/macos/Havets Hersker.zip"
export_game Linux "$work/linux/HavetsHersker.x86_64"

cp "${beside[@]}" "$work/beside/"
licenses="$work/beside/licenses"
"$GODOT" --headless --path . -s tools/godot_license.gd -- "$PWD/$licenses/Godot.txt" > /dev/null
[ -s "$licenses/Godot.txt" ] || { echo "Godot's license was not written" >&2; exit 1; }
for file in addons/webrtc_native/LICENSE.*; do cp "$file" "$licenses/${file##*LICENSE.}.txt"; done
cp addons/rendezvous/LICENSE "$licenses/godot-rendezvous.txt"
cp src/original/sharp/repaint_license.txt "$licenses/Real-ESRGAN.txt"
cp assets/fonts/*-OFL.txt "$licenses/"

name="$PWD/builds/release/HavetsHersker-v$version"
cp -R "$work/beside/." "$work/windows/"
(cd "$work/windows" && zip -X -q -r "$name-Windows-x64.zip" .)
cp "$work/macos/Havets Hersker.zip" "$name-macOS-universal.zip"
(cd "$work/beside" && zip -X -q -r "$name-macOS-universal.zip" .)
cp -R "$work/beside/." "$work/linux/"
chmod 755 "$work/linux/HavetsHersker.x86_64"
# Nobody's name as the owner, and nothing of a Mac's own beside the files.
if tar --version | grep -q GNU; then plain=(--owner=0 --group=0); else plain=(--uid 0 --gid 0 --no-xattrs --no-mac-metadata); fi
tar -C "$work/linux" "${plain[@]}" -czf "$name-Linux-x64.tar.gz" $(ls "$work/linux")

# What a player, RecompLauncher and the licenses need is in all three, and the version is the project's.
has() {
	case "$1" in *.zip) unzip -Z1 "$1" ;; *) tar -tzf "$1" ;; esac > "$work/list.txt"
	for file in "${@:2}"; do
		grep -qxF "$file" "$work/list.txt" || { echo "${1##*/} has no $file" >&2; exit 1; }
	done
}
all=("${beside[@]}" licenses/Godot.txt licenses/webrtc-native.txt licenses/libdatachannel.txt licenses/godot-rendezvous.txt licenses/Real-ESRGAN.txt licenses/EBGaramond-OFL.txt)
app="Havets Hersker.app/Contents"
library=libwebrtc_native.macos.template_release.universal
has "$name-Windows-x64.zip" "Havets Hersker.exe" libwebrtc_native.windows.template_release.x86_64.dll "${all[@]}"
has "$name-macOS-universal.zip" "$app/MacOS/Havets Hersker" "$app/Frameworks/$library.framework/$library.dylib" "${all[@]}"
has "$name-Linux-x64.tar.gz" HavetsHersker.x86_64 libwebrtc_native.linux.template_release.x86_64.so "${all[@]}"
unzip -p "$name-macOS-universal.zip" "$app/Info.plist" | tr -d '\n\t' | grep -q "<key>CFBundleShortVersionString</key><string>$version</string>" \
	|| { echo "The Mac app does not say it is version $version" >&2; exit 1; }
rm -rf "$work"
ls -l builds/release
