extends SceneTree

## A newer version put together from pieces (src/update_pieces.gd), with small files in place of a release: what is asked
## for is what the old files have not, the new files are the right ones or none, and a list that is not one is refused.
## The cutting is tools/update_pieces.py's, and a whole update of an exported game tools/update_test.py.
## It needs nothing of the original's.

var failed: Array[String] = []
var home := ProjectSettings.globalize_path(UserFiles.at("update_pieces"))


func _hold(what: String, right: bool) -> void:
	if not right:
		failed.append(what)


func _sum(bytes: PackedByteArray) -> String:
	var sum := HashingContext.new()
	sum.start(HashingContext.HASH_SHA256)
	sum.update(bytes)
	return sum.finish().hex_encode()


## A list as tools/update_pieces.py writes it, of files given as {path: [piece, ...]}, and its file of pieces.
func _release(version: String, files: Dictionary) -> Array:
	var list := {"format": 1, "version": version, "files": [], "pieces": []}
	var heap := PackedByteArray()
	var numbers := {}
	for path: String in files:
		var whole := PackedByteArray()
		var used := []
		for text: String in files[path]:
			var bytes := text.to_utf8_buffer()
			whole.append_array(bytes)
			if not numbers.has(text):
				numbers[text] = numbers.size()
				var packed := bytes.compress(FileAccess.COMPRESSION_DEFLATE)
				if packed.size() >= bytes.size():
					packed = bytes
				list["pieces"].append([_sum(bytes), bytes.size(), heap.size(), packed.size(), version])
				heap.append_array(packed)
			used.append(numbers[text])
		list["files"].append({"path": path, "size": whole.size(), "sha256": _sum(whole), "runs": path == "game", "pieces": used})
	return [UpdatePieces.read(JSON.stringify(list)), heap]


func _write(path: String, bytes: PackedByteArray) -> void:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	FileAccess.open(path, FileAccess.WRITE).store_buffer(bytes)


func _initialize() -> void:
	GameUpdate.remove(home)
	var long := "the same again ".repeat(400)
	var before := {"game": ["engine", long, "old picture", "tail"], "library.so": ["library"], "LICENSE": ["license"]}
	var after := {"game": ["engine", "a new one ".repeat(300), long, "x", "tail"], "library.so": ["library"], "LICENSE": ["license"], "licenses/More.txt": ["more", long]}
	var had: Dictionary = _release("1.0.0", before)[0]
	var made := _release("1.0.1", after)
	var fresh: Dictionary = made[0]
	var heap: PackedByteArray = made[1]
	_hold("a good list is not read", not had.is_empty() and not fresh.is_empty())
	var old := home.path_join("old")
	for path: String in before:
		_write(old.path_join(path), "".join(before[path]).to_utf8_buffer())
	var here := func(path: String) -> String: return old.path_join(path)

	var ours := UpdatePieces.lying(had, here)
	var stretches := UpdatePieces.missing(fresh, ours)
	var bytes := 0
	for stretch in stretches:
		bytes += stretch[1]
	_hold("asks for %s of %d bytes" % [stretches, heap.size()], stretches.size() == 1 and bytes < heap.size())
	_hold("asks for something of its own version", UpdatePieces.missing(had, ours).is_empty())
	var fetched: Array[Array] = []
	for stretch in stretches:
		var path := home.path_join("piece-%d" % fetched.size())
		_write(path, heap.slice(stretch[0], stretch[0] + stretch[1]))
		fetched.append([stretch[0], stretch[1], path])
	var into := home.path_join("new")
	_hold("the new files are not put together", UpdatePieces.build(fresh, ours, fetched, into) == "")
	for path: String in after:
		_hold("%s is not the new one" % path, FileAccess.get_file_as_string(into.path_join(path)) == "".join(after[path]))
	if OS.get_name() != "Windows":
		_hold("the program may not run", FileAccess.get_unix_permissions(into.path_join("game")) & 0b001_000_000 != 0)
		_hold("a text may run", FileAccess.get_unix_permissions(into.path_join("LICENSE")) & 0b001_000_000 == 0)

	# An old file that is not what its list says gives nothing wrong: longer it is not used, changed it is found out.
	_write(old.path_join("library.so"), "library and more".to_utf8_buffer())
	_hold("a file of another length is used", not UpdatePieces.lying(had, here).has(_sum("library".to_utf8_buffer())))
	_write(old.path_join("library.so"), "librarx".to_utf8_buffer())
	# (This piece lies between two that were asked for, so it came too.)
	_hold("a changed file is not made good", UpdatePieces.build(fresh, UpdatePieces.lying(had, here), fetched, home.path_join("bad")) == ""
			and FileAccess.get_file_as_string(home.path_join("bad/library.so")) == "library")
	_write(old.path_join("library.so"), "library".to_utf8_buffer())
	_write(old.path_join("game"), "".join(["enginE"] + before["game"].slice(1)).to_utf8_buffer())
	_hold("a changed program is used", UpdatePieces.build(fresh, UpdatePieces.lying(had, here), fetched, home.path_join("bad")) == GameUpdate.DAMAGED)
	_write(old.path_join("game"), "".join(before["game"]).to_utf8_buffer())
	# So is a piece that came wrong, and one that did not come.
	var bad := FileAccess.get_file_as_bytes(fetched[0][2])
	bad[int(fresh["pieces"][1][2]) - int(fetched[0][0]) + 5] ^= 255
	_write(home.path_join("wrong"), bad)
	var wrong: Array[Array] = [[fetched[0][0], fetched[0][1], home.path_join("wrong")]]
	_hold("a wrong piece is used", UpdatePieces.build(fresh, ours, wrong, home.path_join("bad")) == GameUpdate.DAMAGED)
	var none: Array[Array] = []
	_hold("a missing piece is not missed", UpdatePieces.build(fresh, ours, none, home.path_join("bad")) == GameUpdate.DAMAGED)

	# Far apart they are fetched one by one, but never in too many turns.
	var far := {"pieces": []}
	for i in 3:
		far["pieces"].append(["%d" % i, 10.0, i * 3.0 * UpdatePieces.GAP, 10.0])
	_hold("three far apart: %s" % str(UpdatePieces.missing(far, {})), UpdatePieces.missing(far, {}).size() == 3)
	for i in 200:
		far["pieces"].append(["n%d" % i, 10.0, i * 3.0 * UpdatePieces.GAP, 10.0])
	var many := UpdatePieces.missing(far, {})
	_hold("%d turns" % many.size(), many.size() <= UpdatePieces.ASKS and many[-1][0] + many[-1][1] == 199 * 3 * UpdatePieces.GAP + 10)

	var good := {"format": 1, "files": [{"path": "game", "pieces": [0]}], "pieces": [["ab", 1, 0, 1, "1.0.0"]]}
	_hold("the shortest list is refused", not UpdatePieces.read(JSON.stringify(good)).is_empty())
	for path: String in ["../game", "/game", "C:/game", "a\\b", ""]:
		var out := good.duplicate(true)
		out["files"][0]["path"] = path
		_hold("a file goes to \"%s\"" % path, UpdatePieces.read(JSON.stringify(out)).is_empty())
	for text: String in ["", "[]", "{}", '{"format": 2, "files": [], "pieces": []}', '{"format": 1, "files": [{"path": "a", "pieces": [1]}], "pieces": [["ab", 1, 0, 1]]}',
			'{"format": 1, "files": [], "pieces": [["ab", 1e12, 0, 1]]}', '{"format": 1, "files": [], "pieces": [["ab", "1", 0, 1]]}']:
		_hold("%s is a list" % text, UpdatePieces.read(text).is_empty())
	GameUpdate.remove(home)
	print("UPDATE PIECES " + ("OK" if failed.is_empty() else "FAIL\n  " + "\n  ".join(failed)))
	quit(0 if failed.is_empty() else 1)
