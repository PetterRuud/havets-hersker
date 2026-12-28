#!/bin/sh
# Runs every script in tests/ one after another and lists the ones that fail.
# Usage: tools/run_tests.sh [name ...]   (names without tests/ and .gd run only those)
# GODOT may point at another Godot binary. Test files go to user://tests/ (see src/user_files.gd).
# In a checkout without the original's files (DEVELOPMENT.md, "What is the original's") only the tests
# whose head says "needs nothing of the original's" are run, and the others are counted as skipped.

cd "$(dirname "$0")/.." || exit 1
GODOT="${GODOT:-/Applications/Godot.app/Contents/MacOS/Godot}"
LOGS="${TMPDIR:-/tmp}/havets-hersker-tests"
mkdir -p "$LOGS"
# A new class_name is unknown to -s scripts until the project is imported.
"$GODOT" --headless --path . --import > "$LOGS/import.log" 2>&1

if [ "$#" -gt 0 ]; then
	names="$*"
else
	names=$(ls tests/*.gd | sed 's|tests/||; s|\.gd$||')
fi

perl -e 'alarm shift; exec @ARGV' 60 "$GODOT" --headless --path . -s tools/original_ready.gd > "$LOGS/original.log" 2>&1
if ! grep -q "ORIGINAL READY\|ORIGINAL MISSING" "$LOGS/original.log"; then
	echo "The project does not start ($LOGS/original.log):"
	tail -5 "$LOGS/original.log" | sed 's/^/    /'
	exit 1
fi

passed=0
skipped=0
failed=""
for name in $names; do
	if [ ! -f "tests/$name.gd" ]; then
		failed="$failed $name"
		echo "FAIL $name (no such test)"
		continue
	fi
	if grep -q "ORIGINAL MISSING" "$LOGS/original.log" && ! grep -q "needs nothing of the original's" "tests/$name.gd"; then
		skipped=$((skipped + 1))
		continue
	fi
	# A script that fails to compile never quits, so each test gets two minutes.
	if perl -e 'alarm shift; exec @ARGV' 120 "$GODOT" --headless --path . -s "tests/$name.gd" > "$LOGS/$name.log" 2>&1 \
		&& ! grep -q "SCRIPT ERROR\|Parse Error" "$LOGS/$name.log"; then
		passed=$((passed + 1))
	else
		failed="$failed $name"
		echo "FAIL $name ($LOGS/$name.log)"
		tail -5 "$LOGS/$name.log" | sed 's/^/    /'
	fi
done

echo "$passed passed${failed:+, failed:$failed}"
if [ "$skipped" -gt 0 ]; then
	echo "$skipped skipped: they need the original's files, which are not here."
	echo "    tools/import_original.gd makes them from a copy of the game (DEVELOPMENT.md, \"The import\")."
fi
[ -z "$failed" ]
