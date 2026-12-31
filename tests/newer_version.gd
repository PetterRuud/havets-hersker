extends SceneTree

## The question for a newer version (src/newer_version.gd): what is read out of GitHub's answer, what counts
## as newer, and who does not ask. Nothing is asked of GitHub here.
## It needs nothing of the original's.


func _initialize() -> void:
	var failed: Array[String] = []
	for case: Array in [["0.10.0", "0.9.2", true], ["0.9.2", "0.10.0", false], ["0.10.0", "0.10.0", false], ["0.10.1", "0.10.0", true],
			["1.0.0", "0.10.9", true], ["0.11.0", "1.0.0", false]]:
		if NewerVersion.is_newer(case[0], case[1]) != case[2]:
			failed.append("%s is newer than %s: %s" % [case[0], case[1], not case[2]])
	var answers := {
		'{"tag_name": "v0.11.0", "draft": false, "prerelease": false, "body": "News"}': "0.11.0",
		'{"tag_name": "v0.10.0"}': "",
		'{"tag_name": "v0.9.0"}': "",
		'{"tag_name": "v0.11.0", "draft": true}': "",
		'{"tag_name": "v0.11.0", "prerelease": true}': "",
		'{"tag_name": "v0.11.0-beta"}': "",
		'{"tag_name": "nightly"}': "",
		'{"tag_name": null}': "",
		'{"message": "API rate limit exceeded"}': "",
		'[]': "",
		'<html>': "",
		'': "",
	}
	for answer: String in answers:
		var got := NewerVersion.read(answer, "0.10.0")
		if got.get("version", "") != answers[answer]:
			failed.append("%s gives %s" % [answer, got])
	# Each system gets its own file, by the names tools/make_release.sh gives them.
	var packing := FileAccess.get_file_as_string("res://tools/make_release.sh")
	if not 'name="$PWD/builds/release/%s$version"' % NewerVersion.FILES in packing:
		failed.append("the releases' files are not called %s" % NewerVersion.FILES)
	var assets := [{"name": "README.txt"}, "nothing"]
	for system: String in NewerVersion.ENDS:
		if not "$name" + NewerVersion.ENDS[system] in packing:
			failed.append("no release has a file for %s" % system)
		assets.append({"name": "HavetsHersker-v0.11.0" + NewerVersion.ENDS[system], "browser_download_url": "https://example.invalid/" + system, "size": 1000.0, "digest": "sha256:ab"})
	var full := JSON.stringify({"tag_name": "v0.11.0", "assets": assets})
	for system: String in NewerVersion.ENDS:
		var file: Dictionary = NewerVersion.read(full, "0.10.0", system)["file"]
		if file.get("url") != "https://example.invalid/" + system or file.get("size") != 1000 or file.get("digest") != "sha256:ab":
			failed.append("%s gets %s" % [system, file])
		if file.has("list") or file.has("pieces"):
			failed.append("%s has pieces where there are none" % system)
	# A release with its pieces (tools/update_pieces.py) names them too, each system its own list.
	var cutting := FileAccess.get_file_as_string("res://tools/update_pieces.py")
	if not '-update.bin"' in cutting or not '-update-{system}.json"' in cutting or not 'NAME = "%s"' % NewerVersion.FILES in cutting:
		failed.append("the pieces' files are called something else")
	assets.append({"name": "HavetsHersker-v0.11.0" + NewerVersion.PIECES, "browser_download_url": "https://example.invalid/pieces"})
	for system: String in NewerVersion.ENDS:
		assets.append({"name": "HavetsHersker-v0.11.0" + NewerVersion.LIST % system, "browser_download_url": "https://example.invalid/list/" + system, "digest": "sha256:cd"})
	for system: String in NewerVersion.ENDS:
		var file: Dictionary = NewerVersion.read(JSON.stringify({"tag_name": "v0.11.0", "assets": assets}), "0.10.0", system)["file"]
		if file.get("url") != "https://example.invalid/" + system or file.get("pieces", {}).get("url") != "https://example.invalid/pieces" \
				or file.get("list", {}).get("url") != "https://example.invalid/list/" + system or file["list"]["digest"] != "sha256:cd":
			failed.append("%s gets the pieces %s" % [system, file])
	for none: String in [full.replace("HavetsHersker-v0.11.0", "HavetsHersker-v0.12.0"), '{"tag_name": "v0.11.0", "assets": null}', '{"tag_name": "v0.11.0"}']:
		if NewerVersion.read(none, "0.10.0", "Linux") != {"version": "0.11.0", "file": {}}:
			failed.append("a file out of nothing: %s" % NewerVersion.read(none, "0.10.0", "Linux"))
	if not (NewerVersion.read(full, "0.10.0", "Android")["file"] as Dictionary).is_empty():
		failed.append("another system gets a file")
	if NewerVersion.current().split(".").size() != 3:
		failed.append("this version is \"%s\"" % NewerVersion.current())
	if not NewerVersion.may_ask(false, false) or NewerVersion.may_ask(true, false) or NewerVersion.may_ask(false, true):
		failed.append("who asks")
	RemakeOptions.look_for_new = false
	if NewerVersion.may_ask(false, false):
		failed.append("asks though it is turned off")
	RemakeOptions.look_for_new = true
	# A player's own choice in the file is kept when the board writes the rest down.
	RemakeOptions.path = UserFiles.at("newer_version.ini")
	var file := ConfigFile.new()
	file.set_value("REMAKE", "look_for_new", false)
	file.save(RemakeOptions.path)
	RemakeOptions.keep_language("sv")
	file.load(RemakeOptions.path)
	if RemakeOptions.look_for_new or file.get_value("REMAKE", "look_for_new", true) != false:
		failed.append("the choice in the file is lost")
	DirAccess.remove_absolute(RemakeOptions.path)
	RemakeOptions.look_for_new = true
	# A test asks nobody.
	NewerVersion.look(root, func() -> void: failed.append("told of one"))
	await process_frame
	for node in root.get_children():
		if node is NewerVersion:
			failed.append("a test asks GitHub")
	print("NEWER VERSION " + ("OK" if failed.is_empty() else "FAIL\n  " + "\n  ".join(failed)))
	quit(0 if failed.is_empty() else 1)
