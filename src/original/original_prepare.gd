class_name OriginalPrepare
extends RefCounted

## The import without a window, for RecompLauncher's setup step (`-- --prepare --game=<the copy>`): lines
## of "progress <0..1> <text>" as it goes, "wrong-input game <reason>" for a copy that will not do, and an
## exit code of 0 when all is there. The launcher runs it again after every new release, and without the
## copy when the player has none at hand (`keeps_copy`).

const TEXT := "Pictures, sounds and texts from your copy"
const BUILT := "progress 1 Already built"
const ASK := "Havets Hersker needs your copy of the game again. Choose it on the game's page."


static func run(source: String, say: Callable = _print) -> int:
	var made := OriginalPack.about()
	if int(made.get("format", 0)) == OriginalImport.FORMAT and source in ["", str(made.get("source", ""))]:
		say.call(BUILT)
		return 0
	if source == "":
		source = OriginalCopy.known()
	if source == "":
		say.call(ASK)
		return 1
	say.call("progress 0.00 " + TEXT)
	var making := OriginalImport.new()
	var last := [0]
	var done := making.run(OriginalCopy.open(source), ProjectSettings.globalize_path(OriginalPack.file()), func(share: float) -> void:
		var percent := int(share * 100)
		if percent > last[0]:
			last[0] = percent
			say.call("progress %.2f %s" % [percent / 100.0, TEXT]))
	if done:
		return 0
	var why := making.problem % making.about
	say.call(why if making.problem == OriginalImport.CANNOT_WRITE else "wrong-input game " + why)
	return 1


static func _print(line: String) -> void:
	print(line)
