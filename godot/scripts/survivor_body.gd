class_name SurvivorBody
extends Node3D
## The art chat's average survivor body (Mixamo skeleton), scaled to true height and facing a given
## way, wearing whatever is in the clothing slots. Each garment glb is skinned to the same skeleton, so
## its mesh is moved under the body's Skeleton3D. Used by the inventory doll and the third-person view.

const BODY := "res://assets/models/characters/survivor_male_average_rigged.glb"
const HEIGHT := 1.78

var skeleton: Skeleton3D
var model: Node3D
var _worn := {}            # slot -> MeshInstance3D
var _held: Node3D
var _held_id := ""


## facing_yaw: radians to turn the art (which faces +X). -PI/2 faces +Z (the doll camera);
## +PI/2 faces -Z (Godot's forward, the player).
func setup(facing_yaw: float) -> void:
	var scene := load(BODY) as PackedScene
	if not scene:
		return
	model = scene.instantiate()
	model.rotation.y = facing_yaw
	add_child(model)
	var sks := model.find_children("*", "Skeleton3D", true, false)
	if not sks.is_empty():
		skeleton = sks[0]
	var aabb := PlayerActionsHelper.aabb_of(model)
	var s := HEIGHT / maxf(aabb.size.y, 0.01)
	model.scale = Vector3.ONE * s
	model.position.y = -aabb.position.y * s
	GS.changed.connect(refresh)
	refresh()


func refresh() -> void:
	if not skeleton or not is_inside_tree():
		return
	for slot in Items.EQUIP_SLOTS:
		var id: String = GS.equip.get(slot, "")
		var cur: MeshInstance3D = _worn.get(slot)
		if cur and (id == "" or cur.get_meta("item") != id):
			cur.queue_free()
			_worn.erase(slot)
			cur = null
		if id != "" and not cur:
			var g := _garment(id)
			if g:
				_worn[slot] = g


## Puts the item in the right hand (held relaxed at the side), or clears it.
func hold(id: String) -> void:
	if id == _held_id or not skeleton:
		return
	_held_id = id
	if _held:
		_held.queue_free()
		_held = null
	var it := Items.get_item(id)
	if it.is_empty() or it.get("type") == "wear":
		return
	var bi := skeleton.find_bone("mixamorig:RightHand")
	if bi < 0:
		return
	var att := BoneAttachment3D.new()
	att.bone_name = "mixamorig:RightHand"
	skeleton.add_child(att)
	_held = att
	var inst: Node3D = (load(String(it.model)) as PackedScene).instantiate()
	var holder := Node3D.new()
	holder.add_child(inst)
	var aabb := PlayerActionsHelper.aabb_of(inst)
	var longest := maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z))
	# True size in the world; the skeleton is scaled with the body, so undo that scale here.
	var s := float(it.get("size", 0.3)) / maxf(longest, 0.001) / maxf(model.scale.x, 0.001)
	inst.scale = Vector3.ONE * s
	inst.position = -aabb.get_center() * s
	holder.position = Vector3(0, 0.08, 0.03) / maxf(model.scale.x, 0.001)
	att.add_child(holder)


func _garment(id: String) -> MeshInstance3D:
	var scene := load(String(Items.get_item(id).model)) as PackedScene
	if not scene:
		return null
	var g: Node3D = scene.instantiate()
	var meshes := g.find_children("*", "MeshInstance3D", true, false)
	if meshes.is_empty():
		g.free()
		return null
	var mi := meshes[0] as MeshInstance3D
	mi.get_parent().remove_child(mi)
	g.free()
	mi.set_meta("item", id)
	skeleton.add_child(mi)
	mi.transform = Transform3D.IDENTITY
	mi.skeleton = NodePath("..")
	return mi
