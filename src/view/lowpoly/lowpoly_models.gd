class_name LowpolyModels
extends RefCounted

## Made models for the low-poly look, when the user has made them (Tripo, 2026-11-13: "it can create
## 3d models if needed"): res://assets/models/NAME.glb. A model that is not there leaves the
## code-built one (LowpolyBuilder) in its place, so the look works with any, all or none of them.
##
## Expected (see the reply of 2026-11-13): Y up, the origin at the middle of the base, the front
## towards +Z. Each is fitted by its width, so its own units do not matter.
##   house_a .. house_d   town houses (the town screen's far houses)
##   factory_small, factory_large   the town's factories
##   castle, kontor       the harbor's fort (standing, undamaged) and kontor

const FOLDER := "res://assets/models/"
const HOUSES := ["house_a", "house_b", "house_c", "house_d"]

static var _meshes: Dictionary = {}
static var _lock := Mutex.new()


static func has(name: String) -> bool:
	return ResourceLoader.exists(FOLDER + name + ".glb")


## The model's mesh, or null when it is not there. The first mesh in the file; loaded once.
static func mesh(name: String) -> Mesh:
	_lock.lock()
	var found: Mesh = _meshes.get(name)
	if found == null and not _meshes.has(name):
		if has(name):
			var scene := load(FOLDER + name + ".glb") as PackedScene
			if scene != null:
				var root := scene.instantiate()
				found = _first_mesh(root)
				root.free()
		_meshes[name] = found
	_lock.unlock()
	return found


static func _first_mesh(node: Node) -> Mesh:
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		return (node as MeshInstance3D).mesh
	for child in node.get_children():
		var found := _first_mesh(child)
		if found != null:
			return found
	return null


## The house models there are.
static func houses() -> Array:
	var found := []
	for name in HOUSES:
		if mesh(name) != null:
			found.append(mesh(name))
	return found


## Where a model stands with its base's middle at `at`, turned by `turn`, `width` across.
static func placed(model: Mesh, at: Vector3, turn: float, width: float) -> Transform3D:
	var box := model.get_aabb()
	var base := Vector3(box.position.x + box.size.x / 2.0, box.position.y, box.position.z + box.size.z / 2.0)
	var scale := width / maxf(box.size.x, 0.001)
	return Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * scale), at) * Transform3D(Basis.IDENTITY, -base)


## A node holding the model fitted to `width` with its base's middle at the node's origin, or null
## when the model is not there. The node can then be placed, turned and scaled as a whole.
static func node(name: String, width: float) -> Node3D:
	var model := mesh(name)
	if model == null:
		return null
	var holder := Node3D.new()
	var inner := MeshInstance3D.new()
	inner.mesh = model
	inner.transform = placed(model, Vector3.ZERO, 0.0, width)
	holder.add_child(inner)
	return holder
