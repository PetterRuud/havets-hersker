class_name OriginalFilm
extends RefCounted

## A Smacker film (ANIM/*.SMK, version 2). The format is written down at
## https://wiki.multimedia.cx/index.php/Smacker: a frame is a palette's changes, the sound for its time,
## and 4 x 4 blocks that stay as they were, take one colour, two by a mask, or sixteen. The blocks'
## kinds, colours and masks are Huffman codes, whose trees the head holds. Each frame changes the one
## before, so they are read in their order; a frame of 640 x 480 takes about 8 ms with its picture.
##
## The loops are written out where a function would read better: a film has millions of codes, and a call
## costs more than the reading.

## Where the import keeps the films, the disc's own files.
const PATH := "res://assets/video/%s.smk"
const MAGIC := 0x324b4d53
## Header flag 1: one more frame at the end, which puts back the first picture (FilmStrip.ring).
const RING := 1
const HEAD := 104
const TRACKS := 7
## A sound track's word: packed and there (all of the original's are), 16 bits, two sides, and its
## samples a second.
const SOUND_HERE := 0xc0000000
const SOUND_WIDE := 0x20000000
const SOUND_STEREO := 0x10000000
const SOUND_RATE := 0xffffff
## A colour darker than this in all three is empty in a film drawn over a picture.
const DARK := 12
## How many blocks a kind's run is, by its six bits: 1 to 59, then these.
const LONG_RUNS := [128, 256, 512, 1024, 2048]
## A code of up to this many bits is found at once; the rest of a longer one is walked.
const QUICK := 11
const QUICK_MASK := (1 << QUICK) - 1

var frames := 0
var fps := 10.0
var width := 0
var height := 0
## The frame read last, or -1; its 256 colours, three bytes each, and its pixels.
var frame := -1
var colors := PackedByteArray()
var pixels := PackedByteArray()

var _data := PackedByteArray()
var _sizes := PackedInt32Array()
var _kinds := PackedByteArray()
## Where the frames start, and where the next one does.
var _first := 0
var _at := 0
## The sound track heard, the first that is there, and its word.
var _track := 0
var _track_word := 0
var _runs := PackedInt32Array()
## The trees of the masks, the two colours, the sixteen and the blocks' kinds (CodeTree).
var _masks: CodeTree
var _pairs: CodeTree
var _full: CodeTree
var _types: CodeTree
## A row of four pixels where the mask's four bits are set, by those bits.
var _row_masks := PackedInt64Array()


## A Huffman tree with values of 16 bits. `quick` has, by a code's first QUICK bits, the place of its
## value << 5 with the code's length, or the node to walk on from as a negative number. `last` are the
## places of the three values that stand for the last three read.
class CodeTree:
	var values := PackedInt32Array()
	var quick := PackedInt32Array()
	## Two a node, by the next bit: another node, or a value's place as a negative number less one.
	var nodes := PackedInt32Array()
	var last := PackedInt32Array([-1, -1, -1])


static func open(bytes: PackedByteArray) -> OriginalFilm:
	if bytes.size() < HEAD or bytes.decode_u32(0) != MAGIC:
		return null
	var film := OriginalFilm.new()
	# Reading runs up to a word past the end.
	bytes.resize(bytes.size() + 16)
	film._data = bytes
	film.width = bytes.decode_u32(4)
	film.height = bytes.decode_u32(8)
	film.frames = bytes.decode_u32(12) + (bytes.decode_u32(20) & RING)
	var rate := bytes.decode_s32(16)
	film.fps = 1000.0 / rate if rate > 0 else 100000.0 / -rate if rate < 0 else 10.0
	while film._track < TRACKS - 1 and bytes.decode_u32(72 + film._track * 4) == 0:
		film._track += 1
	film._track_word = bytes.decode_u32(72 + film._track * 4)
	film._sizes = bytes.slice(HEAD, HEAD + film.frames * 4).to_int32_array()
	var kinds := HEAD + film.frames * 4
	film._kinds = bytes.slice(kinds, kinds + film.frames)
	var trees := kinds + film.frames
	film._read_trees(trees)
	film._first = trees + bytes.decode_u32(52)
	film._rewind()
	for run in 59:
		film._runs.append(run + 1)
	film._runs.append_array(PackedInt32Array(LONG_RUNS))
	for bits in 16:
		film._row_masks.append((0xff if bits & 1 else 0) | (0xff00 if bits & 2 else 0) | (0xff0000 if bits & 4 else 0) | (0xff000000 if bits & 8 else 0))
	return film


## Whether a film's file has a sound, by its head alone.
static func has_sound(bytes: PackedByteArray) -> bool:
	return bytes.size() >= HEAD and bytes.slice(72, 72 + TRACKS * 4).count(0) < TRACKS * 4


## A frame's picture, `clear` for a film drawn over another: its black is empty.
func picture(number: int, clear := false) -> Image:
	if number < 0 or number >= frames:
		return null
	if number < frame:
		_rewind()
	while frame < number:
		advance()
	return _clear_picture() if clear else _full_picture()


## The film's sound whole as a WAV file, or nothing for a silent one. None that the game plays has two sides.
func sound() -> PackedByteArray:
	if _track_word & SOUND_HERE != SOUND_HERE or _track_word & SOUND_STEREO:
		return PackedByteArray()
	var samples := PackedByteArray()
	var next := _first
	for number in frames:
		var at := next
		next += _sizes[number] & ~3
		if _kinds[number] & 1:
			at += _data[at] * 4
		for track in _track:
			if _kinds[number] & (2 << track):
				at += _data.decode_u32(at)
		if _kinds[number] & (2 << _track):
			samples.append_array(_read_sound(at + 4))
	return OriginalSounds.wave(_track_word & SOUND_RATE, 16 if _track_word & SOUND_WIDE else 8, samples)


func _rewind() -> void:
	frame = -1
	_at = _first
	colors.resize(768)
	colors.fill(0)
	pixels.resize(width * height)
	pixels.fill(0)


## Reads the next frame into `colors` and `pixels`.
func advance() -> void:
	frame += 1
	var at := _at
	_at += _sizes[frame] & ~3
	var kind := _kinds[frame]
	if kind & 1:
		_read_palette(at + 1)
		at += _data[at] * 4
	for track in TRACKS:
		if kind & (2 << track):
			at += _data.decode_u32(at)
	if at < _at:
		_read_blocks(at)


## The engine colours a BMP's pixels by its palette many times faster than a script does.
func _full_picture() -> Image:
	var bmp := PackedByteArray()
	bmp.resize(54 + 1024)
	bmp.encode_u16(0, 0x4d42)
	bmp.encode_u32(2, bmp.size() + pixels.size())
	bmp.encode_u32(10, bmp.size())
	bmp.encode_u32(14, 40)
	bmp.encode_s32(18, width)
	bmp.encode_s32(22, height)
	bmp.encode_u16(26, 1)
	bmp.encode_u16(28, 8)
	bmp.encode_u32(34, pixels.size())
	bmp.encode_u32(46, 256)
	for index in 256:
		bmp.encode_u32(54 + index * 4, colors[index * 3 + 2] | colors[index * 3 + 1] << 8 | colors[index * 3] << 16 | 0xff000000)
	bmp.append_array(pixels)
	var image := Image.new()
	if image.load_bmp_from_buffer(bmp) != OK:
		return null
	# A BMP's first row is the lowest.
	image.flip_y()
	return image


func _clear_picture() -> Image:
	var table := PackedInt32Array()
	for index in 256:
		var red := colors[index * 3]
		var green := colors[index * 3 + 1]
		var blue := colors[index * 3 + 2]
		table.append(0 if maxi(red, maxi(green, blue)) < DARK else red | green << 8 | blue << 16 | 0xff000000)
	var colored := PackedInt32Array()
	colored.resize(pixels.size())
	for index in pixels.size():
		colored[index] = table[pixels[index]]
	return Image.create_from_data(width, height, false, Image.FORMAT_RGBA8, colored.to_byte_array())


func _read_palette(at: int) -> void:
	var before := colors.duplicate()
	var index := 0
	while index < 256:
		var first := _data[at]
		at += 1
		if first & 0x80:
			# As many as they were.
			index += (first & 0x7f) + 1
		elif first & 0x40:
			# As many of the last palette's, from another place in it.
			var from := _data[at] * 3
			at += 1
			for value in ((first & 0x3f) + 1) * 3:
				if index * 3 + value < 768 and from + value < 768:
					colors[index * 3 + value] = before[from + value]
			index += (first & 0x3f) + 1
		else:
			for value: int in 3:
				var part := _data[at - 1 + value] & 0x3f
				colors[index * 3 + value] = part << 2 | part >> 4
			at += 2
			index += 1


## One bit after another, for the trees: the byte's place times eight and the bit in it.
var _bit := 0


func _bits(count: int) -> int:
	var value := _data.decode_u32(_bit >> 3) >> (_bit & 7)
	_bit += count
	return value & ((1 << count) - 1)


func _read_trees(at: int) -> void:
	_bit = at * 8
	_masks = _read_tree()
	_pairs = _read_tree()
	_full = _read_tree()
	_types = _read_tree()


## A tree is written from its top: a set bit is a node with what is below it to follow, first by a clear
## bit, then by a set one; a clear bit is a value, here two bytes in codes of two small trees.
func _read_tree() -> CodeTree:
	var tree := CodeTree.new()
	var values := PackedInt32Array()
	var nodes := PackedInt32Array()
	if _bits(1):
		var low := _read_byte_tree()
		var high := _read_byte_tree()
		var stand_a := _bits(16)
		var stand_b := _bits(16)
		var stand_c := _bits(16)
		var low_quick := low.quick
		var high_quick := high.quick
		var data := _data
		var bits := data.decode_u32(_bit >> 3) >> (_bit & 7)
		var have := 32 - (_bit & 7)
		var from := (_bit >> 3) + 4
		var last := tree.last
		# The branches that still wait for what is below them, the next one last.
		var waiting := PackedInt32Array([-1])
		while not waiting.is_empty():
			var branch := waiting[-1]
			waiting.remove_at(waiting.size() - 1)
			if have < 32:
				bits |= data.decode_u32(from) << have
				from += 4
				have += 32
			var below := bits & 1
			bits >>= 1
			have -= 1
			if below:
				below = nodes.size()
				nodes.append(0)
				nodes.append(0)
				waiting.append(below + 1)
				waiting.append(below)
			else:
				var value := 0
				var found := low_quick[bits & QUICK_MASK]
				if found >= 0:
					bits >>= found & 31
					have -= found & 31
					value = low.values[found >> 5]
				else:
					found = -found
					bits >>= QUICK
					have -= QUICK
					while found >= 0:
						found = low.nodes[found + (bits & 1)]
						bits >>= 1
						have -= 1
					value = low.values[-found - 1]
				if have < 32:
					bits |= data.decode_u32(from) << have
					from += 4
					have += 32
				found = high_quick[bits & QUICK_MASK]
				if found >= 0:
					bits >>= found & 31
					have -= found & 31
					value |= high.values[found >> 5] << 8
				else:
					found = -found
					bits >>= QUICK
					have -= QUICK
					while found >= 0:
						found = high.nodes[found + (bits & 1)]
						bits >>= 1
						have -= 1
					value |= high.values[-found - 1] << 8
				if value == stand_a:
					last[0] = values.size()
					value = 0
				elif value == stand_b:
					last[1] = values.size()
					value = 0
				elif value == stand_c:
					last[2] = values.size()
					value = 0
				values.append(value)
				below = -values.size()
			if branch >= 0:
				nodes[branch] = below
		tree.last = last
		_bit = from * 8 - have
		_bits(1)
	else:
		values.append(0)
	for slot in 3:
		if tree.last[slot] < 0:
			tree.last[slot] = values.size()
			values.append(0)
	tree.values = values
	tree.nodes = nodes
	_fill_quick(tree)
	return tree


## A tree of up to 256 bytes, written as they are.
func _read_byte_tree() -> CodeTree:
	var tree := CodeTree.new()
	if _bits(1):
		var waiting := [-1]
		while not waiting.is_empty():
			var branch: int = waiting.pop_back()
			var below := tree.nodes.size()
			if _bits(1):
				tree.nodes.append_array([0, 0])
				waiting.append_array([below + 1, below])
			else:
				tree.values.append(_bits(8))
				below = -tree.values.size()
			if branch >= 0:
				tree.nodes[branch] = below
		_bits(1)
	else:
		tree.values.append(0)
	_fill_quick(tree)
	return tree


## A tree of one value has no node, and its code no bits.
static func _fill_quick(tree: CodeTree) -> void:
	var quick := PackedInt32Array()
	quick.resize(1 << QUICK)
	var nodes := tree.nodes
	# Each place: a node, the bits that lead to it, and how many.
	var waiting := PackedInt32Array([0, 0, 0]) if not nodes.is_empty() else PackedInt32Array()
	while not waiting.is_empty():
		var at := waiting.size() - 3
		var node := waiting[at]
		var code := waiting[at + 1]
		var length := waiting[at + 2]
		waiting.resize(at)
		for side in 2:
			var below := nodes[node + side]
			var bits := code | side << length
			if below >= 0 and length + 1 < QUICK:
				waiting.append(below)
				waiting.append(bits)
				waiting.append(length + 1)
			else:
				var entry := -below if below >= 0 else (-below - 1) << 5 | length + 1
				for place in range(bits, 1 << QUICK, 2 << length):
					quick[place] = entry
	tree.quick = quick


## A frame's part of the sound: the first sample, then steps from the one before, a code for each byte.
func _read_sound(at: int) -> PackedByteArray:
	var samples := PackedByteArray()
	var size := _data.decode_u32(at)
	_bit = (at + 4) * 8
	if not _bits(1):
		return samples
	# The track's word has said how many sides and bits.
	_bits(2)
	samples.resize(size)
	var wide := _track_word & SOUND_WIDE != 0
	var low := _read_byte_tree()
	var high := _read_byte_tree() if wide else low
	var sample := _bits(8)
	if wide:
		sample = sample << 8 | _bits(8)
		samples.encode_u16(0, sample)
	else:
		samples[0] = sample
	var data := _data
	var bits := data.decode_u32(_bit >> 3) >> (_bit & 7)
	var have := 32 - (_bit & 7)
	var from := (_bit >> 3) + 4
	var low_quick := low.quick
	var low_nodes := low.nodes
	var low_values := low.values
	var high_quick := high.quick
	var high_nodes := high.nodes
	var high_values := high.values
	var found := 0
	for index in range(1, size >> 1 if wide else size):
		if have < 32:
			bits |= data.decode_u32(from) << have
			from += 4
			have += 32
		found = low_quick[bits & QUICK_MASK]
		if found >= 0:
			bits >>= found & 31
			have -= found & 31
			found >>= 5
		else:
			found = -found
			bits >>= QUICK
			have -= QUICK
			while found >= 0:
				found = low_nodes[found + (bits & 1)]
				bits >>= 1
				have -= 1
			found = -found - 1
		if not wide:
			sample = sample + low_values[found] & 0xff
			samples[index] = sample
			continue
		var step := low_values[found]
		if have < 32:
			bits |= data.decode_u32(from) << have
			from += 4
			have += 32
		found = high_quick[bits & QUICK_MASK]
		if found >= 0:
			bits >>= found & 31
			have -= found & 31
			found >>= 5
		else:
			found = -found
			bits >>= QUICK
			have -= QUICK
			while found >= 0:
				found = high_nodes[found + (bits & 1)]
				bits >>= 1
				have -= 1
			found = -found - 1
		sample = sample + (step | high_values[found] << 8) & 0xffff
		samples.encode_u16(index * 2, sample)
	return samples


func _read_blocks(at: int) -> void:
	var data := _data
	var out := pixels
	# Held once, so that writing does not copy it.
	pixels = PackedByteArray()
	var stride := width
	var across := width >> 2
	var blocks := across * (height >> 2)
	var runs := _runs
	var row_masks := _row_masks
	var type_quick := _types.quick
	var type_nodes := _types.nodes
	var type_values := _types.values
	var type_a := _types.last[0]
	var type_b := _types.last[1]
	var type_c := _types.last[2]
	var mask_quick := _masks.quick
	var mask_nodes := _masks.nodes
	var mask_values := _masks.values
	var mask_a := _masks.last[0]
	var mask_b := _masks.last[1]
	var mask_c := _masks.last[2]
	var pair_quick := _pairs.quick
	var pair_nodes := _pairs.nodes
	var pair_values := _pairs.values
	var pair_a := _pairs.last[0]
	var pair_b := _pairs.last[1]
	var pair_c := _pairs.last[2]
	var full_quick := _full.quick
	var full_nodes := _full.nodes
	var full_values := _full.values
	var full_a := _full.last[0]
	var full_b := _full.last[1]
	var full_c := _full.last[2]
	# The last three values are none at a frame's start. These are this frame's own copies.
	type_values[type_a] = 0
	type_values[type_b] = 0
	type_values[type_c] = 0
	mask_values[mask_a] = 0
	mask_values[mask_b] = 0
	mask_values[mask_c] = 0
	pair_values[pair_a] = 0
	pair_values[pair_b] = 0
	pair_values[pair_c] = 0
	full_values[full_a] = 0
	full_values[full_b] = 0
	full_values[full_c] = 0
	# The bits read ahead, the first the lowest, and how many. A code is at most 32 long.
	var bits := 0
	var have := 0
	var block := 0
	var found := 0
	while block < blocks:
		if have < 32:
			bits |= data.decode_u32(at) << have
			at += 4
			have += 32
		found = type_quick[bits & QUICK_MASK]
		if found >= 0:
			bits >>= found & 31
			have -= found & 31
			found >>= 5
		else:
			found = -found
			bits >>= QUICK
			have -= QUICK
			while found >= 0:
				found = type_nodes[found + (bits & 1)]
				bits >>= 1
				have -= 1
			found = -found - 1
		var type := type_values[found]
		if type != type_values[type_a]:
			type_values[type_c] = type_values[type_b]
			type_values[type_b] = type_values[type_a]
			type_values[type_a] = type
		var run := mini(runs[type >> 2 & 0x3f], blocks - block)
		var kind := type & 3
		if kind == 2:
			block += run
			continue
		for index in range(block, block + run):
			var to := (index / across) * stride * 4 + (index % across) * 4
			if kind == 0:
				if have < 32:
					bits |= data.decode_u32(at) << have
					at += 4
					have += 32
				found = pair_quick[bits & QUICK_MASK]
				if found >= 0:
					bits >>= found & 31
					have -= found & 31
					found >>= 5
				else:
					found = -found
					bits >>= QUICK
					have -= QUICK
					while found >= 0:
						found = pair_nodes[found + (bits & 1)]
						bits >>= 1
						have -= 1
					found = -found - 1
				var pair := pair_values[found]
				if pair != pair_values[pair_a]:
					pair_values[pair_c] = pair_values[pair_b]
					pair_values[pair_b] = pair_values[pair_a]
					pair_values[pair_a] = pair
				if have < 32:
					bits |= data.decode_u32(at) << have
					at += 4
					have += 32
				found = mask_quick[bits & QUICK_MASK]
				if found >= 0:
					bits >>= found & 31
					have -= found & 31
					found >>= 5
				else:
					found = -found
					bits >>= QUICK
					have -= QUICK
					while found >= 0:
						found = mask_nodes[found + (bits & 1)]
						bits >>= 1
						have -= 1
					found = -found - 1
				var mask := mask_values[found]
				if mask != mask_values[mask_a]:
					mask_values[mask_c] = mask_values[mask_b]
					mask_values[mask_b] = mask_values[mask_a]
					mask_values[mask_a] = mask
				var ground := (pair & 0xff) * 0x01010101
				var change := ground ^ (pair >> 8) * 0x01010101
				out.encode_u32(to, ground ^ (change & row_masks[mask & 15]))
				out.encode_u32(to + stride, ground ^ (change & row_masks[mask >> 4 & 15]))
				out.encode_u32(to + stride * 2, ground ^ (change & row_masks[mask >> 8 & 15]))
				out.encode_u32(to + stride * 3, ground ^ (change & row_masks[mask >> 12]))
			elif kind == 1:
				for half in 8:
					if have < 32:
						bits |= data.decode_u32(at) << have
						at += 4
						have += 32
					found = full_quick[bits & QUICK_MASK]
					if found >= 0:
						bits >>= found & 31
						have -= found & 31
						found >>= 5
					else:
						found = -found
						bits >>= QUICK
						have -= QUICK
						while found >= 0:
							found = full_nodes[found + (bits & 1)]
							bits >>= 1
							have -= 1
						found = -found - 1
					var two := full_values[found]
					if two != full_values[full_a]:
						full_values[full_c] = full_values[full_b]
						full_values[full_b] = full_values[full_a]
						full_values[full_a] = two
					# A row's right half comes first.
					out.encode_u16(to + (half >> 1) * stride + 2 - (half & 1) * 2, two)
			else:
				var color := (type >> 8) * 0x01010101
				out.encode_u32(to, color)
				out.encode_u32(to + stride, color)
				out.encode_u32(to + stride * 2, color)
				out.encode_u32(to + stride * 3, color)
		block += run
	pixels = out
