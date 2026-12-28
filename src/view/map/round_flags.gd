extends Control

## PLAYER_CHANGE_SCREEN (FUN_00096e10, FUN_00096fb0, FUN_0009e570): while the computer nations
## take their rounds the screen shows SBACK with each nation's waving flag, SANIM1..5 by nation,
## at (241, 39). Live (open_live), the flag follows whoever is playing while the game runs the
## rounds a slice a frame, as the original's stands for the nation's real round; each stays at
## least FLAG_TIME, so a quick round still shows. Otherwise (open) each flag of a list stays one
## pass of its ten frames, and a click skips, which is the remake's own. Live, a click or Space,
## Enter or Escape hurries the rounds (hurry): no flag waits out FLAG_TIME and the game gives the
## rounds more of each frame, also the remake's own.

signal finished

const SIZE := Vector2(640, 480)
const FLAG_AT := Vector2(241, 39)
const FLAG_TIME := 1.0

var owners: Array = []
var waiting := false
var live := false
## Set by a click or key on the live screen until it closes.
var hurry := false
var _shown_owner := ""
var _time := 0.0
var _flag: FilmLoop
var _back: TextureRect


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	# SBACK, in "Grafikk: ny" a render of masts and sky (assets/map/ny/x4/round_back.jpg) that the ny
	# flag films are cut from (tools/comfyui/films_ny/round_flags.py).
	_back = TextureRect.new()
	_back.texture = Style.art("res://assets/map/round_back.png")
	_back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_back)
	SideStrips.under(_back)


## With wait the last flag stays for a click: the next human's (0xaa6e8).
func open(list: Array, wait := false) -> void:
	Style.redress(_back)
	live = false
	owners = list.duplicate()
	waiting = wait
	visible = true
	_next()


## The screen while the rounds run: no list, the flag set by show_owner as the playing changes.
func open_live() -> void:
	Style.redress(_back)
	live = true
	hurry = false
	owners.clear()
	waiting = false
	_shown_owner = ""
	visible = true


## The flag of whoever is playing now; "" between two rounds keeps the last one up.
func show_owner(owner_id: String) -> void:
	if owner_id == "" or owner_id == _shown_owner:
		return
	_shown_owner = owner_id
	owners = [owner_id]
	_next()


## How long the current flag has stood, in seconds.
func shown_for() -> float:
	return _time


func _next() -> void:
	if _flag != null:
		_flag.queue_free()
		_flag = null
	if owners.is_empty():
		close()
		return
	var film := Balance.flag_film(str(owners.pop_front()))
	_flag = FilmLoop.new()
	_time = 0.0
	if _flag.play(film, FLAG_AT):
		add_child(_flag)
	else:
		_flag.free()
		_flag = null


func close() -> void:
	live = false
	hurry = false
	_shown_owner = ""
	owners.clear()
	if _flag != null:
		_flag.queue_free()
		_flag = null
	if visible:
		visible = false
		finished.emit()


func _process(delta: float) -> void:
	if not visible:
		return
	_time += delta
	if live:
		return
	if _time >= FLAG_TIME and not (waiting and owners.is_empty()):
		_next()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		_skip()


func _unhandled_key_input(event: InputEvent) -> void:
	if not visible or not event.is_pressed() or event.is_echo():
		return
	var key := event as InputEventKey
	if key != null and key.keycode in [KEY_SPACE, KEY_ENTER, KEY_KP_ENTER, KEY_ESCAPE]:
		_skip()
		get_viewport().set_input_as_handled()


## Live, the rounds are still being played and can't be skipped, only hurried.
func _skip() -> void:
	if live:
		hurry = true
	elif waiting and not owners.is_empty():
		_next()
	else:
		close()
