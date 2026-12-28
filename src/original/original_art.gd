class_name OriginalArt
extends RefCounted

## The original's picture files (Evers & Koranda, 1997), decoded:
##   .ALB, .FNT  albums: the word 0x65, the count of chunks, from 0xff a header of 0x40 bytes a chunk
##               (frames, width, height, bytes a frame, bytes in all), then the pixels, chunk after chunk
##   .PIC        a picture: 128 bytes of header, LZW (FUN_001376b0, FUN_00137400, FUN_0015cda0), and its
##               palette in the last 768 bytes
##   .PAL        a palette: 256 colours of three bytes, 0 to 63
## Pixels are one byte each, a place in the palette. Safe on worker threads.

const ALBUM_MAGIC := 0x65
const ALBUM_HEADERS := 0xff
const ALBUM_HEADER := 0x40
const PALETTE_BYTES := 768
const PIC_HEADER := 128
const LZW_CLEAR := 0x100


## A palette's bytes as full colours. `clear` makes colour 0 black, for a sheet where it is the empty
## one, so nothing of it shows at a sprite's edge.
static func palette(bytes: PackedByteArray, clear := false) -> PackedByteArray:
	var colors := bytes.slice(bytes.size() - PALETTE_BYTES)
	for index in colors.size():
		colors[index] = colors[index] * 255 / 63
	if clear:
		for index in 3:
			colors[index] = 0
	return colors


## An album's chunks: {count, width, height, at}, at being where the chunk's pixels start.
static func album(bytes: PackedByteArray) -> Array[Dictionary]:
	var chunks: Array[Dictionary] = []
	if bytes.size() < ALBUM_HEADERS or bytes.decode_u16(0) != ALBUM_MAGIC:
		return chunks
	var count := bytes.decode_u16(2)
	var at := ALBUM_HEADERS + count * ALBUM_HEADER
	for index in count:
		var head := ALBUM_HEADERS + index * ALBUM_HEADER
		var chunk := {"count": bytes.decode_u16(head), "width": bytes.decode_u16(head + 2), "height": bytes.decode_u16(head + 4), "at": at}
		at += chunk["count"] * chunk["width"] * chunk["height"]
		chunks.append(chunk)
	return chunks if at <= bytes.size() else ([] as Array[Dictionary])


## A .PIC as {width, height, pixels}, or nothing for a file that is none.
static func picture(bytes: PackedByteArray) -> Dictionary:
	if bytes.size() < PIC_HEADER + PALETTE_BYTES or bytes[0] != 0xff or bytes[1] != 1 or bytes[2] != 2 or bytes[3] != 8:
		return {}
	var width := bytes.decode_u16(0x42)
	var height := bytes.decode_u16(0x0a) - bytes.decode_u16(0x06) + 1
	var pixels := unpack(bytes, PIC_HEADER, bytes.size() - PALETTE_BYTES, width * height)
	return {"width": width, "height": height, "pixels": pixels} if pixels.size() == width * height else {}


## The LZW of a .PIC: codes of 9 to 12 bits, the lowest bit first. A code past 0x100 stands for a run
## already written, so the table keeps where each run starts in the output and how long it is.
static func unpack(bytes: PackedByteArray, start: int, end: int, size: int) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(size)
	var starts := PackedInt32Array()
	starts.resize(4097)
	var lengths := PackedInt32Array()
	lengths.resize(4097)
	var width := 9
	var mask := 0x1ff
	var next := 0x102
	var held := 0
	var bits := 0
	var at := start
	var done := 0
	var last_start := -1
	var last_length := 0
	while done < size:
		while bits < width:
			if at >= end:
				return out.slice(0, done)
			held |= bytes[at] << bits
			at += 1
			bits += 8
		var code := held & mask
		held >>= width
		bits -= width
		if code == LZW_CLEAR:
			width = 9
			mask = 0x1ff
			next = 0x102
			last_start = -1
			continue
		var here := done
		if code < LZW_CLEAR:
			out[done] = code
			done += 1
		else:
			# A code not in the table yet is the last run and its own first byte again.
			var from := last_start if code >= next else starts[code]
			var length := mini(last_length + 1 if code >= next else lengths[code], size - done)
			for step in length:
				out[done + step] = out[from + step]
			done += length
		if last_start >= 0:
			starts[next] = last_start
			lengths[next] = last_length + 1
			next += 1
			if next >= mask:
				width = width + 1 if width < 12 else 9
				mask = (1 << width) - 1
				if width == 9:
					next = 0x102
		last_start = here
		last_length = done - here
	return out


## Pixels with a palette as a picture: colour 0 empty if `clear`. The engine reads a PNG with a palette
## far faster than a script colours pixels, so they are wrapped in one.
static func image(pixels: PackedByteArray, width: int, height: int, colors: PackedByteArray, clear: bool) -> Image:
	var rows := PackedByteArray()
	var unfiltered := PackedByteArray([0])
	for y in height:
		rows.append_array(unfiltered)
		rows.append_array(pixels.slice(y * width, (y + 1) * width))
	var head := _word(width) + _word(height) + PackedByteArray([8, 3, 0, 0, 0])
	var png := PackedByteArray([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]) + _part("IHDR", head) + _part("PLTE", colors)
	if clear:
		png += _part("tRNS", PackedByteArray([0]))
	png += _part("IDAT", rows.compress(FileAccess.COMPRESSION_DEFLATE)) + _part("IEND", PackedByteArray())
	var made := Image.new()
	return made if made.load_png_from_buffer(png) == OK else null


static func _part(name: String, body: PackedByteArray) -> PackedByteArray:
	var part := name.to_ascii_buffer() + body
	# gzip ends with the same checksum a PNG asks for, and the length after it.
	var zipped := part.compress(FileAccess.COMPRESSION_GZIP)
	return _word(body.size()) + part + _word(zipped.decode_u32(zipped.size() - 8))


## A number as a PNG has it, the high byte first.
static func _word(value: int) -> PackedByteArray:
	var word := PackedByteArray([0, 0, 0, 0])
	word.encode_u32(0, value)
	word.reverse()
	return word
