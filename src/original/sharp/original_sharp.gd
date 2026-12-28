class_name OriginalSharp
extends RefCounted

## The original's pictures at four times their size, for "Grafikk: klassisk" and for what "ny" has not
## drawn anew: made once on the player's own machine from the pictures of the import, as they cannot ship.
## They lie in cache/pictures/ of the data folder, a WebP each under the picture's own folder and name, and
## Style.hd_file finds them there. A picture that is not made is drawn plain, so this can stop at any time
## and go on another day with what is left.

## Raise it when the pictures come out different, here or in the import, and every player's are made again.
const FORMAT := 1
const FOLDER := "cache/pictures/"
const ABOUT := "about.json"
const PART := ".part"
const PICTURE := ".hdimg"
const FILM := ".hdfilm"
const FILM_FOLDER := "video"
const QUALITY := 0.88
const FILM_QUALITY := 0.82
## What the WebP format holds along a side.
const LONGEST := 16383
## Finished pictures waiting to be written, of up to 20 MB each.
const WAITING := 8
## A picture of 640 x 480: what the work is counted in.
const SCREEN := 640 * 480
## Longer than this (seconds) is no fair wait: the machine's pictures stay plain.
const TOO_LONG := 1800.0

## Folder -> name or pattern -> the kind of picture (PictureSharpener.RECIPES), in the order a player
## meets them.
const KINDS := {
	"dialogs": {"*": "board"},
	"menu": {"sound_arrows": "icon", "*": "board"},
	"ui": {
		"banner": "board", "first_help": "board", "gtitle": "board", "phead": "board", "cursors": "icon", "cursor_lots": "icon",
		"arrows": "icon", "bullets": "icon", "compass": "icon", "controls*": "icon", "flags*": "icon", "gcomms*": "icon", "gicons": "icon",
		"goods*": "icon", "objects": "icon", "pcomms*": "icon", "wheel*": "icon"},
	"map": {
		"mission_pictures": "picture", "pans": "picture", "sights": "picture", "round_back": "picture",
		"view_rose": "icon", "view_ships*": "sprite", "view_far_ships": "sprite", "forts": "sprite", "harbors": "sprite",
		"card_*": "icon", "picons*": "icon", "route_dots": "icon",
		"finance_panel": "board", "fleet_*": "board", "harbor_*": "board", "mission_panel*": "board", "news_*": "board",
		"object_panel": "board", "options_panel": "board", "treaty_*": "board"},
	"maps": {"*": "chart"},
	"harbor": {
		"hback*": "picture", "arsenal": "board", "fleet_board": "board", "fleet_hold": "board", "fleets*": "icon", "hcomms*": "icon",
		"fort*": "sprite", "yard_*": "sprite", "mooring": "sprite", "kontor": "sprite", "fleet_ships*": "sprite", "workers": "sprite"},
	FILM_FOLDER: {},
	"ships/harbor": {"*": "sprite"},
	"ships": {"*": "sprite"},
	"info": {"infoview": "board", "topics": "board", "quill": "picture", "*": "icon"},
	"treaty": {"board": "board", "icons*": "icon"},
	"help": {
		"back": "board", "bar": "board", "hafen4": "picture", "makler": "picture", "worldmap": "picture",
		"ausgaben": "board", "festung": "board", "fleet": "board", "gbilanz": "board", "gefecht": "board", "ginfo": "board",
		"harbour2": "board", "info2": "board", "info3": "board", "kontor10": "board", "lander": "board", "message": "board",
		"prod1": "board", "savegame": "board", "soundm": "board", "startopt": "board", "startscr": "board", "thema": "board",
		"titelbar": "board", "transfer": "board", "verm": "board", "waren": "board", "werft": "board", "win": "board", "*": "icon"},
	"chronicle": {"panel": "board", "pics": "picture"},
	"kontor": {"tcomms*": "icon"},
	"transfer": {"tback*": "picture", "tships*": "sprite", "gauge*": "icon"},
	"town": {"mback*": "picture", "demolish*": "icon"},
	"town/lots": {"*": "sprite"},
	"battle": {
		"intro": "picture", "events": "picture", "results*": "board", "panel": "board", "defend_board": "board", "event_board": "board",
		"hold": "board", "fort_hold": "board", "cpu": "icon", "truce": "icon", "rose": "icon", "speed": "icon", "menu": "icon",
		"mark": "icon", "frame": "icon", "route_dot": "icon", "*": "sprite"},
	"battle/back": {"*": "picture"},
}
## The folders another language of the copy has pictures of its own in (assets/<language>/menu/).
const SPOKEN: Array[String] = ["menu", "help"]
## Sheets go through a frame at a time, or neighbours would bleed into each other.
const FRAMES := {
	"menu": {"sound_arrows": Vector2i(17, 11)},
	"ui": {
		"arrows": Vector2i(17, 11), "bullets": Vector2i(16, 16), "compass": Vector2i(24, 24), "cursors": Vector2i(32, 32),
		"cursor_lots": Vector2i(63, 54), "controls*": Vector2i(34, 39), "flags_small*": Vector2i(20, 30), "flags*": Vector2i(48, 32),
		"gcomms_side*": Vector2i(11, 17), "gcomms*": Vector2i(24, 24), "gicons": Vector2i(24, 24), "goods*": Vector2i(24, 24),
		"objects": Vector2i(24, 24), "pcomms*": Vector2i(24, 24), "wheel*": Vector2i(54, 54)},
	"map": {
		"mission_pictures": Vector2i(240, 144), "card_yard": Vector2i(54, 38), "forts": Vector2i(46, 30), "harbors": Vector2i(125, 53),
		"pans": Vector2i(526, 105), "picons*": Vector2i(16, 16), "route_dots": Vector2i(8, 8), "sights": Vector2i(175, 105),
		"view_rose": Vector2i(24, 24), "view_ships*": Vector2i(34, 22), "view_far_ships": Vector2i(21, 13)},
	"harbor": {
		"fort*_damage": Vector2i(101, 67), "fleet_ships*": Vector2i(44, 77), "fleets*": Vector2i(24, 24), "hcomms*": Vector2i(24, 24),
		"workers": Vector2i(11, 22)},
	"ships": {"portraits": Vector2i(44, 77), "*": Vector2i(79, 79)},
	"info": {"topics": Vector2i(400, 370), "marks": Vector2i(15, 15), "list_slider": Vector2i(48, 24)},
	"treaty": {"icons*": Vector2i(48, 32)},
	"chronicle": {"pics": Vector2i(98, 97)},
	"kontor": {"tcomms*": Vector2i(24, 24)},
	"transfer": {"tships*": Vector2i(50, 40)},
	"battle": {
		"ball": Vector2i(14, 14), "blast": Vector2i(60, 56), "cpu": Vector2i(27, 27), "events": Vector2i(240, 144), "fort": Vector2i(92, 67),
		"fun_0": Vector2i(36, 17), "fun_1": Vector2i(36, 17), "fun_2": Vector2i(76, 49), "fun_3": Vector2i(76, 49), "fun_4": Vector2i(79, 79),
		"fun_5": Vector2i(49, 35), "fun_6": Vector2i(58, 42), "fun_7": Vector2i(79, 33), "fun_8": Vector2i(79, 33), "fun_9": Vector2i(56, 38),
		"fun_10": Vector2i(56, 38), "mark": Vector2i(15, 15), "menu": Vector2i(24, 24), "puff": Vector2i(9, 9), "ram": Vector2i(78, 78),
		"result_ships": Vector2i(70, 48), "rose": Vector2i(45, 46), "ships_*": Vector2i(79, 79), "sink_*": Vector2i(79, 79),
		"smoke_*": Vector2i(30, 30), "speed": Vector2i(73, 29), "splash": Vector2i(60, 56), "swords": Vector2i(32, 33), "truce": Vector2i(27, 27),
		"white_flag": Vector2i(55, 41), "wreck_*": Vector2i(73, 38)},
}
## A picture laid over another is made in its place, or the two papers no longer meet.
const OVER := {"res://assets/info/topics.png": ["res://assets/info/infoview.png", Vector2i(220, 86)]}
## The films that run inside a picture, which they would show on as a patch: those with nothing where the
## picture is to be seen, and those that fade into it from their edges, by so many pixels.
const CUT_FILMS := FilmStrip.CLEAR_FILMS
const LAID_FILMS := ["hwatera", "hwaterb", "hwaterc"]
const FADE := 6.0

var cancelled := false
## Seconds left, by the time it has taken so far; below 0 before that is known.
var left := -1.0
var _tasks: Array[int] = []
var _failed := false


static func folder() -> String:
	return UserFiles.at(FOLDER)


## Where the sharp twin of a picture of assets/ lies, made or not.
static func file(path: String) -> String:
	return folder() + path.trim_prefix(Style.ASSETS_DIR).get_basename() + PICTURE


static func film_file(film: String) -> String:
	return folder().path_join(FILM_FOLDER).path_join(film + FILM)


## What is still to be made, in the order to make it: paths of assets/ pictures and of films.
static func missing() -> PackedStringArray:
	var paths := PackedStringArray()
	for inside: String in KINDS:
		if inside == FILM_FOLDER:
			for film: String in CUT_FILMS + LAID_FILMS:
				if FilmStrip.classic_path(film) == OriginalFilm.PATH % film:
					paths.append(OriginalFilm.PATH % film)
			continue
		for folder: String in _spoken(inside):
			for name in _names(Style.ASSETS_DIR + folder):
				var path := Style.ASSETS_DIR + folder.path_join(name) + ".png"
				if _of(KINDS, path) != null and not FileAccess.file_exists(Style.hd_file(path)):
					paths.append(path)
	return paths


## A folder with those of the other languages, the player's before the rest.
static func _spoken(inside: String) -> Array:
	var folders := [inside]
	if inside in SPOKEN:
		for of in GameText.there():
			if DirAccess.dir_exists_absolute(Style.ASSETS_DIR + of):
				folders.insert(1 if of == GameText.language else folders.size(), of.path_join(inside))
	return folders


static func _names(inside: String) -> PackedStringArray:
	var names := PackedStringArray()
	for listed in DirAccess.get_files_at(inside):
		var picture := listed.trim_suffix(".import")
		if picture.get_extension() == "png" and not names.has(picture.get_basename()):
			names.append(picture.get_basename())
	return names


## The entry of KINDS or FRAMES for a picture: its own name's, else the first pattern's.
static func _of(table: Dictionary, path: String) -> Variant:
	var folder := path.get_base_dir().trim_prefix(Style.ASSETS_DIR)
	if folder.get_slice("/", 0) in GameText.LANGUAGES:
		folder = folder.get_slice("/", 1)
	var entries: Dictionary = table.get(folder, {})
	var name := path.get_file().get_basename()
	if entries.has(name):
		return entries[name]
	for pattern: String in entries:
		if name.match(pattern):
			return entries[pattern]
	return null


## Whether there is something to make now, on a computer that can. Pictures of another FORMAT go first.
static func is_due() -> bool:
	if RenderingServer.get_rendering_device() == null:
		return false
	var about := _about()
	if int(about.get("format", 0)) != FORMAT:
		_remove(folder())
	elif str(about.get("settled", "")) == _import():
		return false
	return not missing().is_empty()


static func _about() -> Dictionary:
	var kept: Variant = JSON.parse_string(FileAccess.get_file_as_string(folder() + ABOUT)) if FileAccess.file_exists(folder() + ABOUT) else null
	return kept if kept is Dictionary else {}


## What the pictures now there come from: the import, and the languages of the copy.
static func _import() -> String:
	return "%d %s" % [OriginalImport.FORMAT, " ".join(GameText.there())]


## settled: all is made of this import that will be, so it need not be looked for at each start.
static func _tell(settled: bool) -> void:
	DirAccess.make_dir_recursive_absolute(folder())
	var writer := FileAccess.open(folder() + ABOUT, FileAccess.WRITE)
	if writer != null:
		writer.store_string(JSON.stringify({"format": FORMAT, "settled": _import() if settled else ""}))


static func _remove(inside: String) -> void:
	if not DirAccess.dir_exists_absolute(inside):
		return
	for name in DirAccess.get_directories_at(inside):
		_remove(inside.path_join(name))
	for name in DirAccess.get_files_at(inside):
		DirAccess.remove_absolute(inside.path_join(name))
	DirAccess.remove_absolute(inside)


## Makes what is missing, on the thread it is called on, and says how far it is: say(0 to 1). True when all
## of it is there. It ends early when it is cancelled, when this computer cannot do it or not in a fair
## time, which it then does not try again, and when the disk is full.
func run(say: Callable) -> bool:
	var paths := missing()
	var sharpener := PictureSharpener.create() if not paths.is_empty() else null
	if sharpener == null:
		_tell(true)
		return paths.is_empty()
	_tell(false)
	var whole := 0.0
	var sizes := {}
	for path in paths:
		sizes[path] = _size(path)
		whole += sizes[path]
	var done := 0.0
	var began := Time.get_ticks_msec()
	for path in paths:
		if path.get_extension() == "smk":
			_make_film(sharpener, path)
		else:
			_make_picture(sharpener, path)
		if cancelled or _failed:
			break
		done += sizes[path]
		# The first pictures are slower than the rest, as the card and the disk wake up.
		if done > 4 * SCREEN:
			left = (Time.get_ticks_msec() - began) / 1000.0 * (whole - done) / done
			if left > TOO_LONG:
				_tell(true)
				break
		say.call(done / whole)
	for task in _tasks:
		WorkerThreadPool.wait_for_task_completion(task)
	_tasks.clear()
	sharpener.free_all()
	if done < whole or _failed:
		return false
	_tell(true)
	return true


## The pixels of a picture, or of all of a film's frames.
static func _size(path: String) -> float:
	if path.get_extension() == "smk":
		var film := OriginalFilm.open(FileAccess.get_file_as_bytes(path))
		return float(film.frames * film.width * film.height) if film != null else 0.0
	var size := Style.imported_size(path)
	return float(size.x * size.y)


func _make_picture(sharpener: PictureSharpener, path: String) -> void:
	var made := sharp(sharpener, path)
	if made != null:
		_write(file(path), func() -> PackedByteArray: return made.save_webp_to_buffer(true, QUALITY))


## A picture of assets/ at four times its size, or null.
static func sharp(sharpener: PictureSharpener, path: String) -> Image:
	var picture := Style.imported_image(path)
	if picture == null:
		return null
	picture.convert(Image.FORMAT_RGBA8)
	var size := picture.get_size() * PictureSharpener.SCALE
	if maxi(size.x, size.y) > LONGEST:
		return null
	var kind: String = _of(KINDS, path)
	if OVER.has(path):
		return _over(sharpener, picture, kind, OVER[path])
	var frame: Variant = _of(FRAMES, path)
	if frame == null or frame == picture.get_size():
		return sharpener.sharpen(picture, kind)
	var sheet := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	for y in range(0, picture.get_height(), frame.y):
		for x in range(0, picture.get_width(), frame.x):
			# A sheet's last frame may be cut short; it is made whole, with nothing in the rest.
			var cell := picture.get_region(Rect2i(Vector2i(x, y), frame))
			if cell.is_invisible():
				continue
			var big := sharpener.sharpen(cell, kind)
			if big != null:
				sheet.blit_rect(big, Rect2i(Vector2i.ZERO, big.get_size()), Vector2i(x, y) * PictureSharpener.SCALE)
	return sheet


static func _over(sharpener: PictureSharpener, picture: Image, kind: String, place: Array) -> Image:
	var under := Style.imported_image(place[0])
	under.convert(Image.FORMAT_RGBA8)
	var at: Vector2i = place[1]
	var scale := PictureSharpener.SCALE
	var made := Image.create_empty(picture.get_width() * scale, picture.get_height() * scale, false, Image.FORMAT_RGBA8)
	var frame: Vector2i = _of(FRAMES, OVER.find_key(place))
	for y in range(0, picture.get_height(), frame.y):
		for x in range(0, picture.get_width(), frame.x):
			var whole := under.duplicate() as Image
			whole.blend_rect(picture, Rect2i(Vector2i(x, y), frame), at)
			var big := sharpener.sharpen(whole, kind)
			var mask := sharpener.sharpen(picture.get_region(Rect2i(Vector2i(x, y), frame)), kind)
			if big != null and mask != null:
				made.blit_rect_mask(big.get_region(Rect2i(at * scale, frame * scale)), mask, Rect2i(Vector2i.ZERO, frame * scale), Vector2i(x, y) * scale)
	return made


## A film as a frame pack (FilmStrip), with bigger frames.
func _make_film(sharpener: PictureSharpener, path: String) -> void:
	var name := path.get_file().get_basename()
	var film := OriginalFilm.open(FileAccess.get_file_as_bytes(path))
	if film == null:
		return
	var clear := name in CUT_FILMS
	var frames: Array[PackedByteArray] = []
	frames.resize(film.frames)
	for frame in film.frames:
		if cancelled or _failed:
			break
		var big := sharpener.sharpen(film.picture(frame, clear), "sprite" if clear else "picture", 0.0 if clear else FADE)
		if big != null:
			_add_task(func() -> void: frames[frame] = big.save_webp_to_buffer(true, FILM_QUALITY))
	_wait(0)
	if cancelled or _failed:
		return
	_write(film_file(name), func() -> PackedByteArray: return FilmStrip.pack(frames, film.fps, film.width, film.height))


## A file made on a worker thread. It gets its name when it is whole, so one that is there is good.
func _write(target: String, make: Callable) -> void:
	_add_task(func() -> void:
		DirAccess.make_dir_recursive_absolute(target.get_base_dir())
		var bytes: PackedByteArray = make.call()
		var writer := FileAccess.open(target + PART, FileAccess.WRITE)
		if writer == null or not writer.store_buffer(bytes):
			_failed = true
			writer = null
			DirAccess.remove_absolute(target + PART)
			return
		writer.close()
		_failed = _failed or DirAccess.rename_absolute(target + PART, target) != OK)


func _add_task(work: Callable) -> void:
	_wait(WAITING - 1)
	_tasks.append(WorkerThreadPool.add_task(work, false, "Write picture"))


func _wait(most: int) -> void:
	while _tasks.size() > most:
		WorkerThreadPool.wait_for_task_completion(_tasks.pop_front())
