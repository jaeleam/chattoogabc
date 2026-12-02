class_name Viewmodel
extends Node3D
## First-person hands, arms and what they hold (second rework, Nov 30 night, from Joe's playtest).
##
## How it's built:
##   * The ARMS are the survivor's own arms: the upper arm and forearm cut out of the third-person body mesh
##     (same skin, same texture), on its own skeleton, posed every frame so the forearm runs straight out of
##     each first-person hand's wrist and the upper arm reaches back to a shoulder below the view.
##   * The HANDS are art's rigged first-person hands, tinted to the body's skin. The right hand is the right
##     model and the left hand the left model (no mirrored right hand any more).
##   * Every hand pose is "aimed": a grip point, the direction the thumb points along the haft, and the
##     forearm toward its shoulder; so the back of the hand faces out and the wrist never bends wrong.
##   * The held item is a child of the right-hand pivot (_vm), its haft along the pivot's +Y through the fist.
##   * Swings use Driftwright's keyframed movesets; fists alternate hands; right mouse blocks.

const HAND_SCALE := 1.25
const FIST := Vector3(0.035, 0.085, 0.0)       # centre of the closed fist, in the hand model's space
# The right hand in pivot space: fingers ahead (-Z), palm toward -X, thumb up the haft (+Y), forearm +Z.
const HAND_BASIS := Basis(Vector3(-1, 0, 0), Vector3(0, 0, -1), Vector3(0, -1, 0))
const MX := Basis(Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1))
const MZ := Basis(Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, -1))
const SHOULDER_R := Vector3(0.36, -0.62, 0.28)
const SHOULDER_L := Vector3(-0.36, -0.62, 0.28)
# The pike keeps the lower shoulders its two-handed hold was tuned on (Joe: the pike is the reference).
const PIKE_SHOULDER_R := Vector3(0.3, -0.72, 0.12)
const SPEARS := ["wooden_spear", "throwing_spear"]
static var PIKE_LEFT_ROLL := 0.0


func _shoulder(left: bool) -> Vector3:
	var r := PIKE_SHOULDER_R if _id in SPEARS else SHOULDER_R
	return Vector3(-r.x, r.y, r.z) if left else r
const BODY := "res://assets/models/characters/survivor_male_average_rigged.glb"
const ARM_R := "res://assets/models/viewmodel/fp_arm_right.glb"
const ARM_L := "res://assets/models/viewmodel/fp_arm_left.glb"
const ARM_THIN := 0.82                        # forearm and upper arm girth (Joe: the forearm looked oversized)
const CURL := 1.0                             # fingers close this much past art's grip poses (Joe: grips read as claws)
const ARM_SCALE := 1.85                        # the body model is about 1 m tall
const FP_FOREARM := 0.13                       # how much forearm the first-person hand model carries (scaled)

const HAFT := ["wooden_spear", "throwing_spear", "hafted_hammerstone", "digging_stick", "torch", "stick", "sapling"]
const THIN_HEAD := ["wooden_spear", "throwing_spear", "digging_stick"]   # the working end is the thin, pointed one
const GRIP_AT := {"wooden_spear": 0.3, "throwing_spear": 0.45, "hafted_hammerstone": 0.1, "digging_stick": 0.18,
	"torch": 0.2, "stick": 0.3, "sapling": 0.3}
const REVERSE := ["digging_stick"]             # held point-down: the working end comes out of the little-finger side
const SPEAR_LEFT := 0.45                        # metres up the pike from the right hand to the left

# Rest and block poses: [grip point, thumb direction along the haft, roll in degrees about that direction].
# Camera space: x right, y up, -z ahead. All in right-hand space (the left hand is the mirror).
const REST := {
	"": [Vector3(0.16, -0.16, -0.4), Vector3(-0.6, 0.5, -0.6), 0.0, true],
	"wooden_spear": [Vector3(0.05, -0.34, -0.42), Vector3(0.0, 0.12, -1.0), 0.0],
	"throwing_spear": [Vector3(0.2, -0.25, -0.42), Vector3(-0.06, 0.14, -1.0), 0.0],
	"digging_stick": [Vector3(0.2, -0.16, -0.42), Vector3(0.3, 0.9, 0.3), 0.0],
	"hafted_hammerstone": [Vector3(0.22, -0.2, -0.44), Vector3(-0.25, 0.9, -0.35), 30.0],
	"hammerstone": [Vector3(0.2, -0.18, -0.42), Vector3(-0.35, 0.85, -0.3), 25.0],
	"torch": [Vector3(0.24, -0.3, -0.46), Vector3(-0.15, 0.95, -0.2), 0.0],
	"gourd_carrier": [Vector3(0.2, -0.17, -0.4), Vector3(-0.3, 0.9, -0.2), 10.0],
	"_haft": [Vector3(0.24, -0.28, -0.46), Vector3(-0.15, 0.95, -0.2), 0.0],
	"_small": [Vector3(0.22, -0.24, -0.44), Vector3(-0.3, 0.9, -0.25), 15.0],
}
const BLOCK := {
	"": [Vector3(0.085, -0.06, -0.33), Vector3(-0.6, 0.65, -0.4), 0.0, true],
	"torch": [Vector3(0.16, -0.2, -0.4), Vector3(-0.75, 0.6, -0.15), 0.0],
	"hafted_hammerstone": [Vector3(0.2, -0.24, -0.38), Vector3(-0.8, 0.55, -0.2), 0.0],
	"wooden_spear": [Vector3(0.2, -0.2, -0.3), Vector3(-0.85, 0.45, -0.25), 70.0],
}

var camera: Camera3D
var player: TestWalker
var torch_left := false                          # H swaps the torch to the other hand
var blocking := false:
	set(v):
		if v and not blocking:
			block_since = Time.get_ticks_msec() / 1000.0
		blocking = v
var block_since := -100.0                        # when the guard went up (the 0.22 s parry window)

## Driftwright's guard table (game_state.gd block_stam_mult / block_chip): [stamina per point blocked,
## share of the blow that still gets through].
const GUARD := {"": [2.4, 0.35], "torch": [1.9, 0.15], "hafted_hammerstone": [1.9, 0.15], "wooden_spear": [1.6, 0.1]}


func guard() -> Array:
	var id := _id if _id != "?" else ""
	return GUARD.get(id, GUARD[""])


func parrying() -> bool:
	return blocking and Time.get_ticks_msec() / 1000.0 - block_since < 0.22

var _vm: Node3D                                    # the right hand's pivot; the held item hangs off it
var _hand: Node3D
var _hand_anim: AnimationPlayer
var _left: Node3D
var _left_anim: AnimationPlayer
var _held: Node3D
var _id := "?"
var _rest := Transform3D.IDENTITY
var _arm_r := {}
var _arm_l := {}
var _block_k := 0.0
var _torch_fire: Node3D
var _right_local := Transform3D.IDENTITY          # right hand model -> right pivot
var _left_local := Transform3D.IDENTITY           # left hand model -> left pivot


func setup(cam: Camera3D, p: TestWalker) -> void:
	camera = cam
	player = p
	_vm = Node3D.new()
	camera.add_child(_vm)
	var hb := HAND_BASIS.scaled(Vector3.ONE * HAND_SCALE)
	_right_local = Transform3D(hb, -(hb * FIST))
	_left_local = Transform3D(MX, Vector3.ZERO) * _right_local * Transform3D(MZ, Vector3.ZERO)
	var tint := _skin_tint()
	# Art's first-person arms (717f3c6, dfd9442): the hand with the survivor's arm grafted on, shoulder to
	# fingertips, same hand space as the hands (wrist at the origin, fingers +Y). The arm is bent in code.
	# Art matched the skin at the join; match the whole arm to the third-person body's average skin too (in the
	# game's sun the grafted arm read pale).
	tint = _skin_tint_for(ARM_R) if ResourceLoader.exists(ARM_R) else tint
	_hand = _load_hand(ARM_R if ResourceLoader.exists(ARM_R) else "res://assets/models/viewmodel/fp_hand_right.glb", tint)
	if _hand:
		camera.add_child(_hand)
		_hand_anim = _anim_of(_hand)
	_left = _load_hand(ARM_L if ResourceLoader.exists(ARM_L) else "res://assets/models/viewmodel/fp_hand_left.glb", tint)
	if _left:
		camera.add_child(_left)
		_left_anim = _anim_of(_left)
	if not _rigged_arm(_hand):
		_arm_r = _make_arm(false)
		_arm_l = _make_arm(true)


func _anim_of(n: Node) -> AnimationPlayer:
	var aps := n.find_children("*", "AnimationPlayer", true, false)
	return aps[0] if not aps.is_empty() else null


func _load_hand(path: String, tint: Color) -> Node3D:
	var scene := load(path) as PackedScene
	if not scene:
		return null
	var h: Node3D = scene.instantiate()
	for mi in h.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for si in m.mesh.get_surface_count():
			var mat := m.mesh.surface_get_material(si)
			if mat is StandardMaterial3D:
				var t := (mat as StandardMaterial3D).duplicate() as StandardMaterial3D
				t.albedo_color = tint
				t.roughness = maxf(t.roughness, 0.72)
				m.set_surface_override_material(si, t)
	return h


static var _tint_cache := Color(0, 0, 0, 0)

## The colour that takes the first-person hands' skin to the body's skin (Joe: the arms didn't match).
func _skin_tint() -> Color:
	if _tint_cache.a > 0.0:
		return _tint_cache
	var body := _avg_albedo(BODY)
	var hand := _avg_albedo("res://assets/models/viewmodel/fp_hand_right.glb")
	var c := Color(0.86, 0.76, 0.66)
	if body.a > 0.0 and hand.a > 0.0:
		c = Color(clampf(body.r / hand.r, 0.4, 1.6), clampf(body.g / hand.g, 0.4, 1.6), clampf(body.b / hand.b, 0.4, 1.6))
	_tint_cache = c
	return c


func _skin_tint_for(path: String) -> Color:
	var body := _avg_albedo(BODY)
	var arm := _avg_albedo(path)
	if body.a <= 0.0 or arm.a <= 0.0:
		return Color(1, 1, 1)
	return Color(clampf(body.r / arm.r, 0.5, 1.2), clampf(body.g / arm.g, 0.5, 1.2), clampf(body.b / arm.b, 0.5, 1.2))


func _avg_albedo(path: String) -> Color:
	var n: Node = (load(path) as PackedScene).instantiate()
	var out := Color(0, 0, 0, 0)
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var mat := (mi as MeshInstance3D).mesh.surface_get_material(0)
		if mat is StandardMaterial3D and (mat as StandardMaterial3D).albedo_texture:
			var img := (mat as StandardMaterial3D).albedo_texture.get_image()
			if img:
				if img.is_compressed():
					img.decompress()
				img.resize(16, 16, Image.INTERPOLATE_BILINEAR)
				# The skin only: skip near-black background texels.
				var sum := Vector3.ZERO
				var cnt := 0
				for y in 16:
					for x in 16:
						var px := img.get_pixel(x, y)
						if px.r + px.g + px.b > 0.35:
							sum += Vector3(px.r, px.g, px.b)
							cnt += 1
				if cnt > 0:
					sum /= cnt
					out = Color(sum.x, sum.y, sum.z, 1.0)
			break
	n.free()
	return out


# --- The arms: cut from the survivor's body ----------------------------------------------

## The upper arm and forearm of the survivor body, skinned to its own skeleton, hung under the camera so
## the shoulder joint sits at SHOULDER_R / SHOULDER_L.
func _make_arm(left: bool) -> Dictionary:
	var scene := load(BODY) as PackedScene
	if not scene:
		return {}
	var holder := Node3D.new()
	camera.add_child(holder)
	var n: Node3D = scene.instantiate()
	holder.add_child(n)
	var sks := n.find_children("*", "Skeleton3D", true, false)
	var mis := n.find_children("*", "MeshInstance3D", true, false)
	if sks.is_empty() or mis.is_empty():
		holder.queue_free()
		return {}
	var sk: Skeleton3D = sks[0]
	var mi: MeshInstance3D = mis[0]
	var side := "Left" if left else "Right"
	var b_arm := sk.find_bone("mixamorig_%sArm" % side)
	var b_fore := sk.find_bone("mixamorig_%sForeArm" % side)
	var b_hand := sk.find_bone("mixamorig_%sHand" % side)
	mi.mesh = _arm_mesh(mi, sk, [b_arm, b_fore])
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for c in n.find_children("*", "MeshInstance3D", true, false):
		if c != mi:
			(c as Node3D).visible = false
	# The body faces +X with its right side at +Z; turn it to face the view's -Z with its right at +X.
	var hb := Basis(Vector3.UP, PI * 0.5).scaled(Vector3.ONE * ARM_SCALE)
	var sk_in := _local_xf(n, sk)
	var shoulder_rest := sk_in * sk.get_bone_global_rest(b_arm).origin
	holder.transform = Transform3D(hb, (SHOULDER_L if left else SHOULDER_R) - hb * shoulder_rest)
	var r_arm := sk.get_bone_global_rest(b_arm)
	var r_fore := sk.get_bone_global_rest(b_fore)
	var r_hand := sk.get_bone_global_rest(b_hand)
	return {"holder": holder, "sk": sk, "arm": b_arm, "fore": b_fore, "hand": b_hand,
		"r_arm": r_arm, "r_fore": r_fore, "r_hand": r_hand,
		"up_len": (r_fore.origin - r_arm.origin).length(), "fore_len": (r_hand.origin - r_fore.origin).length()}


## A copy of the body mesh keeping only the triangles skinned (mostly) to the given bones.
func _arm_mesh(mi: MeshInstance3D, sk: Skeleton3D, bones: Array) -> ArrayMesh:
	var src := mi.mesh
	var bind_ok := {}
	var skin := mi.skin
	if skin:
		for i in skin.get_bind_count():
			var bi := skin.get_bind_bone(i)
			if bi < 0:
				bi = sk.find_bone(skin.get_bind_name(i))
			if bi in bones:
				bind_ok[i] = true
	else:
		for b in bones:
			bind_ok[b] = true
	var out := ArrayMesh.new()
	for si in src.get_surface_count():
		var arr := src.surface_get_arrays(si)
		var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var bi: PackedInt32Array = arr[Mesh.ARRAY_BONES]
		var bw: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
		var nv := verts.size()
		if nv == 0 or bi.is_empty():
			continue
		var per := bi.size() / nv
		var keep := PackedByteArray()
		keep.resize(nv)
		for v in nv:
			var w := 0.0
			for k in per:
				if bind_ok.has(bi[v * per + k]):
					w += bw[v * per + k]
			keep[v] = 1 if w >= 0.5 else 0
		var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		if idx.is_empty():
			idx.resize(nv)
			for v in nv:
				idx[v] = v
		var kept := PackedInt32Array()
		for t in range(0, idx.size() - 2, 3):
			if keep[idx[t]] and keep[idx[t + 1]] and keep[idx[t + 2]]:
				kept.append(idx[t])
				kept.append(idx[t + 1])
				kept.append(idx[t + 2])
		# Keep only the vertices the arm uses (the body's other ~95% would still be skinned every frame).
		var remap := PackedInt32Array()
		remap.resize(nv)
		remap.fill(-1)
		var used := PackedInt32Array()
		for i in kept.size():
			var v := kept[i]
			if remap[v] < 0:
				remap[v] = used.size()
				used.append(v)
			kept[i] = remap[v]
		for ai in Mesh.ARRAY_MAX:
			if ai == Mesh.ARRAY_INDEX or arr[ai] == null:
				continue
			var src_a = arr[ai]
			var per_v: int = src_a.size() / nv
			var dst = src_a.duplicate()
			dst.resize(used.size() * per_v)
			for j in used.size():
				for q in per_v:
					dst[j * per_v + q] = src_a[used[j] * per_v + q]
			arr[ai] = dst
		arr[Mesh.ARRAY_INDEX] = kept
		var flags := Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if per == 8 else 0
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, [], {}, flags)
		out.surface_set_material(out.get_surface_count() - 1, src.surface_get_material(si))
	return out


## Poses one arm: the forearm straight out of the hand's wrist (so the wrist never looks broken), the upper
## arm from the shoulder to the elbow, stretched or shortened to fit.
func _pose_arm(arm: Dictionary, hand: Node3D, on: bool) -> void:
	if arm.is_empty():
		return
	var holder: Node3D = arm.holder
	holder.visible = on and hand != null and hand.visible
	if not holder.visible:
		return
	var sk: Skeleton3D = arm.sk
	var cam_inv := camera.global_transform.affine_inverse()
	var hx := cam_inv * hand.global_transform
	var wrist := hx.origin
	var back := hx.basis.y.normalized() * -1.0               # down the hand model's forearm
	var to_sk := (cam_inv * sk.global_transform).affine_inverse()
	var s := ARM_SCALE
	var r_arm: Transform3D = arm.r_arm
	var r_fore: Transform3D = arm.r_fore
	var r_hand: Transform3D = arm.r_hand
	var fore_len := float(arm.fore_len) * s
	var up_len := float(arm.up_len) * s
	var shoulder := (cam_inv * sk.global_transform) * r_arm.origin
	# The forearm straight out of the wrist, unless that would leave the upper arm far too long (a punch or
	# a reach): then the arm straightens along the line from shoulder to wrist, both parts stretched alike.
	var elbow := wrist + back * (fore_len + FP_FOREARM * 0.2)
	var k_a := (elbow - shoulder).length() / maxf(up_len, 0.001)
	if k_a > 1.3:
		var straight := shoulder + (wrist - shoulder) * (up_len / (up_len + fore_len))
		straight += Vector3(0, -0.04, 0) * clampf((wrist - shoulder).length() / (up_len + fore_len), 0.0, 1.0)
		elbow = elbow.lerp(straight, clampf((k_a - 1.3) / 0.5, 0.0, 1.0))
	# Upper arm.
	var d1 := (to_sk.basis * (elbow - shoulder)).normalized()
	var want1 := (to_sk * elbow - r_arm.origin).length()
	var k1 := clampf(want1 / maxf(float(arm.up_len), 0.001), 0.5, 3.0)
	var y1 := r_arm.basis.y.normalized()
	var q1 := Quaternion(y1, d1)
	var b1 := (Basis(q1) * r_arm.basis.orthonormalized())
	sk.set_bone_global_pose(int(arm.arm), Transform3D(b1.scaled_local(Vector3(1.0, k1, 1.0)), r_arm.origin))
	# Forearm, from the elbow to the wrist.
	var e_sk := to_sk * elbow
	var w_sk := to_sk * wrist
	var base := Basis(q1) * r_fore.basis.orthonormalized()
	var d2 := (w_sk - e_sk).normalized()
	var q2 := Quaternion(base.y.normalized(), d2)
	var b2 := Basis(q2) * base
	var k2 := (w_sk - e_sk).length() / maxf(float(arm.fore_len), 0.001)
	sk.set_bone_global_pose(int(arm.fore), Transform3D(b2.scaled_local(Vector3(1.0, k2, 1.0)), e_sk))
	sk.set_bone_global_pose(int(arm.hand), Transform3D(Basis(q2) * Basis(q1) * r_hand.basis.orthonormalized(), w_sk))


## The art arm's bones, found once per model.
func _rigged_arm(n: Node3D) -> bool:
	if not n:
		return false
	var sks := n.find_children("*", "Skeleton3D", true, false)
	if sks.is_empty():
		return false
	var sk: Skeleton3D = sks[0]
	return sk.find_bone("upperarm") >= 0 and sk.find_bone("lowerarm") >= 0


## Bends art's grafted arm for this frame: the hand stays where it holds; the forearm runs back from the
## wrist (or, on a long reach, straightens toward the shoulder); the upper arm reaches back to a shoulder
## below the view, stretched or shortened to fit, so its cut end never shows.
func _bend_arm(n: Node3D, shoulder_cam: Vector3, straighten := false) -> void:
	if not n or not n.visible:
		return
	var sks := n.find_children("*", "Skeleton3D", true, false)
	if sks.is_empty():
		return
	var sk: Skeleton3D = sks[0]
	var b_sh := sk.find_bone("shoulder")
	var b_up := sk.find_bone("upperarm")
	var b_lo := sk.find_bone("lowerarm")
	var b_fo := sk.find_bone("forearm")
	if b_up < 0 or b_lo < 0:
		return
	var cam_inv := camera.global_transform.affine_inverse()
	var to_sk := (cam_inv * sk.global_transform).affine_inverse()
	var S := to_sk * shoulder_cam                         # the shoulder target, in the arm's own space
	var r_up := sk.get_bone_global_rest(b_up)
	var r_lo := sk.get_bone_global_rest(b_lo)
	var r_fo := sk.get_bone_global_rest(b_fo) if b_fo >= 0 else r_lo
	var hand := Vector3.ZERO
	var fore_len := r_lo.origin.length()
	var up_len := (r_lo.origin - r_up.origin).length()
	var E := r_lo.origin
	# The forearm stays in line with the back of the hand (Joe: broken wrists): the elbow is where the rest
	# pose has it and only the upper arm stretches to the shoulder point. The spears (Joe's reference hold)
	# keep their slight straightening on a long reach, limited to 15 degrees at the wrist.
	# The upper arm always runs from the elbow away down, out and back, off the screen (so on a swing it
	# can't sweep across the view): the shoulder point follows the elbow instead of staying put.
	var side := signf(shoulder_cam.x) if absf(shoulder_cam.x) > 0.01 else 1.0
	var e_cam := (cam_inv * sk.global_transform) * E
	var away := Vector3(0.3 * side, -0.65, 0.7).normalized()
	var s_cam := e_cam + away * up_len * (cam_inv * sk.global_transform).basis.get_scale().x * 1.3
	if not straighten:
		S = to_sk * s_cam
	if straighten:
		var k_a := (E - S).length() / maxf(up_len, 0.001)
		if k_a > 1.4:
			var straight := S + (hand - S) * (up_len / (up_len + fore_len))
			var want := E.lerp(straight, clampf((k_a - 1.4) / 0.6, 0.0, 1.0))
			var lim := deg_to_rad(15.0)
			var a0 := E.normalized()
			var a1 := want.normalized()
			var ang := a0.angle_to(a1)
			if ang > lim:
				a1 = a0.slerp(a1, lim / ang)
			E = a1 * fore_len
	# Upper arm, shoulder to elbow.
	var d1 := (E - S).normalized()
	var q1 := Quaternion(r_up.basis.y.normalized(), d1)
	var k1 := clampf((E - S).length() / maxf(up_len, 0.001), 0.3, 6.0)
	var b1 := Basis(q1) * r_up.basis.orthonormalized()
	if b_sh >= 0:
		# The cut shoulder piece is shrunk to nothing at the top of the upper arm, so its torn edge never shows.
		var r_sh := sk.get_bone_global_rest(b_sh)
		sk.set_bone_global_pose(b_sh, Transform3D((Basis(q1) * r_sh.basis.orthonormalized()).scaled(Vector3.ONE * 0.05), S))
	sk.set_bone_global_pose(b_up, Transform3D(b1.scaled_local(Vector3(ARM_THIN, k1, ARM_THIN)), S))
	# Forearm, elbow to wrist (twist bone split as in the rest pose).
	# Forearm at its rest line, a little slimmer (Joe: oversized), tapering back to full at the wrist.
	var q2 := Quaternion(r_lo.basis.y.normalized(), (hand - E).normalized())
	sk.set_bone_global_pose(b_lo, Transform3D((Basis(q2) * r_lo.basis.orthonormalized()).scaled_local(Vector3(ARM_THIN, 1, ARM_THIN)), E))
	if b_fo >= 0:
		var t := r_fo.origin.distance_to(r_lo.origin) / maxf(fore_len, 0.001)
		var mid := lerpf(ARM_THIN, 1.0, 0.5)
		sk.set_bone_global_pose(b_fo, Transform3D((Basis(q2) * r_fo.basis.orthonormalized()).scaled_local(Vector3(mid, 1, mid)), E.lerp(hand, t)))
	var b_h := sk.find_bone("hand")
	if b_h >= 0:
		var rh := sk.get_bone_global_rest(b_h)
		if n.get_meta("fist", false):
			# Art's closed fist is drawn instead: fold the arm's own hand away inside it.
			rh = Transform3D(rh.basis.scaled(Vector3.ONE * 0.02), rh.origin)
		sk.set_bone_global_pose(b_h, rh)


# --- What's in hand ------------------------------------------------------------------

## A hand pivot: the fist at `pos`, the thumb pointing along `haft`, the forearm back toward `shoulder`,
## turned `roll` degrees about the haft.
## With `fore_first` the forearm points exactly at the shoulder and the thumb direction gives way instead.
static func aim(pos: Vector3, haft: Vector3, shoulder: Vector3, roll := 0.0, fore_first := false) -> Transform3D:
	var y := haft.normalized()
	var to := shoulder - pos
	var z := to - y * to.dot(y)
	if fore_first:
		z = to.normalized()
		y = (haft - z * haft.dot(z)).normalized()
	if z.length() < 0.01:
		z = Vector3.BACK
	z = z.normalized()
	var x := y.cross(z).normalized()
	var b := Basis(x, y, x.cross(y).normalized())
	if roll != 0.0:
		# Turning the wrist: about the forearm when it leads, otherwise about the haft.
		b = Basis(b.z if fore_first else y, deg_to_rad(roll)) * b
	return Transform3D(b, pos)


static var tune := {}            # pose overrides for the preview tool: "rest:<id>" -> [pos, haft, roll, fore_first]

func _pose_of(table: Dictionary, id: String) -> Transform3D:
	var key := id
	var tk := ("rest:" if table == REST else "block:") + id
	if tune.has(tk):
		var q: Array = tune[tk]
		return aim(q[0], q[1], SHOULDER_R, float(q[2]), q.size() > 3 and bool(q[3]))
	if not table.has(key):
		key = "_haft" if id in HAFT else "_small"
	if not table.has(key):
		return Transform3D.IDENTITY
	var p: Array = table[key]
	# The forearm leads (points straight at the shoulder) for everything but the pike, so the wrist stays
	# straight and the item tilts instead (Joe: broken wrists).
	return aim(p[0], p[1], _shoulder(false), float(p[2]), not key in SPEARS and key != "torch")


static func conj(t: Transform3D) -> Transform3D:
	return Transform3D(MX * t.basis * MX, MX * t.origin)


func set_item(id: String) -> void:
	if id == _id:
		return
	_id = id
	_thrust_t = -1.0
	sw.t = -1.0
	lsw.t = -1.0
	_charge = -1.0
	_throw_t = -1.0
	if _held:
		_held.queue_free()
		_held = null
	var it := Items.get_item(id)
	var wear: bool = not it.is_empty() and it.get("type") == "wear"
	if wear:
		id = ""
	_rest = _pose_of(REST, id)
	_vm.transform = _rest
	if id == "":
		_pose("grip_haft", _hand_anim)
		return
	var model := _fitted(String(it.model), float(it.hold))
	if id in HAFT:
		_pose("grip_haft", _hand_anim)
		var xf := _haft_transform(model, float(GRIP_AT.get(id, 0.3)), id in THIN_HEAD)
		if id in REVERSE:
			xf = Transform3D(Basis(Vector3.RIGHT, PI), Vector3.ZERO) * xf
		model.transform = xf
	elif id == "hammerstone":
		# Gripped in a closed fist, the stone through the curl of the fingers (Joe: not on an open palm).
		_pose("grip_haft", _hand_anim)
		var ab := _aabb(model)
		model.position = Vector3(-0.012, 0.0, -0.02) - ab.get_center()
	else:
		_pose("grip_stone", _hand_anim)
		# Small things sit in the palm, the fingers wrapped round them: centred a little toward the palm
		# side (-X in pivot space) and ahead of the fist.
		var aabb := _aabb(model)
		var r := maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z)) * 0.5
		model.position = Vector3(-r * 0.35, r * 0.15, -r * 0.25) - aabb.get_center()
		if id == "gourd_carrier":
			model.rotation_degrees = Vector3(-15, 0, 0)
	_held = Node3D.new()
	_held.add_child(model)
	if id == "torch":
		var f := Fire.make(0.14, 12.0)
		f.name = "TorchFire"
		_torch_fire = f
		f.position = Vector3(0, float(it.hold) * (1.0 - float(GRIP_AT.get(id, 0.3))) - 0.04, 0)
		_held.add_child(f)
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_vm.add_child(_held)


func _pose(anim: String, ap: AnimationPlayer) -> void:
	if not ap or not ap.has_animation(anim):
		return
	if ap.get_meta("pose", "") == anim:
		return
	ap.set_meta("pose", anim)
	ap.active = false
	var root := ap.get_node_or_null(ap.root_node)
	if not root:
		return
	var sks := root.find_children("*", "Skeleton3D", true, false)
	if sks.is_empty():
		return
	var sk: Skeleton3D = sks[0]
	var a := ap.get_animation(anim)
	for t in a.get_track_count():
		if a.track_get_type(t) != Animation.TYPE_ROTATION_3D or a.track_get_key_count(t) == 0:
			continue
		var bn := String(a.track_get_path(t)).get_slice(":", 1)
		var bi := sk.find_bone(bn)
		if bi < 0:
			continue
		var q: Quaternion = a.track_get_key_value(t, a.track_get_key_count(t) - 1)
		var finger := bn.begins_with("index") or bn.begins_with("middle") or bn.begins_with("ring") or bn.begins_with("pinky") or bn.begins_with("thumb")
		if finger and anim != "open":
			# Close the fingers further than the pose: scale the turn away from rest.
			var rest_q := sk.get_bone_rest(bi).basis.get_rotation_quaternion()
			var d := rest_q.inverse() * q
			var ang := d.get_angle()
			if ang > 0.001:
				d = Quaternion(d.get_axis().normalized(), ang * (CURL if not bn.begins_with("thumb") else 1.0))
			q = rest_q * d
		sk.set_bone_pose_rotation(bi, q)


func toggle_torch_hand() -> void:
	torch_left = not torch_left
	var keep := _id
	_id = "?"
	set_item(keep)


## Lines a long item up with the pivot's +Y (head up the haft), gripped `at` of its length from the butt.
func _haft_transform(model: Node3D, at: float, thin_head: bool) -> Transform3D:
	var aabb := _aabb(model)
	var axis := 0
	if aabb.size.y > aabb.size[axis]:
		axis = 1
	if aabb.size.z > aabb.size[axis]:
		axis = 2
	var thick := _thick_end(model, axis, aabb)
	var head_sign := -thick if thin_head else thick
	var long_dir := Vector3.ZERO
	long_dir[axis] = 1.0
	var b := Basis(Quaternion(long_dir * head_sign, Vector3.UP))
	var length := aabb.size[axis]
	var grip_pt := aabb.get_center() - long_dir * head_sign * length * (0.5 - at)
	return Transform3D(b, -(b * grip_pt))


func _thick_end(model: Node3D, axis: int, aabb: AABB) -> float:
	var lo := aabb.position[axis]
	var hi := lo + aabb.size[axis]
	var spread_lo := 0.0
	var spread_hi := 0.0
	var c := aabb.get_center()
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var xf := _local_xf(model, m)
		for si in m.mesh.get_surface_count():
			var verts: PackedVector3Array = m.mesh.surface_get_arrays(si)[Mesh.ARRAY_VERTEX]
			for vi in range(0, verts.size(), 5):
				var v := xf * verts[vi]
				var t := (v[axis] - lo) / maxf(hi - lo, 0.001)
				var r := Vector2(v[(axis + 1) % 3] - c[(axis + 1) % 3], v[(axis + 2) % 3] - c[(axis + 2) % 3]).length()
				if t < 0.15:
					spread_lo = maxf(spread_lo, r)
				elif t > 0.85:
					spread_hi = maxf(spread_hi, r)
	return 1.0 if spread_hi >= spread_lo else -1.0


func _local_xf(root: Node3D, n: Node) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = n
	while cur and cur != root:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf


## The model scaled so its longest side is `size` metres, centred on its middle.
func _fitted(path: String, size: float) -> Node3D:
	var inst: Node3D = (load(path) as PackedScene).instantiate()
	var holder := Node3D.new()
	holder.add_child(inst)
	var aabb := _aabb(inst)
	var longest := maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z))
	var s := size / maxf(longest, 0.001)
	inst.scale = Vector3.ONE * s
	inst.position = -aabb.get_center() * s
	return holder


func _aabb(n: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var a := _local_xf(n, mi) * (mi as MeshInstance3D).get_aabb()
		out = a if first else out.merge(a)
		first = false
	return out


# --- Moves -----------------------------------------------------------------------------
# A key: [seconds, HAND position, HEAD position, part], camera space (x right, y up, -z ahead), right-hand
# space. Each frame the pivot is aimed from hand to head, its back (+Z) toward the shoulder. Driftwright's
# system (v027). Left-hand moves are the same keys drawn mirrored.
const W_ := "wind"
const S_ := "strike"
const F_ := "follow"
const MOVES := {
	# The hammerstone in the fist: lift it high beside your head, then smash it down in front of you.
	"stone": [
		[[0.24, Vector3(0.24, 0.08, -0.5), Vector3(0.26, 0.4, -0.58), W_], [0.1, Vector3(0.06, -0.3, -0.62), Vector3(0.04, -0.5, -0.85), S_], [0.1, Vector3(0.05, -0.42, -0.6), Vector3(0.03, -0.65, -0.75), F_]],
		[[0.2, Vector3(0.34, 0.0, -0.48), Vector3(0.6, 0.22, -0.5), W_], [0.1, Vector3(0.0, -0.22, -0.62), Vector3(-0.3, -0.35, -0.8), S_], [0.1, Vector3(-0.14, -0.34, -0.55), Vector3(-0.45, -0.5, -0.6), F_]],
		[[0.26, Vector3(0.2, 0.14, -0.5), Vector3(0.2, 0.48, -0.6), W_], [0.1, Vector3(0.05, -0.32, -0.66), Vector3(0.02, -0.55, -0.9), S_], [0.12, Vector3(0.05, -0.4, -0.66), Vector3(0.02, -0.65, -0.85), F_]],
	],
	# The hafted hammerstone: a hammer. Elbow bent, the head swung round wide from your right side.
	"hammer": [
		[[0.24, Vector3(0.42, -0.06, -0.3), Vector3(0.95, 0.2, -0.05), W_], [0.11, Vector3(0.06, -0.24, -0.62), Vector3(-0.45, -0.05, -1.05), S_], [0.11, Vector3(-0.22, -0.36, -0.5), Vector3(-0.95, -0.3, -0.55), F_]],
		[[0.26, Vector3(0.22, 0.1, -0.4), Vector3(0.3, 0.9, -0.55), W_], [0.11, Vector3(0.08, -0.16, -0.58), Vector3(-0.02, -0.5, -1.3), S_], [0.12, Vector3(0.06, -0.34, -0.55), Vector3(-0.04, -0.85, -1.05), F_]],
		[[0.24, Vector3(0.42, -0.06, -0.3), Vector3(0.95, 0.2, -0.05), W_], [0.11, Vector3(0.06, -0.24, -0.62), Vector3(-0.45, -0.05, -1.05), S_], [0.11, Vector3(-0.22, -0.36, -0.5), Vector3(-0.95, -0.3, -0.55), F_]],
	],
	# Torches, sticks, saplings: quick cuts (Driftwright's sword set).
	"sword": [
		[[0.09, Vector3(0.32, -0.12, -0.62), Vector3(0.55, 0.42, -1.07), W_], [0.07, Vector3(0.05, -0.3, -0.6), Vector3(-0.42, 0.0, -0.9), S_], [0.07, Vector3(-0.15, -0.4, -0.55), Vector3(-0.75, -0.35, -0.75), F_]],
		[[0.09, Vector3(-0.12, -0.1, -0.62), Vector3(-0.5, 0.42, -1.07), W_], [0.07, Vector3(0.12, -0.3, -0.6), Vector3(0.55, 0.0, -0.9), S_], [0.07, Vector3(0.32, -0.4, -0.55), Vector3(0.85, -0.3, -0.75), F_]],
		[[0.1, Vector3(0.3, -0.3, -0.62), Vector3(0.2, -0.2, -1.34), W_], [0.06, Vector3(0.12, -0.22, -0.72), Vector3(-0.02, -0.1, -1.5), S_], [0.05, Vector3(0.12, -0.22, -0.78), Vector3(-0.02, -0.1, -1.55), F_]],
	],
	# The digging stick, held point down: lift, then drive the point into the ground ahead, lever it back.
	# (Keys give the hand and the BUTT end here, so the point is driven down.)
	"dig": [
		[[0.18, Vector3(0.2, 0.02, -0.36), Vector3(0.24, 0.45, -0.1), W_], [0.1, Vector3(0.12, -0.3, -0.62), Vector3(0.16, 0.05, -0.5), S_], [0.16, Vector3(0.14, -0.26, -0.56), Vector3(0.22, 0.08, -0.38), F_]],
	],
	# Bare fists: a straight jab (either hand; the left is drawn mirrored) and a hook.
	"fist": [
		[[0.06, Vector3(0.17, -0.18, -0.34), Vector3(0.05, 0.12, -0.42), W_], [0.06, Vector3(0.08, -0.1, -0.74), Vector3(-0.05, 0.2, -0.8), S_], [0.05, Vector3(0.08, -0.1, -0.76), Vector3(-0.05, 0.2, -0.82), F_]],
		[[0.07, Vector3(0.28, -0.16, -0.32), Vector3(0.3, 0.14, -0.36), W_], [0.07, Vector3(0.02, -0.12, -0.66), Vector3(-0.2, 0.12, -0.68), S_], [0.06, Vector3(-0.08, -0.16, -0.6), Vector3(-0.32, 0.06, -0.56), F_]],
	],
}
const RECOVER := {"stone": 0.26, "hammer": 0.3, "sword": 0.16, "dig": 0.3, "fist": 0.14}
const COST := {"stone": 9.0, "hammer": 11.0, "sword": 6.0, "dig": 5.0, "fist": 4.0, "spear": 8.0, "spear_power": 18.0, "throw": 8.0}


## One hand's swing in progress.
class Swing:
	var keys: Array = []
	var t := -1.0

var sw := Swing.new()           # the right hand (and anything held)
var lsw := Swing.new()          # the left fist
var sw_keys: Array:
	get: return sw.keys
var sw_t: float:
	get: return sw.t
var _combo := 0
var _cd := 0.0
var _thrust_t := -1.0
var _thrust_power := false
var _charge := -1.0
var _throw_t := -1.0
var _drink_t := -1.0
var _left_last := false          # the last punch was the left hand's
signal thrown(power: float)      # the throwing spear left the hand (0..1 charge)


func move_kind(id: String) -> String:
	match id:
		"": return "fist"
		"wooden_spear": return "spear"
		"throwing_spear": return "throw"
		"hammerstone": return "stone"
		"hafted_hammerstone": return "hammer"
		"digging_stick": return "dig"
	if id in HAFT:
		return "sword"
	var it := Items.get_item(id)
	return "fist" if it.is_empty() or it.get("type") == "wear" else ""


func busy() -> bool:
	return _cd > 0.0 or sw.t >= 0.0 or lsw.t >= 0.0 or _thrust_t >= 0.0 or _drink_t >= 0.0 or _throw_t >= 0.0


## True while the last punch thrown was the left fist's (for the hit check).
func last_punch_left() -> bool:
	return _left_last


## Left mouse pressed. Spears start charging (a held click is a power thrust or a longer throw); everything
## else swings.
func press() -> String:
	var kind := move_kind(_id if _id != "?" else "")
	if kind == "" or busy() or blocking:
		return ""
	if kind == "spear" or kind == "throw":
		_charge = 0.0
		return ""
	if not GS.spend_stamina(float(COST.get(kind, 6.0))):
		GS.say("Too tired", Color(1, 0.6, 0.4))
		return ""
	var hit := 0.0
	if kind == "fist":
		# Alternate: right jab, left jab, right hook, left hook.
		var left := _combo % 2 == 1
		var step := (_combo / 2) % 2
		_left_last = left
		hit = _swing(lsw if left else sw, kind, step, left)
		_combo = (_combo + 1) % 4
	else:
		hit = _swing(sw, kind, _combo, false)
		_combo = (_combo + 1) % 3
	_cd = hit + float(RECOVER.get(kind, 0.2)) + 0.05
	return kind


## Left mouse released: thrust the pike, or throw the throwing spear.
func release() -> String:
	if _charge < 0.0:
		return ""
	var kind := move_kind(_id if _id != "?" else "")
	var held := _charge
	_charge = -1.0
	if kind == "throw":
		if not GS.spend_stamina(float(COST["throw"])):
			GS.say("Too tired", Color(1, 0.6, 0.4))
			return ""
		_throw_t = 0.0
		_throw_power = clampf(held / 1.2, 0.0, 1.0)
		_thrown_sent = false
		_cd = 0.6
		return "throw"
	var power := held > 0.35
	if not GS.spend_stamina(float(COST["spear_power" if power else "spear"])):
		GS.say("Too tired", Color(1, 0.6, 0.4))
		return ""
	_thrust_power = power
	_thrust_t = 0.0
	_cd = 0.85 if power else 0.55
	return "spear"


## How far into a charge (0..1) the held click is, for the HUD.
func charge() -> float:
	if _charge < 0.0:
		return -1.0
	return clampf(_charge / (1.2 if move_kind(_id) == "throw" else 0.35), 0.0, 1.0)


## The throwing spear's close-up jab (rev 3: an animal under the crosshair within 1.6 m): a short thrust,
## 5 stamina, 0.5 s. Not a weapon to fight with.
func jab() -> bool:
	if busy() or blocking or not GS.spend_stamina(5.0):
		return false
	_thrust_power = false
	_thrust_t = 0.0
	_cd = 0.5
	return true


func cancel_charge() -> void:
	_charge = -1.0


func drink() -> void:
	if busy():
		return
	_drink_t = 0.0


func _swing(s: Swing, kind: String, step: int, left: bool) -> float:
	var moves: Array = MOVES[kind]
	var keys: Array = moves[step % moves.size()]
	var L := 0.6
	var rest := _rest if not left else _pose_of(REST, "")
	var cur := rest if s.t < 0.0 else rest
	s.keys = [[0.0, cur.origin, cur.origin + cur.basis.y.normalized() * L, "rest"]]
	var acc := 0.0
	var t_hit := 0.0
	var side := 0.0
	for k in keys:
		acc += float(k[0])
		s.keys.append([acc, k[1], k[2], k[3]])
		if k[3] == S_:
			t_hit = acc
			side = signf((k[2] as Vector3).x - (keys[0][2] as Vector3).x)
	s.keys.append([acc + float(RECOVER.get(kind, 0.2)), rest.origin, rest.origin + rest.basis.y.normalized() * L, "rec"])
	s.t = 0.0
	var mirrored := left != (_id == "torch" and torch_left)
	var lean := create_tween()
	lean.tween_interval(maxf(0.0, t_hit - 0.06))
	lean.tween_property(camera, "rotation:z", -side * (0.05 if kind in ["stone", "hammer"] else 0.03) * (-1.0 if mirrored else 1.0), 0.08)
	lean.tween_property(camera, "rotation:z", 0.0, 0.22).set_trans(Tween.TRANS_SINE)
	return t_hit


func tick(delta: float) -> void:
	if not _vm:
		return
	if is_instance_valid(_torch_fire):
		_torch_fire.visible = bool(GS.active_slot().get("lit", false))
	var on := not GS.ui_open and not player.flying and not player.third_person
	_vm.visible = on
	_cd = maxf(0.0, _cd - delta)
	if _charge >= 0.0:
		_charge += delta
	_block_k = move_toward(_block_k, 1.0 if blocking else 0.0, delta * 7.0)
	var t := _tick_moves(delta)
	var id := _id if _id != "?" else ""
	var it := Items.get_item(id)
	if not it.is_empty() and it.get("type") == "wear":
		id = ""
	var torch_l := id == "torch" and torch_left
	# The right-hand pivot (or, with the torch in the left hand, the left-hand pivot) carries the item.
	_vm.transform = conj(t) if torch_l else t
	if _hand:
		_hand.visible = on
	if _left:
		_left.visible = false
	if torch_l:
		if _left:
			_left.visible = on
			_left.transform = _vm.transform * _left_local
		if _hand:
			_hand.transform = _idle_fist(delta) * _right_local
			_pose("grip_haft", _hand_anim)
	else:
		if _hand:
			_hand.transform = t * _right_local
		_place_left(on, id, t, delta)
	_place_fists(on, id, torch_l)
	if _arm_r.is_empty():
		# Upper arms always trail off-screen (Joe: the pike's arms crossed in an X with big upper arms in view).
		_bend_arm(_hand, _shoulder(false))
		_bend_arm(_left, _shoulder(true))
	else:
		_pose_arm(_arm_r, _hand, on)
		_pose_arm(_arm_l, _left, on and _left != null and _left.visible)


## The right fist when the torch has gone to the left hand: down by your side, out of the way.
func _idle_fist(_delta: float) -> Transform3D:
	return aim(Vector3(0.26, -0.36, -0.36), Vector3(-0.3, 0.9, -0.3), SHOULDER_R, 15.0)


## Where the right pivot is this frame (right-hand space).
func _tick_moves(delta: float) -> Transform3D:
	if _drink_t >= 0.0:
		_drink_t += delta
		var u := _drink_t / 1.4
		if u >= 1.0:
			_drink_t = -1.0
			return _rest
		# Up to the mouth, tipped back so it pours, held a moment, then down.
		var k := smoothstep(0.0, 0.3, u) * (1.0 - smoothstep(0.75, 1.0, u))
		var mouth := aim(Vector3(0.04, -0.1, -0.2), Vector3(0.15, 0.35, 0.9), SHOULDER_R, -10.0)
		return _rest.interpolate_with(mouth, k)
	if _throw_t >= 0.0:
		return _tick_throw(delta)
	if _thrust_t >= 0.0:
		return _tick_thrust(delta)
	if _charge >= 0.0:
		if move_kind(_id) == "throw":
			# Drawn back over the shoulder, further the longer it's held.
			var k := clampf(_charge / 0.25, 0.0, 1.0)
			var kk := clampf(_charge / 1.2, 0.0, 1.0)
			var back := aim(Vector3(0.3, 0.02 + 0.04 * kk, 0.0 + 0.08 * kk), Vector3(-0.1, 0.2, -1.0), SHOULDER_R, -80.0)
			return _rest.interpolate_with(back, k)
		# Drawing the pike back for a power thrust.
		var k2 := clampf(_charge / 0.35, 0.0, 1.0)
		return Transform3D(_rest.basis, _rest.origin - _rest.basis.y.normalized() * 0.16 * k2 + Vector3(0, 0.02 * k2, 0))
	if sw.t >= 0.0:
		return _tick_swing(sw, delta, _rest)
	var bt := _pose_of(BLOCK, _id if _id != "?" else "")
	var sway := Vector3(0, sin(Time.get_ticks_msec() * 0.008) * 0.006, 0) * clampf(Vector2(player.velocity.x, player.velocity.z).length() / 3.0, 0.0, 1.0)
	var rest := Transform3D(_rest.basis, _rest.origin + sway)
	if bt == Transform3D.IDENTITY or _id in ["digging_stick", "throwing_spear"]:
		return rest
	return rest.interpolate_with(bt, _block_k)


var _throw_power := 0.0
var _thrown_sent := false

## Overhand throw: whip forward, let go at 0.12 s (the item vanishes from the hand), follow through, then a
## fresh spear comes up from the bundle.
func _tick_throw(delta: float) -> Transform3D:
	_throw_t += delta
	var t := _throw_t
	var back := aim(Vector3(0.3, 0.06, 0.08), Vector3(-0.1, 0.2, -1.0), SHOULDER_R, -80.0)
	var fwd := aim(Vector3(0.1, -0.02, -0.62), Vector3(-0.1, -0.1, -1.0), SHOULDER_R, -80.0)
	var low := aim(Vector3(-0.02, -0.36, -0.5), Vector3(-0.3, -0.5, -0.8), SHOULDER_R, -60.0)
	if t >= 0.12 and not _thrown_sent:
		_thrown_sent = true
		if _held:
			_held.visible = false
		_pose("open", _hand_anim)
		thrown.emit(_throw_power)
	if t < 0.12:
		var u := t / 0.12
		return back.interpolate_with(fwd, u * u)
	if t < 0.3:
		return fwd.interpolate_with(low, sin((t - 0.12) / 0.18 * PI * 0.5))
	if t < 0.6:
		return low.interpolate_with(_rest, (1.0 - cos((t - 0.3) / 0.3 * PI)) * 0.5)
	_throw_t = -1.0
	if _held:
		_held.visible = GS.active_slot().get("id", "") == "throwing_spear"
	_pose("grip_haft", _hand_anim)
	return _rest


func can_block() -> bool:
	var id := _id if _id != "?" else ""
	return id in ["", "torch", "hafted_hammerstone", "wooden_spear"] or move_kind(id) == "fist"


func _tick_swing(s: Swing, delta: float, rest: Transform3D) -> Transform3D:
	s.t += delta
	var last: Array = s.keys[s.keys.size() - 1]
	if s.t >= float(last[0]):
		s.t = -1.0
		return rest
	var i := 1
	while i < s.keys.size() - 1 and s.t > float(s.keys[i][0]):
		i += 1
	var a: Array = s.keys[i - 1]
	var b: Array = s.keys[i]
	var u := clampf((s.t - float(a[0])) / maxf(0.001, float(b[0]) - float(a[0])), 0.0, 1.0)
	var part: String = b[3]
	var e := u * u * u if part == S_ else (sin(u * PI * 0.5) if part != "rec" else (1.0 - cos(u * PI)) * 0.5)
	var hand: Vector3 = (a[1] as Vector3).lerp(b[1], e)
	var bow: Vector3 = ((a[2] as Vector3) + (b[2] as Vector3)) * 0.5 + Vector3(0, 0, -0.3)
	var head: Vector3 = (a[2] as Vector3).lerp(bow, e).lerp(bow.lerp(b[2], e), e)
	if part == "rec":
		head = (a[2] as Vector3).lerp(b[2], e)
	var y := (head - hand).normalized()
	# Swings aim the forearm at a point well below the view, so it never swings back across the camera.
	var arm := Vector3(0.38, -0.95, 0.05) - hand
	var z := arm - y * arm.dot(y)
	if z.length() < 0.01:
		z = Vector3.BACK
	z = z.normalized()
	var x := y.cross(z).normalized()
	z = x.cross(y).normalized()
	var out := Transform3D(Basis(x, y, z), hand)
	if part == "rec":
		# Settle into the rest pose's exact turn as it arrives.
		out = Transform3D(out.basis.slerp(rest.basis, e), hand)
	return out


## The pike: draw back, drive it straight along the shaft, hold, recover. A power thrust lunges further.
func _tick_thrust(delta: float) -> Transform3D:
	_thrust_t += delta
	var t := _thrust_t
	var reach := 0.85 if _thrust_power else 0.6
	var d := 0.0
	if _thrust_power:
		if t < 0.1:
			d = lerpf(-0.16, reach, pow(t / 0.1, 3.0))
		elif t < 0.22:
			d = reach
		elif t < 0.6:
			d = lerpf(reach, 0.0, (1.0 - cos((t - 0.22) / 0.38 * PI)) * 0.5)
		else:
			_thrust_t = -1.0
			return _rest
	else:
		if t < 0.12:
			d = -0.12 * sin(t / 0.12 * PI * 0.5)
		elif t < 0.22:
			d = lerpf(-0.12, reach, pow((t - 0.12) / 0.1, 3.0))
		elif t < 0.3:
			d = reach
		elif t < 0.55:
			d = lerpf(reach, 0.0, (1.0 - cos((t - 0.3) / 0.25 * PI)) * 0.5)
		else:
			_thrust_t = -1.0
			return _rest
	if _thrust_power and t < 0.12 and t + delta >= 0.0 and _thrust_t - delta <= 0.0:
		var tw := create_tween()
		tw.tween_property(camera, "position:z", -0.08, 0.08)
		tw.tween_property(camera, "position:z", 0.0, 0.3)
	return Transform3D(_rest.basis, _rest.origin + _rest.basis.y.normalized() * d + Vector3(0, -0.03 * absf(d), 0))


# --- Art's closed fists (373b522) --------------------------------------------------------------
# fp_fist_haft_* and fp_fist_stone_*: static fists, the grip point at the origin, the shaft along the thumb axis
# (the json gives it; it's a few degrees off the hand's -Z, corrected here). Drawn over art's arm, whose own hand is
# folded away, for everything gripped: hafts, the pike's two hands, bare fists, the hammerstone.
var _fists := {}                 # "haft_right" etc. -> Node3D
var _fist_local := {}            # same keys -> model -> pivot transform


func _fist(kind: String, side: String) -> Node3D:
	var key := kind + "_" + side
	if _fists.has(key):
		return _fists[key]
	var path := "res://assets/models/viewmodel/fp_fist_%s.glb" % key
	if not ResourceLoader.exists(path):
		_fists[key] = null
		return null
	var n := _load_hand(path, _skin_tint_for(ARM_R) if ResourceLoader.exists(ARM_R) else Color(1, 1, 1))
	camera.add_child(n)
	n.visible = false
	_fists[key] = n
	# The shaft axis from art's json, in the right hand's own space (the left is its mirror in Z).
	var axis := Vector3(0.149, 0.039, -0.988)
	var jp := "res://assets/models/viewmodel/fp_fist_%s_right.json" % kind
	if FileAccess.file_exists(jp):
		var d = JSON.parse_string(FileAccess.get_file_as_string(jp))
		if typeof(d) == TYPE_DICTIONARY and d.has("shaft_axis_godot"):
			var a: Array = d.shaft_axis_godot
			axis = Vector3(a[0], a[1], a[2]).normalized()
	var fix := Basis(Quaternion(axis, Vector3(0, 0, -1)))
	var rl := Transform3D(HAND_BASIS.scaled(Vector3.ONE * HAND_SCALE) * fix, Vector3.ZERO)
	_fist_local[key] = rl if side == "right" else Transform3D(MX, Vector3.ZERO) * rl * Transform3D(MZ, Vector3.ZERO)
	return n


func _place_fists(on: bool, id: String, torch_l: bool) -> void:
	var r_kind := ""
	if torch_l or id == "" or id in HAFT:
		r_kind = "haft"
	elif id == "hammerstone":
		r_kind = "stone"
	var l_kind := "haft" if _left and _left.visible else ""
	for key in _fists:
		if _fists[key]:
			(_fists[key] as Node3D).visible = false
	for side in ["right", "left"]:
		var kind := r_kind if side == "right" else l_kind
		var arm: Node3D = _hand if side == "right" else _left
		if not arm:
			continue
		var f := _fist(kind, side) if kind != "" and on else null
		arm.set_meta("fist", f != null)
		if f == null:
			continue
		var local: Transform3D = _right_local if side == "right" else _left_local
		var pivot := arm.transform * local.affine_inverse()
		f.transform = pivot * (_fist_local[kind + "_" + side] as Transform3D)
		f.visible = true


# --- The left hand ------------------------------------------------------------------------

func _place_left(on: bool, id: String, t: Transform3D, delta: float) -> void:
	if not _left:
		return
	var bare := move_kind(id) == "fist"
	var pike := id == "wooden_spear"
	if pike:
		# Up the shaft from the right hand, wrapped round it from below, thumb toward the point.
		var at := t.origin + t.basis.y.normalized() * SPEAR_LEFT
		var lp := aim(at, t.basis.y, _shoulder(true), PIKE_LEFT_ROLL)
		_left.visible = on
		_left.transform = lp * _left_local
		_pose("grip_haft", _left_anim)
		return
	if not bare:
		return
	# The other fist: its own rest, swing and block, drawn as the mirror of a right-hand pose.
	var rest := _pose_of(REST, "")
	var lt := rest
	if lsw.t >= 0.0:
		lt = _tick_swing(lsw, delta, rest)
	else:
		var bt := _pose_of(BLOCK, "")
		var sway := Vector3(0, sin(Time.get_ticks_msec() * 0.008 + 1.6) * 0.006, 0) * clampf(Vector2(player.velocity.x, player.velocity.z).length() / 3.0, 0.0, 1.0)
		lt = Transform3D(rest.basis, rest.origin + sway).interpolate_with(bt, _block_k)
	_left.visible = on
	_left.transform = conj(lt) * _left_local
	_pose("grip_haft", _left_anim)
