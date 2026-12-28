extends SceneTree

## The import from the player's copy (src/original/) end to end: the pack is made and loaded, and every
## picture and table is asked for as the game does and held against the one the screens were built on.
## Those are tests/original_import.json, a size and a sum each, taken from the decoded files by
## tools/original_sums.gd. Skipped where there is no copy in oldgame-no/.

const COPY := "res://oldgame-no/CD"
const SUMS := "res://tests/original_import.json"
## Places that are not compared. The menu's intro plank is covered with plain paper, which the decoded
## pictures did by hand; the goods sheet's last fifteen cells were another album's and are never drawn.
const LEFT_OUT := {
	"menu/back": [OriginalPictures.INTRO_PLANK],
	"menu/back2": [OriginalPictures.INTRO_PLANK],
	"ui/goods": [Rect2i(144, 24, 96, 24), Rect2i(0, 48, 240, 48)],
}

var _failed: Array[String] = []


func _initialize() -> void:
	var copy := OriginalCopy.open(ProjectSettings.globalize_path(COPY))
	if copy.problem != "":
		print("ORIGINAL IMPORT SKIPPED: ", copy.problem % copy.about)
		quit(0)
		return
	var target := ProjectSettings.globalize_path(UserFiles.root.path_join("original.pck"))
	var steps: Array[float] = []
	var began := Time.get_ticks_msec()
	var making := OriginalImport.new()
	var made := making.run(copy, target, func(share: float) -> void: steps.append(share))
	var took := Time.get_ticks_msec() - began
	_check(made, "the import: %s %s" % [making.problem, making.about])
	_check(not steps.is_empty() and steps[-1] == 1.0, "the progress ends at the whole")
	_check(not FileAccess.file_exists(target + ".part"), "nothing half made is left")
	_check(ProjectSettings.load_resource_pack(target, true) and FileAccess.file_exists(OriginalPack.ABOUT), "the pack loads")
	var kept: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SUMS))
	var sums: Dictionary = kept["pictures"]
	for path: String in OriginalPictures.rows():
		_check(sums.has(path), path + " has a sum")
	for path: String in sums:
		var file := "res://assets/%s.png" % path
		var texture := load(file) as Texture2D
		var found := sum_of(path, texture.get_image()) if texture != null else "nothing"
		_check(found == sums[path], "%s is %s, not %s" % [path, found, sums[path]])
	# An MP3's end is padded, so the decoded ones last a little longer.
	for path: String in kept["sounds"]:
		var stream := load(path) as AudioStream
		_check(stream is AudioStreamWAV and absf(stream.get_length() - kept["sounds"][path]) < 0.2, "%s lasts %s s, not %s" % [path, stream.get_length() if stream != null else "nothing", kept["sounds"][path]])
	_check_song(copy)
	for film: String in kept["films"]:
		_check_film(film, kept["films"][film])
	# Style reads the imported file itself, without the texture.
	_check(Style.imported_size("res://assets/ui/phead.png") == Vector2i((load("res://assets/ui/phead.png") as Texture2D).get_size()), "Style reads a picture's size")
	_check(Style.imported_image("res://assets/ui/phead.png") != null, "Style reads a picture's pixels")
	for path: String in kept["tables"]:
		_check(sum_of_json(path) == kept["tables"][path], path + " is another")
	# A copy that lacks something leaves the pack that was there.
	var before := FileAccess.get_md5(target)
	var lacking := OriginalCopy.open(ProjectSettings.globalize_path("res://tests"))
	_check(not OriginalImport.new().run(lacking, target), "a folder without the game is refused")
	# Stopped as soon as it says how far it is.
	var stopped := OriginalImport.new()
	_check(not stopped.run(copy, target, func(_share: float) -> void: stopped.cancelled = true) and stopped.problem == "", "it can be stopped")
	_check(FileAccess.get_md5(target) == before, "the old pack stays")
	_check(Array(DirAccess.get_files_at(target.get_base_dir())).filter(func(file: String) -> bool: return file.begins_with("original.pck.")).is_empty(), "nothing half made is left")
	print("ORIGINAL IMPORT ", "OK (%d pictures, %d sounds, %d films, %d tables, %.1f s, %d MB)" % [sums.size(), kept["sounds"].size(), kept["films"].size(), kept["tables"].size(), took / 1000.0, FileAccess.get_size(target) / 1000000] if _failed.is_empty() else "FAIL %d\n  %s" % [_failed.size(), "\n  ".join(_failed)])
	DirAccess.remove_absolute(target)
	quit(0 if _failed.is_empty() else 1)


## A film from the disc's own file: its frames and size, and the pictures of its first frame, one in its
## midst and its last, and the first again after them.
func _check_film(film: String, meant: Array) -> void:
	var strip := FilmStrip.new()
	if not strip._open_original(OriginalFilm.PATH % film, film in FilmStrip.CLEAR_FILMS):
		_check(false, "no film " + film)
		return
	var sums := {}
	for frame: int in [strip.frames / 2, strip.frames - 1, 0]:
		sums[frame] = sum_of("", strip.image(frame)).get_slice(" ", 1)
	var found := [strip.frames, strip.width, strip.height, sums[strip.frames - 1], sums[strip.frames / 2], sums[0]]
	_check(str(found) == str(meant.map(func(value: Variant) -> Variant: return int(value) if value is float else value)), "the film %s is %s, not %s" % [film, found, meant])


## A song begun in its midst (MUSIC.INI's StartList) sounds as the disc's file does from there: the
## squeezed samples are held against the file's own, second by second of the first three.
func _check_song(copy: OriginalCopy) -> void:
	var songs: Array = JSON.parse_string(FileAccess.get_file_as_string(OriginalTables.MUSIC))["songs"]
	var begun: Array = songs.filter(func(song: Variant) -> bool: return song != null and (song["start"] as Array).any(func(at: float) -> bool: return at > 1.0))
	_check(not begun.is_empty(), "no song begins in its midst")
	for song: Dictionary in begun.slice(0, 1):
		var from: float = song["start"].filter(func(at: float) -> bool: return at > 1.0)[0]
		var stream := load(song["file"]) as AudioStreamWAV
		var bytes := copy.read("MUSIC/%s.WAV" % str(song["file"]).get_file().get_basename().to_upper())
		var plain := AudioStreamWAV.load_from_buffer(bytes, {})
		var playing := stream.instantiate_playback()
		playing.start(from)
		var heard := playing.mix_audio(stream.mix_rate / AudioServer.get_mix_rate(), int(3 * AudioServer.get_mix_rate()))
		var with := plain.instantiate_playback()
		with.start(from)
		var meant := with.mix_audio(plain.mix_rate / AudioServer.get_mix_rate(), heard.size())
		var off := 0.0
		var loud := 0.0
		for index in heard.size():
			off += heard[index].distance_squared_to(meant[index])
			loud += meant[index].length_squared()
		_check(loud > 0.0 and off < loud * 0.01, "%s from %.1f s is another sound: %.4f of its strength off" % [song["file"], from, off / maxf(loud, 0.0001)])


func _check(holds: bool, what: String) -> void:
	if not holds:
		_failed.append(what)


## A picture's size and the sum of what shows of it: an empty pixel counts the same whatever is under it.
static func sum_of(path: String, image: Image) -> String:
	var plain := image.duplicate() as Image
	plain.convert(Image.FORMAT_RGBA8)
	plain.premultiply_alpha()
	for rect: Rect2i in LEFT_OUT.get(path, []):
		plain.fill_rect(rect, Color.TRANSPARENT)
	var hash := HashingContext.new()
	hash.start(HashingContext.HASH_MD5)
	hash.update(plain.get_data())
	return "%dx%d %s" % [plain.get_width(), plain.get_height(), hash.finish().hex_encode()]


## A table's sum, whatever its spacing.
static func sum_of_json(path: String) -> String:
	return JSON.stringify(JSON.parse_string(FileAccess.get_file_as_string(path)), "", false).md5_text()
