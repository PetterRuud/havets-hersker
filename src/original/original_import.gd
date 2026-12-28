class_name OriginalImport
extends RefCounted

## Makes what the game shows and plays of the original from the player's own copy, once, into a resource
## pack (OriginalPack) under the paths the game asks for: the Norwegian edition's, and what is another in
## each further language the copy has, under paths of its own (GameText.own). Nothing of the original is in
## the game itself.

## Raise it when the import makes something new or anything else, and the next start makes it again.
const FORMAT := 3

const LACKS := "The copy lacks %s."
const CANNOT_WRITE := "%s cannot be written."

## Why `run` made nothing, as a line of the interface with a %s for `about`, or "".
var problem := ""
var about := ""
## Set from another thread, it stops `run` and leaves nothing of it.
var cancelled := false

var _copy: OriginalCopy
## Each path and how its bytes are made, for the worker threads.
var _paths: Array = []
var _makers: Array[Callable] = []
var _made := {}
## Those of _paths that are made only where a language has them for itself.
var _optional := {}
var _lock := Mutex.new()


## Makes the pack at `target`. `progress` is called with the share done, on the thread that called this.
## False when it could not or was stopped. The old pack stays until the new one is whole.
func run(copy: OriginalCopy, target: String, progress := Callable()) -> bool:
	if copy.problem != "":
		return _refuse(copy.problem, copy.about)
	var lacking := OriginalTables.lacking(copy)
	if not lacking.is_empty():
		return _refuse(LACKS, lacking[0])
	_copy = copy
	var pack := OriginalPack.new()
	if pack.start(target) != OK:
		return _refuse(CANNOT_WRITE, target)
	var tables := OriginalTables.make(copy)
	tables[OriginalFont.METRICS] = OriginalFont.metrics(copy)
	for path: String in tables:
		pack.add_text(path, JSON.stringify(tables[path], "", false, true))
	# The films are played from the disc's own files (OriginalFilm); only their sound is made.
	for name in OriginalSounds.films(copy):
		pack.add_bytes(OriginalFilm.PATH % name.get_basename().to_lower(), copy.read("ANIM/" + name))
	# The songs take the longest, so they go first.
	var sounds := OriginalSounds.rows(copy, tables)
	var files := sounds.keys()
	files.reverse()
	for path: String in files:
		_add(path, _sound.bind(copy, sounds[path], target + "." + path.md5_text()))
	for path: String in OriginalPictures.rows():
		_add("res://assets/%s.png" % path, _picture.bind(copy, path))
	for of in copy.languages():
		_add_language(pack, copy.in_language(of), of, tables, target)
	var group := WorkerThreadPool.add_group_task(_make, _paths.size(), -1, true, "Import the original")
	while not WorkerThreadPool.is_group_task_completed(group):
		if progress.is_valid():
			progress.call(float(WorkerThreadPool.get_group_processed_element_count(group)) / _paths.size())
		OS.delay_msec(50)
	WorkerThreadPool.wait_for_group_task_completion(group)
	for path: String in _paths:
		if cancelled:
			break
		if not _made.has(path):
			if _optional.has(path):
				continue
			_refuse(LACKS, path.trim_prefix("res://"))
			break
		if path.ends_with(".png"):
			pack.add_texture(path, _made[path])
		else:
			pack.add_sound(path, _made[path])
	_made.clear()
	if cancelled or problem != "":
		pack.drop()
		return false
	if pack.finish({"format": FORMAT, "source": copy.source}) != OK:
		return _refuse(CANNOT_WRITE, target)
	if progress.is_valid():
		progress.call(1.0)
	return true


## What a language has for itself. One whose texts are not whole is left out.
func _add_language(pack: OriginalPack, copy: OriginalCopy, of: String, tables: Dictionary, target: String) -> void:
	if not OriginalTables.lacking(copy).is_empty():
		return
	var own := OriginalTables.in_language(copy, of)
	for path: String in own:
		pack.add_text(path, JSON.stringify(own[path], "", false, true))
	for name in OriginalSounds.films(copy):
		if not copy.is_same("ANIM/" + name, _copy):
			pack.add_bytes(GameText.path_in(of, OriginalFilm.PATH % name.get_basename().to_lower()), copy.read("ANIM/" + name))
	var sounds := OriginalSounds.in_language(copy, of, tables, _copy)
	for path: String in sounds:
		_add(path, _sound.bind(copy, sounds[path], target + "." + path.md5_text()))
	for path: String in OriginalPictures.rows():
		_add(GameText.path_in(of, "res://assets/%s.png" % path), _own_picture.bind(copy, path))
		_optional[_paths[-1]] = true


func _refuse(why: String, of: String) -> bool:
	problem = why
	about = of
	return false


func _add(path: String, maker: Callable) -> void:
	_paths.append(path)
	_makers.append(maker)


## On a worker thread, as the makers are.
func _make(index: int) -> void:
	if cancelled:
		return
	var bytes: PackedByteArray = _makers[index].call()
	if bytes.is_empty():
		return
	_lock.lock()
	_made[_paths[index]] = bytes
	_lock.unlock()


func _picture(copy: OriginalCopy, path: String) -> PackedByteArray:
	var image := OriginalPictures.make(copy, path)
	return OriginalPack.texture(image) if image != null else PackedByteArray()


func _own_picture(copy: OriginalCopy, path: String) -> PackedByteArray:
	var image := OriginalPictures.in_language(copy, path, _copy)
	return OriginalPack.texture(image) if image != null else PackedByteArray()


func _sound(copy: OriginalCopy, file: String, through: String) -> PackedByteArray:
	var stream := OriginalSounds.make(copy, file)
	return OriginalPack.sound(stream, through) if stream != null else PackedByteArray()
