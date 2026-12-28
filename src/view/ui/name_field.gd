class_name NameField
extends RefCounted

## 1.3 0x6f570 (1.0 FUN_000bb6d0), a name edited where it stands, as the fleet rename 0x6f760 and
## the ship rename 0x6f830 open it. It holds 15 letters (ECX 0xf at 0x6f7bf, 0x6f87d) and starts with
## the name as it stands, or blank under two letters (0x6f7ad..0x6f7bc): the game's own fleet names
## are one letter there ("A" + the slot, 0x15230), so a fleet the game named starts blank. Return
## (0x6f633), a left click away (0x6f617) or on the field itself (0x6f6ba) take the name; Escape
## keeps the old one (0x6f649). Each way clicks (0x9d900), once. The box runs its own loop, so the
## click that ends it does nothing else: a sheet over the screen takes it.
const MAX := Commands.NAME_MAX


## The text the field starts with.
static func start_text(shown_name: String, game_named := false) -> String:
	if game_named or shown_name.strip_edges().length() < 2:
		return ""
	return shown_name.left(MAX)


## Opens the field over `rect` in `parent`, styled by `style` (it is given the LineEdit), with
## `shown` hidden while it is up. `done` is called once with the text taken, or null when Escape
## kept the old name.
static func open(parent: Control, rect: Rect2, start: String, style: Callable, shown: CanvasItem, done: Callable) -> LineEdit:
	var field := LineEdit.new()
	field.position = rect.position
	field.size = rect.size
	field.max_length = MAX
	field.text = start
	field.caret_column = start.length()
	var flat := StyleBoxEmpty.new()
	field.add_theme_stylebox_override("normal", flat)
	field.add_theme_stylebox_override("focus", flat)
	style.call(field)
	if shown != null:
		shown.visible = false
	var close := func(text: Variant) -> void:
		if field.get_meta("closed", false):
			return
		field.set_meta("closed", true)
		Voices.ui()
		if is_instance_valid(shown):
			shown.visible = true
		field.queue_free()
		done.call(text)
	field.text_submitted.connect(func(text: String) -> void: close.call(text))
	field.gui_input.connect(func(event: InputEvent) -> void:
		if event.is_action_pressed("ui_cancel"):
			field.accept_event()
			close.call(null)
		elif event is InputEventMouseButton and event.pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			field.accept_event()
			close.call(field.text))
	field.focus_exited.connect(func() -> void: close.call(field.text))
	parent.add_child(field)
	var sheet := Control.new()
	sheet.top_level = true
	sheet.mouse_filter = Control.MOUSE_FILTER_STOP
	sheet.position = Vector2.ZERO
	sheet.size = field.get_viewport_rect().size
	sheet.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed:
			sheet.accept_event()
			if (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
				close.call(field.text))
	field.add_child(sheet)
	field.grab_focus()
	return field
