class_name OriginalSounds
extends RefCounted

## The original's sounds, speech and songs, WAV files all, by the paths the game asks for. They are kept
## as the editor's importer keeps a WAV, squeezed to a fifth (QOA). The speech and the songs stand under
## the .mp3 names of the decoded ones; load() gives an AudioStreamWAV there, which the players take.

const SOUND := "res://assets/sound/"
const SPEECH := "res://assets/speech/%s.mp3"
const MUSIC := "res://assets/music/"
const FILM := "res://assets/video/%s.mp3"
## AudioStreamWAV.load_from_buffer's name for QOA (the importer's "compress/mode").
const KEEP := {"compress/mode": 2}


## Every sound's path and its file on the disc, a film for its sound. The shouts and the songs are those
## the tables (OriginalTables.make) name.
static func rows(copy: OriginalCopy, tables: Dictionary) -> Dictionary:
	var rows := {}
	for name in copy.names("SOUND"):
		if name.ends_with(".WAV"):
			rows[SOUND + name.to_lower()] = "SOUND/" + name
	for events: Dictionary in tables[OriginalTables.BATTLE_SPEECH].values():
		for sets: Array in events.values():
			for lines: Array in sets:
				for path: String in lines:
					rows[path] = "SOUND/" + path.trim_prefix(SOUND).to_upper()
	for name in copy.names("SPEECH"):
		# Three of the Norwegian speeches, of a game lost, are files without a sound in them.
		if name.ends_with(".WAV") and not _bare(copy.read("SPEECH/" + name)).is_empty():
			rows[SPEECH % name.get_basename().to_lower()] = "SPEECH/" + name
	for song: Variant in tables[OriginalTables.MUSIC]["songs"]:
		if song != null:
			rows[song["file"]] = "MUSIC/%s.WAV" % str(song["file"]).get_file().get_basename().to_upper()
	for name in films(copy):
		if OriginalFilm.has_sound(copy.read("ANIM/" + name)):
			rows[FILM % name.get_basename().to_lower()] = "ANIM/" + name
	return rows


## The films the game shows: not the intro, the makers' and the sellers', and the half-size ones for a
## slow machine.
static func films(copy: OriginalCopy) -> PackedStringArray:
	var shown := PackedStringArray()
	for name in copy.names("ANIM"):
		if name.ends_with(".SMK") and not name.get_basename() in ["ATTIC", "ATTIC7", "DISTRIB", "DISTRIB7", "EXTRO7", "HILIGHT", "INTRO", "INTRO7", "NOVATRIX"]:
			shown.append(name)
	return shown


## Of rows(), those another language speaks for itself, by the paths it has them under.
static func in_language(copy: OriginalCopy, of: String, tables: Dictionary, first: OriginalCopy) -> Dictionary:
	var own := {}
	var all := rows(copy, tables)
	for path: String in all:
		if not str(all[path]).begins_with("MUSIC/") and not copy.is_same(all[path], first):
			own[GameText.path_in(of, path)] = all[path]
	return own


static func make(copy: OriginalCopy, file: String) -> AudioStreamWAV:
	return stream(wav(copy, file))


## A sound's file, or a film's sound as one; nothing for one without.
static func wav(copy: OriginalCopy, file: String) -> PackedByteArray:
	if file.ends_with(".SMK"):
		var film := OriginalFilm.open(copy.read(file))
		return film.sound() if film != null else PackedByteArray()
	return _bare(copy.read(file))


static func stream(bytes: PackedByteArray) -> AudioStreamWAV:
	return AudioStreamWAV.load_from_buffer(bytes, KEEP) if not bytes.is_empty() else null


## A WAV file of one side's samples.
static func wave(rate: int, bits: int, samples: PackedByteArray) -> PackedByteArray:
	var about := "fmt ".to_ascii_buffer()
	about.resize(24)
	about.encode_u32(4, 16)
	about.encode_u16(8, 1)
	about.encode_u16(10, 1)
	about.encode_u32(12, rate)
	about.encode_u32(16, rate * bits / 8)
	about.encode_u16(20, bits / 8)
	about.encode_u16(22, bits)
	return _file(about, samples)


## A WAV file's format and samples and nothing else: some have tags in the DOS alphabet, which Godot
## takes for UTF-8. Nothing for a file without samples.
static func _bare(bytes: PackedByteArray) -> PackedByteArray:
	var about := PackedByteArray()
	var at := 12
	while at + 8 <= bytes.size():
		var size := bytes.decode_u32(at + 4)
		var kind := bytes.slice(at, at + 4).get_string_from_ascii()
		if kind == "fmt ":
			about = bytes.slice(at, at + 8 + size)
		elif kind == "data":
			return _file(about, bytes.slice(at + 8, at + 8 + size))
		at += 8 + size + (size & 1)
	return PackedByteArray()


static func _file(about: PackedByteArray, samples: PackedByteArray) -> PackedByteArray:
	if samples.is_empty() or about.is_empty():
		return PackedByteArray()
	var data := "data".to_ascii_buffer()
	data.resize(8)
	data.encode_u32(4, samples.size())
	# A chunk of an odd size is followed by an empty byte, which only the file's own size counts.
	samples.resize(samples.size() + (samples.size() & 1))
	var head := "RIFF".to_ascii_buffer()
	head.resize(8)
	head.encode_u32(4, 4 + about.size() + data.size() + samples.size())
	return head + "WAVE".to_ascii_buffer() + about + data + samples
