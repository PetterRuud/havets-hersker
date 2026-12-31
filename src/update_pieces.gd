class_name UpdatePieces
extends RefCounted

## A newer version put together from the pieces this one has and the few that are new in it, so that a small
## change is a small download (GameUpdate). tools/update_pieces.py cuts every release into pieces and lists them:
## {version, files: [{path, size, sha256, runs, pieces: [number]}], pieces: [[sha256, size, at, packed, since]]}, with
## `at` and `packed` the piece's place in the release's file of pieces. The older version's list says where its
## pieces lie in the files here (lying). Every piece is held against its SHA-256, and so is every file made of them.

const FORMAT := 1
## Pieces with no more than this between them are fetched in one, what lies between too.
const GAP := 1 << 20
## No more questions than this for one update: the gaps grow until it is enough.
const ASKS := 40
const LONGEST := 1 << 22


## The list in a file of tools/update_pieces.py, or {} when it is not one.
static func read(text: String) -> Dictionary:
	var json := JSON.new()
	if json.parse(text) != OK or json.data is not Dictionary:
		return {}
	var list: Dictionary = json.data
	if list.get("format") != FORMAT or list.get("files") is not Array or list.get("pieces") is not Array:
		return {}
	for piece: Variant in list["pieces"]:
		if piece is not Array or piece.size() < 4 or piece[0] is not String:
			return {}
		for i in [1, 2, 3]:
			if piece[i] is not float or piece[i] < 0:
				return {}
		if piece[1] > LONGEST or piece[3] > LONGEST:
			return {}
	for file: Variant in list["files"]:
		if file is not Dictionary or file.get("path") is not String or file.get("pieces") is not Array:
			return {}
		var path: String = file["path"]
		if path == "" or path.is_absolute_path() or ".." in path or ":" in path or "\\" in path:
			return {}
		for number: Variant in file["pieces"]:
			if number is not float or number < 0 or number >= list["pieces"].size():
				return {}
	return list


## Where the old version's pieces lie here, by their SHA-256: [file, place in it]. A file that is not there, or
## not as long as it was, is left out. `here` tells where a file of the list lies (GameUpdate.path_here).
static func lying(had: Dictionary, here: Callable) -> Dictionary:
	var ours := {}
	for file: Dictionary in had["files"]:
		var path: String = here.call(file["path"])
		var open := FileAccess.open(path, FileAccess.READ)
		if open == null or open.get_length() != int(file.get("size", -1)):
			continue
		var at := 0
		for number: float in file["pieces"]:
			var piece: Array = had["pieces"][int(number)]
			if not ours.has(piece[0]):
				ours[piece[0]] = [path, at]
			at += int(piece[1])
	return ours


## The stretches [from, length] of the new version's file of pieces that hold what is not in `ours`.
static func missing(fresh: Dictionary, ours: Dictionary) -> Array[Array]:
	var wanted: Array[Array] = []
	for piece: Array in fresh["pieces"]:
		if not ours.has(piece[0]):
			wanted.append([int(piece[2]), int(piece[3])])
	wanted.sort()
	var gap := GAP
	while true:
		var out: Array[Array] = []
		for one in wanted:
			if not out.is_empty() and one[0] - (out[-1][0] + out[-1][1]) <= gap:
				out[-1][1] = maxi(out[-1][1], one[0] + one[1] - out[-1][0])
			else:
				out.append(one.duplicate())
		if out.size() <= ASKS:
			return out
		gap *= 2
	return []


## Puts the new version's files together in `into`, from `ours` (lying) and `fetched`, the stretches of missing()
## with the file each was downloaded to: [from, length, path]. What is wrong, or "". Runs on a thread.
static func build(fresh: Dictionary, ours: Dictionary, fetched: Array[Array], into: String) -> String:
	var open := {}
	for file: Dictionary in fresh["files"]:
		var path := into.path_join(file["path"])
		DirAccess.make_dir_recursive_absolute(path.get_base_dir())
		var to := FileAccess.open(path, FileAccess.WRITE)
		if to == null:
			return GameUpdate.NOT_UNPACKED
		for number: float in file["pieces"]:
			var piece: Array = fresh["pieces"][int(number)]
			var bytes := PackedByteArray()
			if ours.has(piece[0]):
				var here: Array = ours[piece[0]]
				bytes = _part_of(open, here[0], here[1], int(piece[1]))
			if not _is(bytes, piece):
				bytes = _fetched(open, fetched, piece)
				if not _is(bytes, piece):
					return GameUpdate.DAMAGED
			if not to.store_buffer(bytes):
				return GameUpdate.NOT_UNPACKED
		to.close()
		if FileAccess.get_sha256(path) != file.get("sha256"):
			return GameUpdate.DAMAGED
		if OS.get_name() != "Windows":
			FileAccess.set_unix_permissions(path, 0b111_101_101 if file.get("runs") == true else 0b110_100_100)
	return ""


static func _is(bytes: PackedByteArray, piece: Array) -> bool:
	if bytes.size() != int(piece[1]) or bytes.is_empty():
		return false
	var sum := HashingContext.new()
	sum.start(HashingContext.HASH_SHA256)
	sum.update(bytes)
	return sum.finish().hex_encode() == piece[0]


static func _fetched(open: Dictionary, fetched: Array[Array], piece: Array) -> PackedByteArray:
	for stretch in fetched:
		if int(piece[2]) >= stretch[0] and int(piece[2]) + int(piece[3]) <= stretch[0] + stretch[1]:
			var packed := _part_of(open, stretch[2], int(piece[2]) - int(stretch[0]), int(piece[3]))
			# One that does not get smaller lies there as it is.
			return packed if int(piece[3]) == int(piece[1]) else packed.decompress(int(piece[1]), FileAccess.COMPRESSION_DEFLATE)
	return PackedByteArray()


static func _part_of(open: Dictionary, path: String, at: int, size: int) -> PackedByteArray:
	if not open.has(path):
		open[path] = FileAccess.open(path, FileAccess.READ)
	var from: FileAccess = open[path]
	if from == null:
		return PackedByteArray()
	from.seek(at)
	return from.get_buffer(size)
