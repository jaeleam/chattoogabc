class_name SurvivorBody
extends Node3D
## The art chat's average survivor body (Mixamo skeleton), scaled to true height and facing a given
## way, wearing whatever is in the clothing slots. Each garment glb is skinned to the same skeleton, so
## its mesh is moved under the body's Skeleton3D. Used by the inventory doll and the third-person view.

const BODY := "res://assets/models/characters/survivor_male_average_anim.glb"   # art (Nov 30): idle, walk, run, jump, slash
const HEIGHT := 1.78

var skeleton: Skeleton3D
var model: Node3D
var _worn := {}            # slot -> MeshInstance3D
var _held: Node3D
var _held_id := ""
var anim: AnimationPlayer
var _cur := ""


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
	var aps := model.find_children("*", "AnimationPlayer", true, false)
	if not aps.is_empty():
		anim = aps[0]
		_in_place()
		play("idle")
	GS.changed.connect(refresh)
	refresh()


## The walk and run clips carry root motion (art note): pin the hips over the feet, keeping the bob.
func _in_place() -> void:
	for nm in anim.get_animation_list():
		var a := anim.get_animation(nm)
		a.loop_mode = Animation.LOOP_LINEAR if nm in ["idle", "walk", "run"] else Animation.LOOP_NONE
		for t in a.get_track_count():
			if a.track_get_type(t) != Animation.TYPE_POSITION_3D or not String(a.track_get_path(t)).ends_with("Hips"):
				continue
			if a.track_get_key_count(t) == 0:
				continue
			# The travel is along the hips' own local axis (the Root bone is turned), so take out the straight-line
			# drift from first key to last, whatever axis it's on, and keep the bob and sway (Joe: the run looped
			# forward and snapped back).
			var n := a.track_get_key_count(t)
			var p0: Vector3 = a.track_get_key_value(t, 0)
			var drift: Vector3 = (a.track_get_key_value(t, n - 1) as Vector3) - p0
			var t0 := a.track_get_key_time(t, 0)
			var span := maxf(a.track_get_key_time(t, n - 1) - t0, 0.001)
			for k in n:
				var p: Vector3 = a.track_get_key_value(t, k)
				a.track_set_key_value(t, k, p - drift * ((a.track_get_key_time(t, k) - t0) / span))


## Plays a clip (idle, walk, run, jump, slash), blending from the last; speed scales the clip.
func play(nm: String, speed := 1.0) -> void:
	if not anim or not anim.has_animation(nm):
		return
	anim.speed_scale = speed
	if nm == _cur and anim.is_playing():
		return
	_cur = nm
	anim.play(nm, 0.25)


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


## A relaxed standing pose for the inventory doll (Joe: no A-pose): arms down at the sides, elbows a little
## bent, set straight on the bones so the clothing skinned to them follows. `out` is how far the hands stay
## off the thighs (0 = touching).
func relax(out := 0.2, bend := 0.25) -> void:
	if not skeleton:
		return
	for side in ["Left", "Right"]:
		var sign_z := 1.0 if side == "Right" else -1.0      # the art faces +X with its right side at +Z
		var b_arm := skeleton.find_bone("mixamorig_%sArm" % side)
		var b_fore := skeleton.find_bone("mixamorig_%sForeArm" % side)
		var b_hand := skeleton.find_bone("mixamorig_%sHand" % side)
		if b_arm < 0 or b_fore < 0:
			continue
		var ra := skeleton.get_bone_global_rest(b_arm)
		var rf := skeleton.get_bone_global_rest(b_fore)
		var rh := skeleton.get_bone_global_rest(b_hand) if b_hand >= 0 else rf
		var up_len := rf.origin.distance_to(ra.origin)
		var fo_len := rh.origin.distance_to(rf.origin)
		var t_up := Vector3(0.02, -1.0, out * sign_z).normalized()
		var t_fo := Vector3(bend, -1.0, out * 0.6 * sign_z).normalized()
		var q1 := Quaternion(ra.basis.y.normalized(), t_up)
		skeleton.set_bone_global_pose(b_arm, Transform3D(Basis(q1) * ra.basis.orthonormalized(), ra.origin))
		var elbow := ra.origin + t_up * up_len
		var fb := Basis(q1) * rf.basis.orthonormalized()
		var q2 := Quaternion(fb.y.normalized(), t_fo)
		skeleton.set_bone_global_pose(b_fore, Transform3D(Basis(q2) * fb, elbow))
		if b_hand >= 0:
			skeleton.set_bone_global_pose(b_hand, Transform3D(Basis(q2) * Basis(q1) * rh.basis.orthonormalized(), elbow + t_fo * fo_len))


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
	var bone := "mixamorig_RightHand" if skeleton.find_bone("mixamorig_RightHand") >= 0 else "mixamorig:RightHand"
	if skeleton.find_bone(bone) < 0:
		return
	var att := BoneAttachment3D.new()
	att.bone_name = bone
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
