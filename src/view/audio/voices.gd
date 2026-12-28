class_name Voices
extends Node

## Original 1997 effects. Names are the file names from SOUND and one chart tune.

const _EFFECTS := {
	"message": "res://assets/sound/message.wav",
	"error": "res://assets/sound/error.wav",
	"clock": "res://assets/sound/clock.wav",
	"mark": "res://assets/sound/mark.wav",
	"change": "res://assets/sound/change.wav",
	# 1.3 0x9d900 and 0x9d930 (1.0 FUN_0012efe0, FUN_0012f010): the other click, sound 2 at note
	# 0x3c while MouseClicks is on. Sound 2 is system3_wav, sound\mark.wav (FILES.INI; the bank is
	# filled at 0xcbb8a..0xcbbe4, 0 state, 1 change, 2 mark, 3 message, 4 error).
	"click": "res://assets/sound/mark.wav",
	"state": "res://assets/sound/state.wav",
	"build": "res://assets/sound/build1.wav",
	"flames": "res://assets/sound/flames.wav",
	"shot": "res://assets/sound/gsshoot0.wav",
	"knock": "res://assets/sound/knock1.wav",
	"sink": "res://assets/sound/sink.wav",
	"thunder": "res://assets/sound/thunder.wav",
}

var _pool: Array[AudioStreamPlayer] = []

## The weather's mixer (1.3 `0x1b86f8`, "Weather sounds" in notes/ghidra/menus-sound.md): six
## voices, each playing a sound of assets/sound at a note, a volume and a pan (WeatherSounds.layer).
## Each voice has its own bus, Weather0..5, with a panner, sent to Effects.
const WEATHER_VOICES := 6

## 0x42730: under this, a new order is not heard (the timer counts hundredths).
const BATTLE_SPEECH_GAP := 1.0
const BATTLE_SPEAKERS := {"player": "player1", "pirates": "pirat"}

## Hot seat: the second seat has the other captain's voice.
var second_human := false
var _shot: AudioStreamPlayer
var _tick: AudioStreamPlayer
var _tick_speed := -1
var _weather: Array[AudioStreamPlayer] = []
## What each weather voice plays, a WeatherSounds.layer with "loop", or {} when free. A voice
## that fades out has "fading" and its volume now in "level".
var _weather_on: Array[Dictionary] = []
## 0x80768 registers the mixer's tick 0x7ea60 at 10 a second (0xb9330); its 0x7f1f0 fades.
const FADE_TICK := 0.1
## 0x7f1f0: a voice whose target volume (+0x5ee) is 0 loses 20 a tick (+0x612) and stops once at
## 0x15 or under.
const FADE_STEP := 20
const FADE_END := 0x15
var _fade_wait := 0.0
var _loops := {}
var _voice: AudioStreamPlayer
var _battle_speech: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://src/data/battle_speech.json"))
var _last_battle_speech := -1000.0


## The game's voices, for the boards that click on their own (Voices.ui).
static var _shown: Voices


## 1.3 0x9d8a0, 0x9d8d0, 0x9d900 and 0x9d930: the button sounds, which a board plays itself when
## it opens, closes or answers (the yes/no box, the news, the statement, the start menu's boards).
## Nothing plays with no game up, as in a test of the board alone.
static func ui(sound_name := "click") -> void:
	if _shown != null and is_instance_valid(_shown) and _shown.is_inside_tree():
		_shown.play(sound_name)


func _enter_tree() -> void:
	_shown = self


func _exit_tree() -> void:
	if _shown == self:
		_shown = null


func _ready() -> void:
	# The buses come from the sound options; a player given a bus that does not exist yet
	# falls back to Master for good, and the battle noises would ignore the effects volume.
	SoundOptions.load_file()
	for _index in 6:
		var player := AudioStreamPlayer.new()
		player.bus = "Effects"
		add_child(player)
		_pool.append(player)
	_shot = AudioStreamPlayer.new()
	_shot.bus = "Effects"
	# The boards that stop the game click too (HoldScreen, HelpBoard).
	_shot.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_shot)
	_tick = AudioStreamPlayer.new()
	_tick.bus = "Effects"
	add_child(_tick)
	for index in WEATHER_VOICES:
		var bus_name := "Weather%d" % index
		var bus := AudioServer.get_bus_index(bus_name)
		if bus < 0:
			AudioServer.add_bus()
			bus = AudioServer.bus_count - 1
			AudioServer.set_bus_name(bus, bus_name)
			AudioServer.add_bus_effect(bus, AudioEffectPanner.new())
		AudioServer.set_bus_send(bus, "Effects")
		var player := AudioStreamPlayer.new()
		player.bus = bus_name
		add_child(player)
		_weather.append(player)
		_weather_on.append({})
	add_to_group("voices")
	_voice = AudioStreamPlayer.new()
	_voice.bus = "Speech"
	add_child(_voice)


## FUN_00042730 under event 0x16: the battle's noises, several at once. They ride on the effects
## volume; the original's channel list is not read.
func effect(sound_name: String) -> void:
	var stream := load("res://assets/sound/%s.wav" % sound_name) as AudioStream
	if stream == null:
		return
	for player in _pool:
		if not player.playing:
			player.stream = stream
			player.play()
			return


func play(sound_name: String) -> void:
	# The four button sounds play only while MouseClicks (1.3 0x15ec4c) is on: 0x9d8a0 sound 0
	# (state.wav), 0x9d8d0 sound 1 (change.wav), 0x9d900 and 0x9d930 sound 2 (mark.wav, "click").
	# The clock is TimeTicks.
	if (sound_name in ["state", "change", "click"] and not SoundOptions.values["clicks"]) or (sound_name == "clock" and not SoundOptions.values["ticks"]):
		return
	var path: String = _EFFECTS.get(sound_name, "")
	if path == "":
		return
	var stream := load(path) as AudioStream
	if stream == null:
		return
	_shot.stream = stream
	_shot.play()


## 0x98686, while the clock runs: sound 12 starts again whenever it has ended, at any speed, and a
## change of speed cuts it off. Its note is 0x3c + the speed gauge (FUN_000a8960), where every other
## sound plays at 0x3c with volume 0x7f, MIDI's middle C and full: a semitone higher a notch.
func keep_ticking(speed: int) -> void:
	if speed != _tick_speed:
		_tick_speed = speed
		_tick.stop()
		var gauge := clampi((Balance.SLOWEST_SPEED - speed) / Balance.SPEED_STEP, 0, 10)
		_tick.pitch_scale = pow(2.0, gauge / 12.0)
	if not SoundOptions.values["ticks"] or _tick.playing:
		return
	if _tick.stream == null:
		_tick.stream = load(_EFFECTS["clock"]) as AudioStream
	_tick.play()


## The Speech bus: the win and loss lines and the Chronik, where the edition has them, and the shouts of a
## battle, in the language of the game when the copy speaks it (GameText.own). 1.3's of a game
## lost are files without a sound.
func say(path: String) -> void:
	path = GameText.own(path)
	var stream := load(path) as AudioStream if ResourceLoader.exists(path) else null
	if stream == null:
		return
	_voice.stream = stream
	_voice.play()


func hush() -> void:
	_voice.stop()


## FUN_00042a90: a ship's line. The block is the motivation, mood x blocks / 100, and the line in
## it is random. The mood is the ship's morale byte for most lines and the chosen ships' mean harm
## (FUN_000d47f0, BattleSim.harm) for an order (SeaBattle._order_selected). 1.3's Norwegian
## SPEECH.DAT gives every computer side player2.dat, the second captain's voice
## (src/data/battle_speech.json). Returns the path played.
func battle_line(event: String, owner_key: String, mood: int) -> String:
	var now := Time.get_ticks_msec() / 1000.0
	if now - _last_battle_speech < BATTLE_SPEECH_GAP:
		return ""
	var who: String = BATTLE_SPEAKERS.get(owner_key, owner_key)
	if second_human and who == "player1":
		who = "player2"
	var speaker: Dictionary = _battle_speech.get(who, {})
	var blocks: Array = speaker.get(event, [])
	if blocks.is_empty():
		return ""
	var lines: Array = blocks[clampi(mood * blocks.size() / 100, 0, blocks.size() - 1)]
	if lines.is_empty():
		return ""
	_last_battle_speech = now
	var path := str(lines[randi() % lines.size()])
	say(path)
	return path


func _process(delta: float) -> void:
	_fade_wait += delta
	while _fade_wait >= FADE_TICK:
		_fade_wait -= FADE_TICK
		fade_tick()


## The beds wanted now (WeatherSounds.beds): a loop not among them fades out (the screens' 0x82b90,
## the beds' kept voices under 0x7fff0), or with `cut` stops at once (the lookout's close 0xb1c70
## by 0x82b60); one missing starts. A bed still fading counts as playing (0x82a10), so it comes
## back once it has died away (0xcc0e0).
func weather_beds(layers: Array, cut := false) -> void:
	for index in WEATHER_VOICES:
		var on := _weather_on[index]
		if on.is_empty() or not bool(on.get("loop", false)) or not _weather[index].playing:
			continue
		if not layers.any(func(wanted: Dictionary) -> bool: return _same(wanted, on)):
			if cut:
				_weather_cut(index)
			else:
				_weather_fade(index)
	for wanted: Dictionary in layers:
		var playing := false
		for index in WEATHER_VOICES:
			if _weather[index].playing and _same(wanted, _weather_on[index]):
				playing = true
				break
		if not playing:
			_weather_play(wanted, true, true)


## A one-shot (0x829c0 with no loop). With `steal` and no voice free it takes one that is not
## looping (0x7fc10). Returns whether it plays.
func weather_shot(sound_name: String, note: int, volume: int, pan := WeatherSounds.CENTRE, steal := false) -> bool:
	return _weather_play(WeatherSounds.layer(sound_name, note, volume, pan), false, steal)


## 1.3 0xcc6a0..0xcc7c0: the harbor set's own one-shots (0xcbb30 loads slot 7 sink.wav, 8
## state.wav, 9 moveship.wav), played on the weather's voices at 0x3c and full volume, taking a
## voice when none is free. "sink" (0xcc6a0) always plays; "moveship" (0xcc6d0, 0xcc700, 0xcc730)
## and "state" (0xcc760, 0xcc790) only while MouseClicks (0x15ec4c) is on.
func harbor_shot(sound_name: String) -> bool:
	if sound_name != "sink" and not SoundOptions.values["clicks"]:
		return false
	return weather_shot(sound_name, WeatherSounds.NOTE, 0x7f, WeatherSounds.CENTRE, true)


## 0xcc180, 0x82b00 → 0x7fff0 with cl 0: the voices playing `sound_name` (at `note`, or at any)
## stop, a kept one (a bed) by fading out, the others at once.
func weather_stop(sound_name: String, note := -1) -> void:
	for index in WEATHER_VOICES:
		var on := _weather_on[index]
		if str(on.get("sound", "")) == sound_name and (note < 0 or int(on.get("note", -1)) == note):
			if bool(on.get("loop", false)) and _weather[index].playing:
				_weather_fade(index)
			else:
				_weather_cut(index)


## 0x82b90 (0xcbf00): every voice's target cleared and kept, so all fade, a one-shot as well as a
## bed (issue #25: 1.3's harbor, kontor and transfer do it as they close).
func weather_fade_all() -> void:
	for index in WEATHER_VOICES:
		if _weather[index].playing:
			_weather_fade(index)


## 0x82be0 (0xcbf10) waits for this: every voice faded out has died away. (1.3 waits for silence
## with no input read, so no click starts a sound in the wait; here one may, and is not waited for.)
func weather_faded() -> bool:
	for index in WEATHER_VOICES:
		if _weather[index].playing and bool(_weather_on[index].get("fading", false)):
			return false
	return true


## Whether `sound_name` (at `note`, or at any) is heard and not fading out.
func weather_playing(sound_name: String, note := -1) -> bool:
	for index in WEATHER_VOICES:
		var on := _weather_on[index]
		if _weather[index].playing and not bool(on.get("fading", false)) and str(on.get("sound", "")) == sound_name and (note < 0 or int(on.get("note", -1)) == note):
			return true
	return false


## A tick of 0x7f1f0 for the voices fading out.
func fade_tick() -> void:
	for index in WEATHER_VOICES:
		var on := _weather_on[index]
		if not bool(on.get("fading", false)):
			continue
		if not _weather[index].playing or int(on["level"]) <= FADE_END:
			_weather_cut(index)
			continue
		on["level"] = int(on["level"]) - FADE_STEP
		_weather[index].volume_db = _weather_db(int(on["level"]))


## Whether a voice is fading out (for the test).
func weather_fading(sound_name: String) -> bool:
	return _weather_on.any(func(on: Dictionary) -> bool: return bool(on.get("fading", false)) and str(on.get("sound", "")) == sound_name)


func _weather_fade(index: int) -> void:
	var on := _weather_on[index]
	if bool(on.get("fading", false)):
		return
	on["fading"] = true
	on["level"] = int(on.get("volume", 0))


func _weather_cut(index: int) -> void:
	_weather[index].stop()
	_weather_on[index] = {}


static func _weather_db(volume: int) -> float:
	return linear_to_db(clampf(volume / 127.0, 0.0001, 1.0))


## 0x82a90: the voices free. The gulls, the dog, the wharf and the bolts wait for two.
func free_voices() -> int:
	var free := 0
	for player in _weather:
		if not player.playing:
			free += 1
	return free


func weather_quiet() -> void:
	for index in WEATHER_VOICES:
		_weather[index].stop()
		_weather_on[index] = {}


func _same(a: Dictionary, b: Dictionary) -> bool:
	return str(a.get("sound", "")) == str(b.get("sound", "-")) and int(a.get("note", -1)) == int(b.get("note", -2)) \
		and int(a.get("volume", -1)) == int(b.get("volume", -2)) and int(a.get("pan", -1)) == int(b.get("pan", -2))


func _weather_play(wanted: Dictionary, loop: bool, steal: bool) -> bool:
	var sound_name := str(wanted["sound"])
	var stream := _weather_stream(sound_name, loop)
	if stream == null:
		return false
	var index := -1
	for at in WEATHER_VOICES:
		if not _weather[at].playing:
			index = at
			break
	if index < 0 and steal:
		for at in WEATHER_VOICES:
			if not bool(_weather_on[at].get("loop", false)):
				index = at
				break
	if index < 0:
		return false
	var player := _weather[index]
	player.stop()
	player.stream = stream
	player.pitch_scale = pow(2.0, (int(wanted["note"]) - WeatherSounds.NOTE) / 12.0)
	player.volume_db = _weather_db(int(wanted["volume"]))
	var panner := AudioServer.get_bus_effect(AudioServer.get_bus_index(player.bus), 0) as AudioEffectPanner
	if panner != null:
		panner.pan = clampf((int(wanted["pan"]) - WeatherSounds.CENTRE) / float(WeatherSounds.CENTRE), -1.0, 1.0)
	var on := wanted.duplicate()
	on["loop"] = loop
	_weather_on[index] = on
	player.play()
	return true


## The sound as recorded, or a copy looping over the whole of it.
func _weather_stream(sound_name: String, loop: bool) -> AudioStreamWAV:
	var key := sound_name + ("@loop" if loop else "")
	if _loops.has(key):
		return _loops[key]
	var stream := load("res://assets/sound/%s.wav" % sound_name) as AudioStreamWAV
	if stream != null and loop:
		stream = stream.duplicate() as AudioStreamWAV
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		stream.loop_begin = 0
		stream.loop_end = int(stream.get_length() * stream.mix_rate)
	_loops[key] = stream
	return stream
