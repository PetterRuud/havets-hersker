class_name Jukebox
extends Node

## The music: DATA/MUSIC.INI as src/data/music.json. Every request in the binary asks for the
## song at once (FUN_001336d0 with ebx 1), so the break lists are never waited for. A song
## that ends takes the next from its 16-slot table (FUN_00132eb0); one counter, 0x23151c,
## picks that and the StartList place. See notes/ghidra/menus-sound.md "Music".

## The fade's length is the remake's; the timing behind 0x2890ca is not read.
const FADE_TIME := 0.35
const START_MENU := 0
const PRE_BATTLE := 8
const BATTLE := 9
const RESULTS := 12
const STATISTICS := 21
const HALL := 22
const CHRONICLE := 23
const CREDITS := 27
const ROUNDS := 20
const RANK := 28
const WINNER := 35
const BATTLE_NEWS := 18
const PIRATE_NEWS := 19
## 1.3's screens: the harbor and the kontor 5 or 6 (harbor_song), the transfer 12 (0xcbf20, the
## same number as the battle's results), the town 21 (0x11242c, as the book's).
const HARBOR := 5
const TROPICAL_HARBOR := 6
const TRANSFER := 12
const TOWN := 21
## 0xcbf40: the goods (numbered as trade_goods.json's frames) whose port has song 6.
const TROPICAL_GOODS: Array[int] = [1, 2, 3, 6, 7, 8, 12, 13]

var songs: Array = []
var current := -1
var counter := 0
## 0x1de5a0: alternates the songs of a kind of news.
var news_turn := 0
var _player: AudioStreamPlayer
var _fade: Tween


func _ready() -> void:
	songs = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/music.json"))["songs"]
	_player = AudioStreamPlayer.new()
	_player.bus = "Music"
	_player.finished.connect(_on_finished)
	add_child(_player)


func request(song: int) -> void:
	if song == current and _player.playing:
		return
	current = song
	var entry: Variant = songs[song] if song >= 0 and song < songs.size() else null
	if entry == null:
		stop()
		return
	var stream := load(str(entry["file"])) as AudioStream
	if stream == null:
		return
	var starts: Array = entry["start"]
	var from := 0.0
	if not starts.is_empty():
		from = float(starts[counter % starts.size()])
		counter += 1
	# 0x2890ca: the old song fades out shortly before the new one starts.
	if _player.playing and is_inside_tree():
		if _fade != null:
			_fade.kill()
		_fade = create_tween()
		_fade.tween_property(_player, "volume_db", -40.0, FADE_TIME)
		_fade.tween_callback(_start.bind(stream, from))
	else:
		_start(stream, from)


func _start(stream: AudioStream, from: float) -> void:
	_player.volume_db = 0.0
	_player.stream = stream
	_player.play(from)


func stop() -> void:
	# A fade under way would start its song after the stop.
	if _fade != null:
		_fade.kill()
		_fade = null
	_player.stop()
	_player.volume_db = 0.0
	current = -1


## Stops the song and drops its stream, before the game quits (Game.quit_game).
func let_go() -> void:
	stop()
	_player.stream = null


func is_playing() -> bool:
	return _player.playing


## 0xcbf40 (from the harbor's 0xcb82f and the kontor's 0x10f449): song 6 when either of the port's
## two products (+0x17, +0x19, the first two of its "produces") is cotton, slaves, spices, coffee,
## tobacco, sugar, ivory or carpets, else song 5.
static func harbor_song(world: World, port: Dictionary) -> int:
	for good_id in (port.get("produces", []) as Array).slice(0, 2):
		if int((world.goods.get(good_id, {}) as Dictionary).get("frame", 0)) in TROPICAL_GOODS:
			return TROPICAL_HARBOR
	return HARBOR


## 0x9b3b1: with nothing playing, one of songs 1 to 3.
func main_loop() -> void:
	if not is_playing():
		request(1 + news_turn % 3)
		news_turn += 1


## The box functions' own songs, base + i % 2, where the film tells the box and the mood would
## not (read 2026-11-08, notes "Music"): ESCRA08 new pirate (FUN_000c3c40) and ESCRA09 pirate
## fight (FUN_000c40c0) ask 18; ESCRA05, the sites' ruin (FUN_000be860, FUN_000bf7a0), 15 + i % 3;
## ESCRA06, a new ship by hull (FUN_000c2330), 13 + i % 2 (read 2026-11-09). [base, spread].
const FILM_SONGS := {"escra08": [18, 2], "escra09": [18, 2], "escra05": [15, 3], "escra06": [13, 2]}


## The boxes: good news 13 or 14, bad news 15 or 16 (`add edx, 0xd` and `0xf` at their sites). A box
## whose own song is read (a report's "box_song", or its film in FILM_SONGS) asks that base + i % 2.
func news(mood: String, film := "", base := -1, spread := 2) -> void:
	if base < 0:
		var key := film.left(7)
		if FILM_SONGS.has(key):
			base = int(FILM_SONGS[key][0])
			spread = int(FILM_SONGS[key][1])
	if base >= 0:
		request(base + news_turn % maxi(1, spread))
		news_turn += 1
		return
	match mood:
		"good":
			request(13 + news_turn % 2)
		"bad":
			request(15 + news_turn % 2)
		"battle":
			request(BATTLE_NEWS)
		"pirate":
			request(PIRATE_NEWS)
		_:
			return
	news_turn += 1


## FUN_00132eb0, at the end of a song.
func next_song(song: int) -> int:
	var table: Array = songs[song]["next"]
	var next := int(table[counter % 16])
	counter += 1
	return next


func _on_finished() -> void:
	if current < 0:
		return
	var next := next_song(current)
	current = -1
	if next >= 0:
		request(next)
