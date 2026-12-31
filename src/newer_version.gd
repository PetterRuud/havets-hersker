class_name NewerVersion
extends HTTPRequest

## The remake's own: whether a newer version of it is out. The first time the start menu opens, the game asks
## GitHub for the latest release, one small request that says nothing of the player. Without an answer nothing is
## said; with a newer version the start menu has a line on it, which leads to the board that puts it in
## (UpdateBoard, GameUpdate).
## Nobody asks where RecompLauncher has started the game, which brings every version itself, where the player
## has turned it off (RemakeOptions.look_for_new), or from the source, a test or a server. After the "--" of
## the command line:
##   --look-for-new        ask from the source too
##   --newer=<version>     as if that one was out, from the source

## The answer has come, or none: {} without a newer version, else {version, file} (read).
signal answered(release: Dictionary)

const REPO := "second-voyage/havets-hersker"
const LATEST := "https://api.github.com/repos/%s/releases/latest" % REPO
const PAGE := "https://github.com/%s/releases/latest" % REPO
const AGENT := "User-Agent: HavetsHersker"
const HEADERS: PackedStringArray = [AGENT, "Accept: application/vnd.github+json", "X-GitHub-Api-Version: 2022-11-28"]
const LOOK := "--look-for-new"
const AS_IF := "--newer="
## What a release's files are called (tools/make_release.sh): this, the tag, and an end for each system.
const FILES := "HavetsHersker-v"
const ENDS := {"macOS": "-macOS-universal.zip", "Windows": "-Windows-x64.zip", "Linux": "-Linux-x64.tar.gz"}
## The release's pieces, and the list of them for a system (tools/update_pieces.py, UpdatePieces).
const PIECES := "-update.bin"
const LIST := "-update-%s.json"

## The newer version, "" while none is known, and its file for this system: {name, url, size, digest}, or {}. With `list`
## (url, digest) and `pieces` (url) where the release has them.
static var version := ""
static var file := {}
static var _asked := false

var address := LATEST


static func current() -> String:
	return str(ProjectSettings.get_setting("application/config/version", ""))


## Asks once, whoever comes first; `then` when there is one.
static func look(from: Node, then: Callable) -> void:
	if _asked or not from.is_inside_tree():
		return
	_asked = true
	var args := OS.get_cmdline_user_args()
	var source := not OS.has_feature("template")
	for arg in args:
		if source and arg.begins_with(AS_IF):
			version = arg.trim_prefix(AS_IF)
			then.call()
	if version != "" or DisplayServer.get_name() == "headless" or not may_ask(source and not args.has(LOOK), OS.get_environment("RECOMPLAUNCHER") != ""):
		return
	var request := NewerVersion.new()
	request.answered.connect(func(release: Dictionary) -> void:
		if not release.is_empty():
			version = release["version"]
			file = release["file"]
			then.call())
	from.add_child(request)


static func may_ask(from_source: bool, from_launcher: bool) -> bool:
	return RemakeOptions.look_for_new and not from_source and not from_launcher


func _ready() -> void:
	timeout = 15.0
	use_threads = true
	request_completed.connect(_told)
	if request(address, HEADERS) != OK:
		_told(RESULT_CANT_CONNECT, 0, [], [])


func _told(outcome: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	queue_free()
	answered.emit(read(body.get_string_from_utf8(), current()) if outcome == RESULT_SUCCESS and code == 200 else {})


## What GitHub's answer says, when it is of a version newer than `than`, else {}: a draft, a trial version or
## anything else. The file is {} when the release has none for this system.
static func read(answer: String, than: String, system := OS.get_name()) -> Dictionary:
	var json := JSON.new()
	if json.parse(answer) != OK or json.data is not Dictionary:
		return {}
	var release: Dictionary = json.data
	if release.get("draft") == true or release.get("prerelease") == true:
		return {}
	var numbers := RegEx.create_from_string("^v(\\d+\\.\\d+\\.\\d+)$").search(str(release.get("tag_name", "")))
	if numbers == null or not is_newer(numbers.get_string(1), than):
		return {}
	var found := {"version": numbers.get_string(1), "file": {}}
	var assets: Variant = release.get("assets")
	var there := {}
	for asset: Variant in assets if assets is Array else []:
		if asset is Dictionary:
			there[str(asset.get("name", ""))] = {"name": str(asset.get("name", "")), "url": str(asset.get("browser_download_url", "")),
				"size": int(asset.get("size", 0)), "digest": str(asset.get("digest", ""))}
	var named: String = FILES + found["version"]
	if ENDS.has(system) and there.has(named + ENDS[system]):
		found["file"] = there[named + ENDS[system]]
		if there.has(named + PIECES) and there.has(named + LIST % system):
			found["file"]["pieces"] = there[named + PIECES]
			found["file"]["list"] = there[named + LIST % system]
	return found


## 0.10.0 is newer than 0.9.2.
static func is_newer(a: String, b: String) -> bool:
	var ours := b.split(".")
	var theirs := a.split(".")
	for i in 3:
		var one := theirs[i].to_int() if i < theirs.size() else 0
		var other := ours[i].to_int() if i < ours.size() else 0
		if one != other:
			return one > other
	return false
