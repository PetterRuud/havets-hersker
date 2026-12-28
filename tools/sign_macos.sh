#!/usr/bin/env bash
# Signs the Mac app with a Developer ID certificate, has Apple check it (notarize) and puts Apple's answer into it, so
# that it opens like any other app. The file is the one tools/make_release.sh packs, and the signed one replaces it:
#
#   SIGN_IDENTITY=... NOTARY_KEY_FILE=... NOTARY_KEY_ID=... NOTARY_ISSUER_ID=... tools/sign_macos.sh HavetsHersker-v...-macOS-universal.zip
#
# SIGN_IDENTITY    the Developer ID Application certificate in the keychain: its SHA-1 or its full name
# NOTARY_KEY_FILE  a key of the App Store Connect API (.p8), with its NOTARY_KEY_ID, and NOTARY_ISSUER_ID for the key of a
#                  team (that of a person has none). Without it the app is signed but not notarized, and macOS still warns.
#
# Needs a Mac. .github/workflows/release.yml does it for a release. From Sea Legends, after Open Fire.
set -euo pipefail

[ $# -eq 1 ] && [ -f "$1" ] || { echo "usage: tools/sign_macos.sh <HavetsHersker-v...-macOS-universal.zip>" >&2; exit 2; }
: "${SIGN_IDENTITY:?SIGN_IDENTITY names the Developer ID Application certificate}"
tools=$(cd "$(dirname "$0")" && pwd)
zip="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

ditto -x -k "$zip" "$work/stage"
app="$work/stage/Havets Hersker.app"
[ -d "$app" ] || { echo "$zip has no Havets Hersker.app" >&2; exit 1; }

# First the library for play by code, then the app around it, with the hardened runtime and Apple's time stamp, which
# notarizing asks for. No entitlements: one team signs both, so the app may load the library without them.
for code in "$app"/Contents/Frameworks/*; do
	codesign --force --timestamp --options runtime --sign "$SIGN_IDENTITY" "$code"
done
codesign --force --timestamp --options runtime --sign "$SIGN_IDENTITY" "$app"
codesign --verify --strict --deep --verbose=2 "$app"
"$tools/check_app.sh" "$app/Contents/MacOS/Havets Hersker"

if [ -z "${NOTARY_KEY_FILE:-}" ]; then
	echo "Signed, not notarized: NOTARY_KEY_FILE is not set" >&2
else
	: "${NOTARY_KEY_ID:?NOTARY_KEY_ID goes with NOTARY_KEY_FILE}"
	key=(--key "$NOTARY_KEY_FILE" --key-id "$NOTARY_KEY_ID")
	[ -z "${NOTARY_ISSUER_ID:-}" ] || key+=(--issuer "$NOTARY_ISSUER_ID")
	ditto -c -k --keepParent "$app" "$work/notarize.zip"
	xcrun notarytool submit "$work/notarize.zip" "${key[@]}" --wait --timeout 30m --output-format json > "$work/notary.json" || true
	cat "$work/notary.json"; echo
	result=$(plutil -extract status raw "$work/notary.json" 2> /dev/null || echo "no answer")
	if [ "$result" != Accepted ]; then
		id=$(plutil -extract id raw "$work/notary.json" 2> /dev/null || true)
		[ -z "$id" ] || xcrun notarytool log "$id" "${key[@]}" || true
		echo "Notarizing: $result" >&2
		exit 1
	fi
	xcrun stapler staple "$app"
	xcrun stapler validate "$app"
	spctl --assess --type execute --verbose=2 "$app"
fi

rm "$zip"
(cd "$work/stage" && ditto -c -k --norsrc --noextattr --noacl . "$zip")
echo "Signed: $zip"
