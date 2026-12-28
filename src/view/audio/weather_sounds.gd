class_name WeatherSounds
extends RefCounted

## The weather's sounds, screen by screen, as 1.3 sets them ("Weather sounds" in
## notes/ghidra/menus-sound.md). Each screen loads its sounds by the local wind at its own spot
## when it opens and starts its beds, loops at a note and a volume, from its loop; its one-shots
## (gulls, the dog, the wharf, the church bells, thunder) come on timers.
##
## A layer is {sound, note, volume, pan}: the sound is a file of assets/sound, the note 0x3c plays
## it as recorded and each step is a semitone (the mixer's table 0x7fb00), the volume runs 0..127
## and the pan 0 (left), 0x8000 (the middle, every slot's own until set, 0x7f6a0) to 0xffff (right).
##
## The static part chooses (tests/weather_sounds.gd); an instance runs a screen's timers for
## Game._ambience.

## 0x3c, the note every bed is started at.
const NOTE := 0x3c
## 0xcc0e0, 0xb3580: the second voice of a bed, four semitones down.
const LOW_NOTE := 0x38
const CENTRE := 0x8000
## The local wind (0x166f0's strength) of a storm, and under which it is calm. Both need the storm
## option (0x1a74ad, from level 2): without it the weather is always the breeze's.
const STORM_WIND := 14
const CALM_WIND := 2

## The town's bed by its kind (+0x15d, World.town_kind), `0x1378cf`..`0x1379aa`.
const TOWN_BEDS := {2: "jungle", 3: "forest", 4: "mountain", 5: "forest", 6: "forest"}
## 0xcc590's table at 0x15f2b8: the bells' notes, one a 0.9 s step, 0 a rest. Two rings and then the
## hour, struck at note 53, the last step 2 x hour + 5 on a twelve-hour clock.
const BELLS: Array[int] = [60, 53, 0, 60, 53, 0, 0, 53, 0, 53, 0, 53, 0, 53, 0, 53, 0, 53, 0, 53, 0, 53, 0, 53, 0, 53, 0, 53, 0, 53, 0]
## 0x137e30's chain for a cell with no lot (3): random(6) picks the first link, and a link whose
## test fails hands on to the next one (the table at 0x137e18). Each link is a slot of the town's
## set (town_set) and its test: "always" (0x1376d0), "stream" (0x137770, the water bit 0x12d50),
## or the town kinds it holds for (0x137750 4, 0x137730 5, 0x1376e0 2, 0x137700 0, 3, 4, 5, 6).
## Past the last link nothing sounds.
const TOWN_CHAIN: Array = [
	[0xc, "always"], [0xb, "stream"], [0x10, [4]], [0xe, [5]], [0xd, [2]], [0xf, [0, 3, 4, 5, 6]],
]


static func storm(strength: int, level: int) -> bool:
	return level >= Balance.STORM_LEVEL and strength >= STORM_WIND


static func calm(strength: int, level: int) -> bool:
	return level >= Balance.STORM_LEVEL and strength < CALM_WIND


## "storm", "calm" or "breeze": what a screen's set changes with.
static func weather_class(strength: int, level: int) -> String:
	return "storm" if storm(strength, level) else "calm" if calm(strength, level) else "breeze"


## 0xcbb30 at sea and 0xb3030 for a sea battle: the storm, the empty slot `0x353278` in a calm (no
## file at all, so nothing is heard), else the breeze (FILES.INI's breeze_wav, wind.wav).
static func sea_sound(strength: int, level: int) -> String:
	if storm(strength, level):
		return "storm"
	if calm(strength, level):
		return ""
	return "wind"


static func layer(sound: String, note: int, volume: int, pan := CENTRE) -> Dictionary:
	return {"sound": sound, "note": note, "volume": volume, "pan": pan}


## The beds of a screen, at the local wind `strength` and the game's `level`. The screens:
## - "chart": none. The chart loads its sounds (0xb1d50) but plays only the clock; its storm, wind
##   and coast are the lookout's.
## - "harbor" (0xcb1e0 by way of 0xcc0e0, also under the ship-buying box 0xc81d0) and "kontor"
##   (0x10f310): the coast at 0x3c and at 0x38, the low voice held off while the church rings
##   (`church`) or the fort's ruin burns (`fire`, which adds fire.wav at 0x3c).
## - "transfer" (0xaea60 by way of 0xcc0e0, with 0xcbb30's sea set): the sea's sound at 0x3c and 0x38.
## - "battle" (0x4d940, 0xb3580): a port's battle (`port`) the coast at 0x3c and 0x38 whatever the
##   wind, and fire.wav at 0x3c and volume 96 once the fort is 80 damaged (`fire`, 0xb34f0); a
##   sea battle the sea's sound at 0x3c and 0x38.
## - "lookout" (0xf5db0): a fleet's (0xb1700) is the storm, else the coast with a harbor on its cell
##   (`harbor`), else nothing in a calm, else the wind; a port's (`port`, 0xb1350) the coast at
##   volume 40 in a calm, else the storm, else the coast. Either is a pair, left at note
##   0x38 + x % 5 and right at 0x38 + (x + 2) % 5, `x` the object's pixel on the map.
## - "town" (0x1377d0, 0x137da0): its land's sound by `kind` at volume 64, and the stream at 44
##   when a cell of the town has the water bit (`stream`, 0x12d50).
static func beds(screen: String, strength: int, level: int, place: Dictionary = {}) -> Array:
	var fire := bool(place.get("fire", false))
	match screen:
		"harbor", "kontor":
			var coast := [layer("coast", NOTE, 100)]
			if fire:
				coast.append(layer("fire", NOTE, 100))
			elif not bool(place.get("church", false)):
				coast.append(layer("coast", LOW_NOTE, 100))
			return coast
		"transfer":
			return _bed_pair(sea_sound(strength, level), 100)
		"battle":
			if not bool(place.get("port", false)):
				return _bed_pair(sea_sound(strength, level), 100)
			var shore := _bed_pair("coast", 100)
			if fire:
				shore.append(layer("fire", NOTE, 96))
			return shore
		"lookout":
			var x := int(place.get("x", 0))
			if bool(place.get("port", false)):
				if calm(strength, level):
					return _lookout_pair("coast", 40, x)
				return _lookout_pair("storm" if storm(strength, level) else "coast", 100, x)
			if storm(strength, level):
				return _lookout_pair("storm", 100, x)
			if bool(place.get("harbor", false)):
				return _lookout_pair("coast", 100, x)
			if calm(strength, level):
				return []
			return _lookout_pair("wind", 100, x)
		"town":
			var land := [layer(str(TOWN_BEDS.get(int(place.get("kind", 0)), "meadow")), NOTE, 64)]
			if bool(place.get("stream", false)):
				land.append(layer("stream", NOTE, 44))
			return land
	return []


## The sound names of `beds`, for the test and the notes.
static func names(screen: String, strength: int, level: int, place: Dictionary = {}) -> Array[String]:
	var found: Array[String] = []
	for entry: Dictionary in beds(screen, strength, level, place):
		if not found.has(str(entry["sound"])):
			found.append(str(entry["sound"]))
	if gulls(screen, strength, level, place):
		found.append("seagull")
	if thunder(screen, strength, level, place):
		found.append("thunder")
	return found


## Whether the screen's gulls cry: the harbor's and the kontor's unless in a storm (0xcbb30 loads
## seagull.wav only then) or while the church rings (0xcc250); the lookout's unless in a storm, a
## fleet's only berthed or on a harbor's cell (0xb15e0, 0xb1a90).
static func gulls(screen: String, strength: int, level: int, place: Dictionary = {}) -> bool:
	if storm(strength, level):
		return false
	match screen:
		"harbor", "kontor":
			return not bool(place.get("church", false))
		"lookout":
			return bool(place.get("port", false)) or bool(place.get("harbor", false))
	return false


## Whether thunder sounds: the harbor's three bolts (0xc7020) and the lookout's (0xf5b81, a fleet's
## only, with no harbor on its cell) in a storm, and the town in a storm (0x137780, 0x137e30).
static func thunder(screen: String, strength: int, level: int, place: Dictionary = {}) -> bool:
	if not storm(strength, level):
		return false
	match screen:
		"harbor", "town":
			return true
		"lookout":
			return not bool(place.get("port", false)) and not bool(place.get("harbor", false))
	return false


## 0x1377d0, as the town opens: the one-shots of its land in slots 0xb..0x10 and of its works in
## 0x11..0x13, each chosen once for the visit. `kind` is the town's (+0x15d, World.town_kind),
## `stream` the water bit, `roll` gives random(n) (randi() % n when not given). The pond's frogs
## and the duck need the water; the birds go by the kind; cricket.wav (0x355218) is never loaded.
## The original loads 0xb..0x10 and then 0x11..0x13 only while the loading has taken under ten
## seconds (0x3e8 hundredths), which on today's machines it always has.
static func town_set(kind: int, stream: bool, roll: Callable = Callable()) -> Dictionary:
	var pick := roll if roll.is_valid() else _roll
	var found := {}
	if stream:
		found[0xb] = "toat1" if int(pick.call(3)) == 0 else "toat2" if int(pick.call(2)) else "duck"
	if kind == 2:
		found[0xd] = "bird1" if int(pick.call(3)) == 0 else "bird2" if int(pick.call(2)) else "bird7"
	if kind == 5:
		found[0xe] = "bird3" if int(pick.call(3)) == 0 else "bird4" if int(pick.call(2)) else "owl"
	if kind in [0, 3, 4, 5, 6]:
		found[0xf] = "bird5" if int(pick.call(2)) else "bird6"
	if kind == 4:
		# 0x137b43 rolls random(2) and loads partridg.wav either way.
		pick.call(2)
		found[0x10] = "partridg"
	found[0xc] = "dog"
	match kind:
		1:
			found[0x11] = "saw"
			found[0x12] = "knock1"
			found[0x13] = "dog"
		0:
			found[0x11] = "cock" if int(pick.call(2)) else "pig"
			found[0x12] = "horse" if stream else "goose"
			found[0x13] = "cow1" if int(pick.call(2)) else "cow2"
		2, 3, 4, 5, 6:
			found[0x11] = "knock2"
			found[0x12] = "knock2"
			found[0x13] = "dog"
	return found


## 0x137e30, the town's tick: what a cell of kind `cell` (0x12bf0) sounds, a layer or {}. With no
## lot (3) a link of TOWN_CHAIN; on a product's site (1, 2) one of the works (0x11..0x13) by
## random(3); on any other cell, in a storm (0x137780), thunder half the time. Each at a note
## 0x3d - random(3) (the land's last link 0xf at 0x3c), volume 0x7f - random(0x50), hard left or
## hard right (0x82cf0); thunder at 0x32 - random(5), volume 20 + random(10), in the middle.
static func town_shot(cell: int, kind: int, stream: bool, sounds: Dictionary, stormy: bool, roll: Callable = Callable()) -> Dictionary:
	var pick := roll if roll.is_valid() else _roll
	var note := 0x3d - int(pick.call(3))
	var slot := -1
	if cell == 3:
		var start := int(pick.call(6))
		for link in range(start, TOWN_CHAIN.size()):
			var test: Variant = TOWN_CHAIN[link][1]
			if test is String and (test == "always" or (test == "stream" and stream)) or test is Array and (test as Array).has(kind):
				slot = int(TOWN_CHAIN[link][0])
				break
		if slot < 0:
			return {}
		if slot == 0xf:
			note = NOTE
	elif cell == 1 or cell == 2:
		slot = 0x11 + int(pick.call(3))
	else:
		if not stormy or int(pick.call(100)) >= 50:
			return {}
		var loud := 20 + int(pick.call(10))
		return layer("thunder", 0x32 - int(pick.call(5)), loud)
	if not sounds.has(slot):
		return {}
	var pan := 0 if int(pick.call(2)) else 0xffff
	return layer(str(sounds[slot]), note, 0x7f - int(pick.call(0x50)), pan)


static func _roll(n: int) -> int:
	return randi() % n


static func _bed_pair(sound: String, volume: int) -> Array:
	if sound == "":
		return []
	return [layer(sound, NOTE, volume), layer(sound, LOW_NOTE, volume)]


## 0xb1350 and 0xb1700: the pan is set on the slot before each play, so each voice keeps its own.
static func _lookout_pair(sound: String, volume: int, x: int) -> Array:
	return [layer(sound, LOW_NOTE + posmod(x, 5), volume, 0), layer(sound, LOW_NOTE + posmod(x + 2, 5), volume, 0xffff)]


## 0xcc590, kept for the whole game as the original's globals are: the step (0x15f2b4, 255 until
## the first ringing) and the hour last rung (0x363bd8).
static var _bell_step := 255
static var _bell_hour := 0

## The screen whose timers run, and their clocks in seconds (the original's in hundredths).
var _screen := ""
var _gull_wait := 0.0
var _wharf_wait := 0.0
var _dog_wait := 0.0
var _bell_wait := 0.0
var _land_wait := 0.0
## The town's one-shots of this visit (town_set), and the town they were chosen for.
var _town_sounds := {}
var _town_key := ""
## The church is ringing (0xcc590's flag at the screen's +0x1bd0): no gulls, no low coast.
var ringing := false


## The one-shots of a frame. `cells` gives the town's lot kind at a cell 0..49 (0x12bf0).
func run(delta: float, voices: Voices, screen: String, strength: int, level: int, place: Dictionary = {}, cells: Callable = Callable()) -> void:
	if screen != _screen:
		_screen = screen
		_gull_wait = 0.0
		_wharf_wait = 0.0
		_dog_wait = 0.0
		_land_wait = 0.0
		_town_key = ""
		ringing = false
	match screen:
		"harbor", "kontor":
			if screen == "harbor":
				_dog(delta, voices)
			# The gulls go by the bells' flag as the last frame left it (0xcb1e0 asks before 0xcc590).
			if gulls(screen, strength, level, place) and not ringing:
				_harbor_gull(delta, voices)
			_church(delta, voices)
			# 0xcb1e0: the wharf runs while the yard's state +0x232d is 0, a hull in work (0xc65b0,
			# World.yard_busy); otherwise 0xcc470 cuts its saw and hammer.
			if screen == "harbor":
				if bool(place.get("building", false)):
					_wharf(delta, voices)
				elif voices.weather_playing("saw") or voices.weather_playing("knock1"):
					voices.weather_stop("saw")
					voices.weather_stop("knock1")
		"lookout":
			_gull_wait += delta
			# 0xb15e0, 0xb1a90: every half second, one in ten, a gull anywhere from left to right.
			if _gull_wait > 0.5:
				_gull_wait = 0.0
				if randi() % 100 < 10 and gulls(screen, strength, level, place):
					voices.weather_shot("seagull", 0x3e - randi() % 4, 0x7f - randi() % 0x7f, randi() % 0xffff)
		"town":
			var kind := int(place.get("kind", 0))
			var stream := bool(place.get("stream", false))
			var key := "%d|%s" % [kind, stream]
			if _town_key != key:
				_town_key = key
				_town_sounds = town_set(kind, stream)
			_land_wait += delta
			# 0x137e30: each second a random cell of the 10 x 5 (0x12bf0) and what it sounds, on a
			# voice that is free (no take).
			if _land_wait > 1.0:
				_land_wait = 0.0
				var cell := int(cells.call(randi() % 10 * 5 + randi() % 5)) if cells.is_valid() else 3
				var shot := town_shot(cell, kind, stream, _town_sounds, thunder(screen, strength, level, place))
				if not shot.is_empty():
					voices.weather_shot(str(shot["sound"]), int(shot["note"]), int(shot["volume"]), int(shot["pan"]))


## 0xcc4c0: every ten seconds, one in eight, the dog somewhere in the middle half.
func _dog(delta: float, voices: Voices) -> void:
	_dog_wait += delta
	if _dog_wait <= 10.0:
		return
	_dog_wait = 0.0
	if randi() % 8 == 0 and voices.free_voices() >= 2:
		voices.weather_shot("dog", 0x3d - randi() % 2, 0x7f - randi() % 0x50, 0x4000 + randi() % 0x8000)


## 0xcc250: each second, one in four, a gull hard left or hard right. Its clock stands while the
## church rings.
func _harbor_gull(delta: float, voices: Voices) -> void:
	_gull_wait += delta
	if _gull_wait <= 1.0:
		return
	_gull_wait = 0.0
	if randi() % 4 == 0 and voices.free_voices() >= 2:
		voices.weather_shot("seagull", 0x3d - randi() % 3, 0x7f - randi() % 0x50, 0 if randi() % 2 else 0xffff)


## 0xcc330: each second the saw one in six, at the right (0xb000 + random 0x2000), else the
## hammer one in three. The hammer's slot is never panned (the code pans the saw's twice), so it
## stays in the middle.
func _wharf(delta: float, voices: Voices) -> void:
	_wharf_wait += delta
	if _wharf_wait <= 1.0:
		return
	_wharf_wait = 0.0
	if randi() % 6 == 0 and voices.free_voices() >= 2:
		voices.weather_shot("saw", 0x3d - randi() % 3, 0x7f - randi() % 0x50, 0xb000 + randi() % 0x2000)
	elif randi() % 3 == 0 and voices.free_voices() >= 2:
		voices.weather_shot("knock1", 0x3d - randi() % 3, 0x7f - randi() % 0x50)


## 0xcc590 by the computer's own clock (0x11c37b): in the first six minutes of an hour not yet rung,
## at 2 in 255 a frame, the bells start; each 0.9 s a step of BELLS, up to 2 x hour + 5 (hours
## over 12 less 12), at volume 88. While they ring the coast's low voice stops.
func _church(delta: float, voices: Voices) -> void:
	var now := Time.get_time_dict_from_system()
	var hour := int(now["hour"])
	ringing = false
	_bell_wait += delta
	if _bell_step >= BELLS.size():
		if int(now["minute"]) <= 5 and hour != _bell_hour and randi() % 255 < 2:
			_bell_wait = 0.0
			_bell_step = 0
		return
	_bell_hour = hour
	ringing = true
	voices.weather_stop("coast", LOW_NOTE)
	if _bell_wait <= 0.9:
		return
	var last := 2 * (hour - 12 if hour > 12 else hour) + 5
	if last >= _bell_step:
		_bell_wait = 0.0
		if BELLS[_bell_step] > 0:
			voices.weather_shot("church", BELLS[_bell_step], 0x58, CENTRE, true)
	_bell_step += 1
