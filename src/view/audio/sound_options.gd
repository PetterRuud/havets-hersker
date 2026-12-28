class_name SoundOptions
extends RefCounted

## What the Soundoptionen board sets. The original keeps it in setup.ini, section SOUND: the
## three volumes (0x3bb4ae, 0x2d93a2, 0x2890d2) and MouseClicks and TimeTicks (0x193a5c,
## 0x193a5d, both on at first). See notes/ghidra/menus-sound.md "Sound options".

const BUSES := {"effects": "Effects", "speech": "Speech", "music": "Music"}
## The rows of the board, in its order.
const ROWS := ["effects", "speech", "music", "clicks", "ticks"]
const VOLUME_STEP := 5

static var path := UserFiles.at("setup.ini")
## The setup tool's [SOUND] (SETUP\_SNDSET.EXE): Effects = 50, which the board shows as 50 / 3 x 5
## = 80% (FUN_0001f250), Music and Speech 100. MouseClicks and TimeTicks are not written, so the
## data's 1 stands.
static var values := {"effects": 80, "speech": 100, "music": 100, "clicks": true, "ticks": true}


static func load_file() -> void:
	var file := ConfigFile.new()
	if file.load(path) == OK:
		for key in values.keys():
			values[key] = file.get_value("SOUND", key, values[key])
	apply()


static func save() -> void:
	var file := ConfigFile.new()
	file.load(path)
	for key in values.keys():
		file.set_value("SOUND", key, values[key])
	file.save(path)


## The Optionstafel's rows, kept for every game. The original holds them per human in the game.
static func load_options(options: Dictionary) -> void:
	var file := ConfigFile.new()
	if file.load(path) == OK:
		for key in options.keys():
			options[key] = file.get_value("OPTIONS", key, options[key])


static func save_options(options: Dictionary) -> void:
	var file := ConfigFile.new()
	file.load(path)
	for key in options.keys():
		file.set_value("OPTIONS", key, options[key])
	file.save(path)


## 0x1f3a0: an arrow raises or lowers a volume by a step, within 0..100; on a switch either
## arrow turns it over.
static func change(row: int, up: bool) -> void:
	var key: String = ROWS[row]
	if values[key] is bool:
		values[key] = not bool(values[key])
	else:
		values[key] = clampi(int(values[key]) + (VOLUME_STEP if up else -VOLUME_STEP), 0, 100)
	apply()


## The original changes the sound as the arrows are clicked, so the board can be heard.
static func apply() -> void:
	for key in BUSES.keys():
		var bus := _bus(str(BUSES[key]))
		var volume := int(values[key])
		AudioServer.set_bus_mute(bus, volume <= 0)
		AudioServer.set_bus_volume_db(bus, volume_db(key, volume))


## The original scales each volume linearly: the speech's level times the percent / 100
## (0x130699), the effects as percent / 5 × 3 of the sample driver's 64 (FUN_00134be0, 0x132d0a),
## both a linear amplitude, which is Godot's linear_to_db. The music is the digital songs
## (MUSIC\*.WAV), and measured on the real game (2026-11-09, DOSBox-X recording SONG1 against its
## file, 5% steps) its gain falls in a straight line from 1 at 100% to nothing at 47%:
## clamp((v - 47) / 53, 0, 1), within 0.025 of every step; 45% and below are silent.
const MUSIC_SILENT := 47.0
static func volume_db(key: String, volume: int) -> float:
	if key == "music":
		var gain := clampf((volume - MUSIC_SILENT) / (100.0 - MUSIC_SILENT), 0.0, 1.0)
		return linear_to_db(gain) if gain > 0.0 else -80.0
	var share := maxf(volume, 1) / 100.0
	return linear_to_db(share)


static func _bus(bus_name: String) -> int:
	var index := AudioServer.get_bus_index(bus_name)
	if index < 0:
		AudioServer.add_bus()
		index = AudioServer.bus_count - 1
		AudioServer.set_bus_name(index, bus_name)
		AudioServer.set_bus_send(index, "Master")
	return index
