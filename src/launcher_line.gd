class_name LauncherLine
extends RefCounted

## The line to RecompLauncher for Achievements: one JSON object on each line of text, written after the format's own
## words (github.com/elripalda/RecompAchievements, docs/SPEC.md, "The channel", version 1). RL_SESSION names a socket
## on macOS and Linux and a pipe on Windows. Whoever connects says hello first. What is said waits until it can go, and
## a line cut short by a broken connection goes again whole.
## The launcher's own lines are for games it reads the memory of, or that show their achievements themselves, so they
## are only taken off the socket.

const VERSION := 1
const RETRY := 2.0
## Godot looks at a file before it opens it, and on a pipe that look counts as a visitor, who takes up the place the
## launcher keeps open. It gets in only where a second one is ready, so it does not go on knocking for ever.
const PIPE_TRIES := 5
const PIPES := "\\\\.\\pipe\\"

var session: String
var _socket: StreamPeerUDS
var _pipe: FileAccess
var _up := false
var _hello := PackedByteArray()
var _waiting: Array[PackedByteArray] = []
## How much of the first line has gone.
var _gone := 0
var _next_try := 0.0
var _tries := 0


func _init(p_session: String) -> void:
	session = p_session


func say(what: Dictionary) -> void:
	_waiting.append(_text(what))
	_send()


func poll() -> void:
	if _socket != null:
		_socket.poll()
		match _socket.get_status():
			StreamPeerSocket.STATUS_CONNECTED:
				if not _up:
					_greet()
				if _socket.get_available_bytes() > 0:
					_socket.get_partial_data(_socket.get_available_bytes())
			StreamPeerSocket.STATUS_ERROR, StreamPeerSocket.STATUS_NONE:
				close()
	if _socket == null and _pipe == null:
		_open()
	_send()


func close() -> void:
	if _socket != null:
		_socket.disconnect_from_host()
	_socket = null
	_pipe = null
	_up = false
	_hello = PackedByteArray()
	_gone = 0


func _open() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	# "tcp:" is the launcher's line on Android.
	if now < _next_try or session.begins_with("tcp:"):
		return
	_next_try = now + RETRY
	if OS.get_name() == "Windows":
		if _tries == PIPE_TRIES:
			return
		_tries += 1
		# Godot takes the dot out of \\.\pipe\, and \\?\pipe\ is the same place.
		_pipe = FileAccess.open("\\\\?\\pipe\\" + session.trim_prefix(PIPES), FileAccess.READ_WRITE)
		if _pipe != null:
			_greet()
		return
	# A launcher that has been closed is no fault of the game's: nothing about it in the log every other second.
	var loud := Engine.print_error_messages
	Engine.print_error_messages = false
	_socket = StreamPeerUDS.new()
	if _socket.connect_to_host(session) != OK:
		_socket = null
	Engine.print_error_messages = loud


func _greet() -> void:
	_up = true
	_hello = _text({"t": "hello", "sdk": VERSION, "console": "", "memory": false, "version": NewerVersion.current()})


func _send() -> void:
	while _up and not (_hello.is_empty() and _waiting.is_empty()):
		var first := _waiting[0] if _hello.is_empty() else _hello
		var took := _write(first.slice(_gone))
		if took < 0:
			close()
			return
		_gone += took
		if _gone < first.size():
			return
		_gone = 0
		if _hello.is_empty():
			_waiting.pop_front()
		else:
			_hello = PackedByteArray()


## How many bytes went, or -1 when the line is broken.
func _write(bytes: PackedByteArray) -> int:
	if _pipe != null:
		_pipe.store_buffer(bytes)
		_pipe.flush()
		return bytes.size() if _pipe.get_error() == OK else -1
	var sent: Array = _socket.put_partial_data(bytes)
	return int(sent[1]) if int(sent[0]) == OK else -1


static func _text(what: Dictionary) -> PackedByteArray:
	return (JSON.stringify(what) + "\n").to_utf8_buffer()
