extends SceneTree

## An export holds nothing of the original's (addons/without_original): the first preset's pack is made and
## listed. A picture or a sound is in it under a name of the importer's, so each of those must belong to an
## .import that is there too. It needs nothing of the original's, but proves most where the decoded files lie.

const PRESETS := "res://export_presets.cfg"
const MADE := ".godot/imported/"
## Of each kind that has to come along, one.
const NEEDED: Array[String] = [
	"assets/icon.png.import", "assets/fonts/EBGaramond.ttf.import", "assets/ui/ny/x4/goods.png.import", "assets/town/ny/factory/view/view.json",
	"assets_hd/font/glyphs.json", "assets_hd/font/body.hdimg", "assets_hd/video/ny/globe.hdfilm", "assets_hd/video/ny/brigg.ogv", "src/data/films_ny.json", "src/data/trade_goods.json",
	"src/data/text/en.json", "src/data/text/ui_no.json", "src/data/text/ui_fi.json", "src/original/sharp/repaint.bin", "src/original/sharp/repaint_license.txt",
]

var _failed: Array[String] = []


func _initialize() -> void:
	var presets := ConfigFile.new()
	presets.load(PRESETS)
	var pack := ProjectSettings.globalize_path(UserFiles.at("export_pack.zip"))
	DirAccess.remove_absolute(pack)
	var said := []
	OS.execute(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"), "--export-pack",
		str(presets.get_value("preset.0", "name")), pack], said, true)
	var reader := ZIPReader.new()
	if reader.open(pack) != OK:
		print("FAILED: no pack was made\n", str(said[0]).right(2000))
		quit(1)
		return
	var files := reader.get_files()
	var named := {}
	for path in files:
		if path.ends_with(".import"):
			var about := ConfigFile.new()
			about.parse(reader.read_file(path).get_string_from_utf8())
			for key in about.get_section_keys("remap"):
				if key.begins_with("path"):
					named[str(about.get_value("remap", key)).trim_prefix("res://")] = true
	for path in files:
		if OriginalPaths.is_original(path):
			_failed.append("the original's %s is in the export" % path)
		elif path.begins_with(MADE) and not named.has(path):
			_failed.append("%s belongs to nothing in the export" % path)
	for path in NEEDED:
		if not files.has(path):
			_failed.append("%s is not in the export" % path)
	reader.close()
	DirAccess.remove_absolute(pack)
	for line in _failed.slice(0, 20):
		print("FAILED: ", line)
	print("export pack: %d files, %d wrong" % [files.size(), _failed.size()])
	quit(1 if not _failed.is_empty() else 0)
