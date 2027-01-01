class_name FilmStrip
extends RefCounted

## A film's frames, by their number. The original's own is the disc's file, as the import from the
## player's copy keeps it (OriginalFilm). The upscaled ones and some of ny's are frame packs, as the decoded
## films from tools/convert_video.py are: "HDMV", the frame count, the rate, the size, the offsets, then
## the JPEG frames. The rest of ny's are Ogg Theora, which a player of the engine's plays (texture()).
## Such a film may have bigger frames; width and height stay.

var frames := 0
var fps := 10.0
var width := 0
var height := 0
## The pack's last frame is Smacker's ring frame (RING_FILMS): it is shown only going round.
var ring := false
var _file: FileAccess
var _offsets := PackedInt64Array()
var _original: OriginalFilm
var _clear := false
## Which of the film's pictures each frame shows (WORDS), or empty when it is its own.
var _order := PackedInt32Array()
## What texture() gives for a film that is not Theora.
var _texture: ImageTexture
## A Theora film, the pictures in it, the rate it has in its file, its player and the picture last asked for.
var _stream: VideoStream
var _pictures := 0
var _own_fps := 10.0
var _player: VideoStreamPlayer
var _asked := -1

## The original's films that lie over a picture: their black is empty.
const CLEAR_FILMS := ["hyarda", "hyardb", "hyardc", "manim1", "globe", "hfanim1", "hfanim2", "hfanim3", "hfanim4", "hfanim5", "hfanim6", "hfanim7"]
## The packs of the closing films were made with the intro's 12 frames a second. Their own heads say 10,
## and EXTRO2's sound lasts 82.5 seconds, as its 825 frames then do.
const END_FILMS := ["extro1", "extro2"]
const END_RATE := 10.0
## "HDMV"
const PACK_MAGIC := 0x564D4448
## "RIFF", a WebP's first four bytes; its length less 8 is the next four.
const RIFF_MAGIC := 0x46464952


## "Grafikk: ny"'s own films, where it has one (tools/comfyui/films_ny/): the ship sheet's scenes,
## the Chronik's globe, the round screen's flags, the town's fire, the seven promotions and the two
## ends; and the news boards' films (tools/comfyui/news_ny/): the large board's ESCR A, B and C and
## the small board's ESCRD sailor.
## Each keeps its original's frame count, rate and size, with bigger frames: a pack in its header, a
## Theora film in NY_FILMS, with how many pictures it holds.
const NY_FILM := "res://assets_hd/video/ny/%s.hdfilm"
const NY_THEORA := "res://assets_hd/video/ny/%s.ogv"
const NY_FILMS := "res://src/data/films_ny.json"
static var _ny_films := {}

## The original's films with Smacker's ring frame (SMK2 header flag 1, read from
## oldgame-no/MERGED/ANIM; notes/ghidra/screens.md): an extra last frame that puts back the first
## picture, so a film goes round from its last frame to its second. ffmpeg decodes it as one more
## frame, and the packs keep it. A film played once never shows it.
const RING_FILMS := ["brigg", "korvette", "fregatte", "fleute", "galeone", "globe",
	"hwatera", "hwaterb", "hwaterc", "hyarda", "hyardb", "hyardc", "sanim1", "sanim2", "sanim3",
	"sanim4", "sanim5", "escra03", "escra06b", "escrc01", "escrc02", "escrc03", "escrc04", "escrc05",
	"escrc06", "escrc07", "extro1", "rank1", "rank2", "rank3", "rank4", "rank5", "rank6", "rank7"]
## Ny's own films that end on their first picture as a ring frame does: the five ship films, the
## promotions and the end under a loss. Ny's globe turns over all its 33 frames, and its flags are ten
## frames with none. Ny's news films have none either: where the original ends on a ring frame (ESCRA03,
## ESCRA06B, ESCRC01..07), ny's last frame goes on with the film, and a news board, playing it once,
## holds it.
const NY_RING_FILMS := ["brigg", "korvette", "fregatte", "fleute", "galeone",
	"rank1", "rank2", "rank3", "rank4", "rank5", "rank6", "rank7", "extro1"]


## The small news board's sailor says the news, and in each language his films are of another length. Ny's
## were made to the Norwegian voice, so in another language they show their pictures in an order of its own:
## language -> film -> the picture for each frame of that language's film (tools/comfyui/news_ny/sailor_words.py).
const WORDS := "res://src/data/sailor_words.json"
static var _words := {}


static func words_for(film: String) -> Array:
	if _words.is_empty() and FileAccess.file_exists(WORDS):
		_words = JSON.parse_string(FileAccess.get_file_as_string(WORDS))
	return (_words.get(GameText.language, {}) as Dictionary).get(film, [])


## A film's sound, in the language of the game where it has one of its own.
static func sound_for(film: String) -> String:
	return GameText.own(OriginalSounds.FILM % film)


## The file a film plays from in the look now on: ny's own, else the upscaled one (a checkout's, or the
## one made on the player's machine, OriginalSharp), else the original's. A film is opened as it starts, so one started after a switch of "Grafikk" is the new
## look's.
static func path_for(film: String) -> String:
	for ny: String in [NY_THEORA % film, NY_FILM % film] if GraphicsOptions.scenes else []:
		if FileAccess.file_exists(ny):
			return ny
	return classic_path(film)


static func classic_path(film: String) -> String:
	var spoken := GameText.own(OriginalFilm.PATH % film)
	if spoken != OriginalFilm.PATH % film:
		return spoken
	# Upscaled films have bigger frames; width and height stay.
	for big: String in ["res://assets_hd/video/%s.hdfilm" % film, OriginalSharp.film_file(film)] if Style.use_hd else []:
		if FileAccess.file_exists(big):
			return big
	var pack := "res://assets/video/%s.pack" % film
	return pack if FileAccess.file_exists(pack) else OriginalFilm.PATH % film


func open(film: String) -> bool:
	var path := path_for(film)
	var ny := path in [NY_THEORA % film, NY_FILM % film]
	ring = film in (NY_RING_FILMS if ny else RING_FILMS)
	if path.get_extension() == OriginalFilm.PATH.get_extension():
		return _open_original(path, film in CLEAR_FILMS)
	if not (_open_theora(film, path) if path == NY_THEORA % film else _open_pack(path)):
		return false
	if film in END_FILMS:
		fps = END_RATE
	ring = ring and frames > 2
	var words := words_for(film) if ny else []
	if not words.is_empty():
		_order = PackedInt32Array(words)
		frames = _order.size()
	return true


func _open_pack(path: String) -> bool:
	_file = FileAccess.open(path, FileAccess.READ)
	if _file == null or _file.get_32() != PACK_MAGIC:
		_file = null
		return false
	frames = _file.get_32()
	fps = _file.get_float()
	width = _file.get_32()
	height = _file.get_32()
	_offsets.resize(frames + 1)
	for index in frames + 1:
		_offsets[index] = _file.get_32()
	return true


func _open_theora(film: String, path: String) -> bool:
	if _ny_films.is_empty():
		_ny_films = JSON.parse_string(FileAccess.get_file_as_string(NY_FILMS))
	var facts: Dictionary = _ny_films.get(film, {})
	_stream = load(path) as VideoStream if not facts.is_empty() else null
	if _stream == null:
		return false
	frames = int(facts["frames"])
	_pictures = int(facts["pictures"])
	_own_fps = float(facts["fps"])
	fps = _own_fps
	width = int(facts["width"])
	height = int(facts["height"])
	return true


func _open_original(path: String, clear: bool) -> bool:
	_original = OriginalFilm.open(FileAccess.get_file_as_bytes(path)) if FileAccess.file_exists(path) else null
	if _original == null:
		return false
	_clear = clear
	frames = _original.frames
	fps = _original.fps
	width = _original.width
	height = _original.height
	ring = ring and frames > 2
	return true


## A frame pack's bytes, from its frames' own.
static func pack(pictures: Array[PackedByteArray], rate: float, wide: int, high: int) -> PackedByteArray:
	var head := PackedByteArray()
	head.resize(20 + 4 * (pictures.size() + 1))
	head.encode_u32(0, PACK_MAGIC)
	head.encode_u32(4, pictures.size())
	head.encode_float(8, rate)
	head.encode_u32(12, wide)
	head.encode_u32(16, high)
	var at := head.size()
	for index in pictures.size() + 1:
		head.encode_u32(20 + 4 * index, at)
		if index < pictures.size():
			at += pictures[index].size()
	for picture in pictures:
		head.append_array(picture)
	return head


## The frame a film played once ends on and holds: the last before a ring frame.
func last_frame() -> int:
	return frames - 2 if ring else frames - 1


## The frame shown count frames into a film going round: after a ring frame it goes on from frame 1,
## as Smacker plays a ring, so one pass is frames - 1 long; without one it starts again at 0.
func looped(count: int) -> int:
	if count < frames:
		return count
	if ring:
		return 1 + (count - 1) % (frames - 1)
	return count % maxi(1, frames)


## One pass of a film going round, in seconds.
func loop_seconds() -> float:
	return (frames - 1 if ring else frames) / maxf(1.0, fps)


## A frame as host is to draw it; each call gives the film's one texture, with that frame in it. Call it as the
## frame changes, in the film's own time: between two calls a Theora film goes on by itself.
func texture(frame: int, host: Node) -> Texture2D:
	if _stream != null:
		return _play_to(_picture(frame), host)
	var picture := image(frame)
	if picture != null and _texture == null:
		_texture = ImageTexture.create_from_image(picture)
	elif picture != null:
		_texture.update(picture)
	return _texture


## A frame's picture by itself. Without a window (--headless) a Theora film's has the size and not the picture.
func image(frame: int) -> Image:
	if _original != null:
		return _original.picture(frame, _clear)
	if _stream != null:
		return _play_to(_picture(frame), (Engine.get_main_loop() as SceneTree).root, true).get_image()
	frame = _picture(frame)
	# Ny's pictures and those drawn over a picture are WebP; the rest are JPEG. A picture ny shows again is
	# in its pack once (films_ny/pack.py), so the next frame's offset is no end of it: a WebP has its own length.
	_file.seek(_offsets[frame])
	var webp := _file.get_32() == RIFF_MAGIC
	var length := _file.get_32() + 8 if webp else _offsets[frame + 1] - _offsets[frame]
	_file.seek(_offsets[frame])
	var bytes := _file.get_buffer(length)
	var picture := Image.new()
	var failed := picture.load_webp_from_buffer(bytes) if webp else picture.load_jpg_from_buffer(bytes)
	return null if failed != OK else picture


## The film's picture that a frame shows. A Theora film has neither its ring frame, which is its first picture,
## nor the one it holds at its end more than once.
func _picture(frame: int) -> int:
	if not _order.is_empty():
		frame = _order[frame]
	if _stream == null:
		return frame
	return 0 if ring and frame == frames - 1 else mini(frame, _pictures - 1)


# The engine's player shows picture number (its position x the film's rate), rounded down, and keeps the last one when
# it is done (measured in 4.8, notes/remake.md). Going to a picture shows it at once, and costs the pictures between it and the
# whole one before it (films_ny/pack.py's KEYFRAME), a millisecond or two each. So a film that is played on runs by
# itself, and its pace is changed a little when it is not where the frames asked for are; only the first picture, a
# film's going round, a large gap, and the sailor's pictures in another language's order are gone to.
## This many pictures behind, the player catches up by running faster; further behind, or ahead, it goes there.
const CATCH_UP := 24.0
const MOST_AHEAD := 1.5
const FASTEST := 8.0


func _play_to(picture: int, host: Node, exactly := false) -> Texture2D:
	if not is_instance_valid(_player):
		_player = VideoStreamPlayer.new()
		_player.visible = false
		_player.stream = _stream
		host.add_child(_player, false, Node.INTERNAL_MODE_BACK)
		_asked = -1
	if picture == _asked:
		return _player.get_video_texture()
	var at := _player.stream_position * _own_fps if _player.is_playing() else float(_pictures)
	var behind := picture - at
	var goes_on := not exactly and _order.is_empty() and not _player.paused and _asked >= 0 and picture > _asked
	_asked = picture
	if goes_on and behind > -MOST_AHEAD and behind < CATCH_UP:
		_player.speed_scale = fps / _own_fps * clampf(1.0 + behind * 0.5, 0.25, FASTEST)
		return _player.get_video_texture()
	if not _player.is_playing():
		_player.play()
	_player.paused = exactly or not _order.is_empty()
	_player.speed_scale = fps / _own_fps
	_player.stream_position = (picture + 0.02) / _own_fps
	return _player.get_video_texture()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and is_instance_valid(_player):
		_player.queue_free()
