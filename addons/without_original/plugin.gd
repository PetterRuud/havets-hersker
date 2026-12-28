@tool
extends EditorPlugin

## Leaves the original's files out of every export (OriginalPaths), as a checkout that has decoded them
## holds them among the remake's own.

var _filter: OriginalFilter


func _enter_tree() -> void:
	_filter = OriginalFilter.new()
	add_export_plugin(_filter)


func _exit_tree() -> void:
	remove_export_plugin(_filter)
	_filter = null


class OriginalFilter extends EditorExportPlugin:
	func _get_name() -> String:
		return "WithoutOriginal"

	func _export_file(path: String, _type: String, _features: PackedStringArray) -> void:
		if OriginalPaths.is_original(path):
			skip()
