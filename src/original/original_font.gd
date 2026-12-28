class_name OriginalFont
extends RefCounted

## The widths of GFONT.FNT's letters, for GFont. After the bitmaps each face has a block of 1280 bytes
## that opens with its 135 advances as words. A glyph's index is its character's code less 32.

const METRICS := "res://assets/ui/font/metrics.json"
const BLOCK := 1280
const FIRST := 32


static func metrics(copy: OriginalCopy) -> Dictionary:
	var bytes := copy.read("PICTURES/GFONT.FNT")
	var album := OriginalArt.album(bytes)
	var faces: Array = []
	if album.is_empty():
		return {"faces": faces}
	var last := album[album.size() - 1]
	var blocks: int = last["at"] + last["count"] * last["width"] * last["height"]
	for face: String in OriginalPictures.FACES:
		var number: int = OriginalPictures.FACES[face]
		var advances: Array = []
		for glyph: int in album[number]["count"]:
			advances.append(bytes.decode_u16(blocks + number * BLOCK + glyph * 2))
		faces.append({"id": face, "chunk": number, "file": face + ".png", "width": album[number]["width"], "height": album[number]["height"], "first": FIRST, "advances": advances})
	return {"faces": faces}
