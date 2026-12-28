extends TextureRect

## FUN_000a71e0, the Optionstafel: PPANEL frame 9, 292 x 407, at (174, 65). Four heads, eight rows
## with an/aus and a pair of arrows that both flip the row (0xa6f61..), and the GCOMMS tick at
## +221, +355. The rows are per human: 0x213190, 0x21318c and the bits of 0x213194. They all
## start on (0x10ac27). The label is at +40, the value at +190, the arrows at +224.

signal closed

const AT := Vector2(174, 65)
const HEADS: Array = [["Meldungen", 12], ["Sichtmeldungen", 0x60], ["Hafenmeldungen", 0xb2], ["Hilfe", 0x107]]
# Key, label, the row's y, the up arrow's y, the down arrow's y.
const ROWS: Array = [
	["finance", "Finanzen", 0x28, 0x27, 0x32], ["chronicle", "Chronik", 0x47, 0x45, 0x50],
	["sight_own", "EigeneFlotten", 0x7c, 0x7b, 0x86], ["sight_foe", "GegnerFlotten", 0x9a, 0x99, 0xa4],
	["port_left", "HafenVerlassen", 0xcf, 0xcd, 0xd8], ["port_reached", "HafenErreicht", 0xed, 0xeb, 0xf6],
	["tips", "Tiptexte", 0x123, 0x121, 0x12c], ["tips_delayed", "TiptextVerzoegert", 0x141, 0x140, 0x14b],
]
const HEAD_X := 40.0
const LABEL_X := 40.0
const VALUE_X := 190.0
const VALUE_WIDE := 32.0
const ARROW_X := 224.0
const CLOSE_AT := Vector2(221, 355)
const ARROW_FRAME := Vector2i(17, 11)
const CLOSE_FRAME := 6

var world: World
## Where the board's changes go: the game's session (Game._apply), or straight to the world.
var submit: Callable = func(command: Object) -> bool: return str(command.apply(world)) == ""
var _values: Dictionary = {}


func _init() -> void:
	texture = Style.art("res://assets/map/options_panel.png")
	texture_filter = TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	for head in HEADS:
		# FUN_000dd750 after each head (0xa7366 ..): face 2, orange, as seen on the real game.
		GameText.keep(_text("", Rect2(HEAD_X, float(head[1]), 208, 24), HORIZONTAL_ALIGNMENT_LEFT, 2), "MAIN", str(head[0]))
	for row in ROWS:
		var key := str(row[0])
		GameText.keep(_text("", Rect2(LABEL_X, float(row[2]) - 2, 148, 21), HORIZONTAL_ALIGNMENT_LEFT, 1), "MAIN", str(row[1]))
		_values[key] = _text("", Rect2(VALUE_X, float(row[2]) - 2, VALUE_WIDE, 21), HORIZONTAL_ALIGNMENT_LEFT, 1)
		_arrow(0, Vector2(ARROW_X, float(row[3])), key)
		_arrow(1, Vector2(ARROW_X, float(row[4])), key)
	var tick := TextureButton.new()
	tick.texture_normal = Style.gcomms_icon(CLOSE_FRAME, false)
	tick.texture_hover = Style.gcomms_icon(CLOSE_FRAME, true)
	tick.texture_filter = TEXTURE_FILTER_NEAREST
	tick.position = CLOSE_AT
	tick.size = Vector2(Style.GCOMMS_FRAME)
	tick.focus_mode = Control.FOCUS_NONE
	tick.pressed.connect(close)
	add_child(tick)


func open(world_ref: World) -> void:
	world = world_ref
	# A switch of "Grafikk" mid-game shows: the board's picture, arrows and tick for the look now on.
	Style.redress(self)
	_show_values()
	visible = true


func close() -> void:
	if visible:
		visible = false
		closed.emit()


func flip(key: String) -> void:
	submit.call(Commands.SetOption.new(key, not bool(world.options[key])))
	SoundOptions.save_options(world.options)
	_show_values()


func _show_values() -> void:
	for key in _values.keys():
		var label: Label = _values[key]
		label.text = GameText.text("MAIN", "An" if bool(world.options[key]) else "Aus")
		# The Finnish [pääll.] is wider than its place: it begins before it, so it ends short of the arrows.
		label.size.x = maxf(VALUE_WIDE, label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x + 1.0)
		label.position.x = VALUE_X + VALUE_WIDE - label.size.x


func _text(line: String, rect: Rect2, align: int, font: int) -> Label:
	var label := Label.new()
	label.text = line
	label.position = rect.position
	label.size = rect.size
	label.horizontal_alignment = align as HorizontalAlignment
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Style.label_font(label, font)
	# After the font: the style lets a label run on, and the long row ran into its value.
	label.clip_text = true
	add_child(label)
	return label


func _arrow(index: int, at: Vector2, key: String) -> void:
	var button := TextureButton.new()
	button.texture_normal = Style.sheet_region("res://assets/ui/arrows.png", index + 2, ARROW_FRAME, 4)
	button.texture_hover = Style.sheet_region("res://assets/ui/arrows.png", index, ARROW_FRAME, 4)
	button.texture_filter = TEXTURE_FILTER_NEAREST
	button.position = at
	button.size = Vector2(ARROW_FRAME)
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(flip.bind(key))
	add_child(button)
