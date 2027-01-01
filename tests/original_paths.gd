extends SceneTree

## What is the original's and what is the remake's (OriginalPaths): the rule names all the import makes, git
## holds none of it, and .gitignore says the same as the rule, so no file of the remake is quietly left out.
## It needs nothing of the original's; without git only the rule itself is looked at.

const IMPORT := "res://tests/original_import.json"
const OWN: Array[String] = [
	"assets/icon.png", "assets/icon.png.import", "assets/fonts/EBGaramond.ttf", "assets/models/ships/tripo/galleon.glb",
	"assets/ui/ny/x4/goods.png", "assets/town/ny/factory/view/view.json", "assets_hd/font/glyphs.json", "assets_hd/font/body.hdimg",
	"assets_hd/video/ny/globe.hdfilm", "assets_hd/video/ny/brigg.ogv", "src/data/films_ny.json", "assets/sv/menu/ny/x4/back.jpg", "src/data/sailor_words.json", "src/data/campaign.json", "src/data/trade_goods.json", "src/data/text/en.json",
	"src/data/text/en_own.json", "src/data/text/ui_no.json", "src/data/text/ui_sv.json", "src/data/text/help_own.json", "src/original/original_paths.gd", "docs/logo.jpg",
]
const ORIGINAL: Array[String] = [
	"assets/icons.png", "assets/town/lots/m00h.png.import", "assets_hd/town/mback01.hdimg", "assets_hd/video/brigg.hdfilm",
	"extras/kart.jpg", "assets/fi/menu/back.png", "assets/da/video/escrd01.smk", "src/data/text/sv.json", "src/data/help_da.json", "src/data/credits_fi.json",
]

var _failed: Array[String] = []


func _initialize() -> void:
	for path in OWN:
		_check(path, false)
	for path in ORIGINAL:
		_check(path, true)
	var made: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(IMPORT))
	for name: String in made["pictures"]:
		_check("res://assets/%s.png" % name, true)
	for group: String in ["sounds", "tables"]:
		for path: String in made[group]:
			_check(path, true)
	for name: String in made["films"]:
		_check("res://assets/video/%s.pack" % name, true)

	var tracked := _git(["ls-files"])
	if tracked.is_empty():
		print("no git here: only the rule was looked at")
	for path in tracked:
		if OriginalPaths.is_original(path):
			_failed.append("git holds the original's %s" % path)
	for path in _git(["ls-files", "--others", "--exclude-standard"]):
		if OriginalPaths.is_original(path):
			_failed.append(".gitignore lets the original's %s through" % path)
	for path in _git(["ls-files", "--others", "--ignored", "--exclude-standard", "--", "assets", "assets_hd", "src"]):
		if not OriginalPaths.is_original(path) and not path.get_file().begins_with(".") and not path.contains("/."):
			_failed.append(".gitignore leaves out the remake's %s" % path)

	for line in _failed.slice(0, 20):
		print("FAILED: ", line)
	print("original paths: %d of git's files looked at, %d wrong" % [tracked.size(), _failed.size()])
	quit(1 if not _failed.is_empty() else 0)


func _check(path: String, original: bool) -> void:
	if OriginalPaths.is_original(path) != original:
		_failed.append("%s is %s the original's" % [path, "not" if original else "taken for"])


func _git(words: Array) -> PackedStringArray:
	var output := []
	var all := PackedStringArray(["-C", ProjectSettings.globalize_path("res://"), "-c", "core.quotepath=off"])
	all.append_array(PackedStringArray(words))
	if OS.execute("git", all, output) != 0:
		return PackedStringArray()
	return str(output[0]).split("\n", false)
