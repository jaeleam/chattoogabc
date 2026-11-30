class_name QuadGait
extends Node
## Route B pilot (manager brief, Nov 30): code-driven walking for a four-legged animal. The body is moved
## by the animal code; this places each hoof on the ground and steps the legs on their own:
##   * every hoof has a home spot under its hip; when the body has carried the home spot far enough from
##     where the hoof is planted, the hoof lifts and swings to just ahead of home, on the ground there
##   * diagonal pairs step together (left hind with right fore), the other pair waits: a walk/trot
##   * each leg is bent to reach its hoof by CCD inverse kinematics on its three joints
##   * the body bobs with the steps and pitches with the slope under its feet
## Built for the Tripo quadruped rig (the whitetail doe): legs found by bone name.

const LEGS := {    # name: [joints from the hip down..., hoof]
	"lh": ["tripo__0_Left_Limb_0", "tripo__0_Left_Limb_1", "tripo__0_Left_Limb_2", "tripo__0_Left_Limb_3"],
	"rh": ["tripo__1_Right_Limb_0", "tripo__1_Right_Limb_1", "tripo__1_Right_Limb_2", "tripo__1_Right_Limb_3"],
	"lf": ["tripo__0_Right_Limb_5", "tripo__0_Right_Limb_6", "tripo__0_Right_Limb_7", "tripo__0_Right_Limb_8"],
	"rf": ["bone_29", "bone_30", "bone_31", "bone_32"],
}
const PAIR := {"lh": 0, "rf": 0, "rh": 1, "lf": 1}
const STEP_TIME := 0.32
const LIFT := 0.12              # how high a hoof lifts mid-step, in metres

var body: Node3D               # the animal holder the animal code moves
var model: Node3D              # the scaled, turned model under it
var sk: Skeleton3D
var ground: Callable           # func(x, z) -> float
var _legs := {}                # name -> {ids, rest_rot, hoof_home (skeleton space), planted (world), from, to, t}
var _last := Vector3.INF
var _vel := Vector3.ZERO
var _bob := 0.0


func setup(b: Node3D, m: Node3D, ground_fn: Callable) -> bool:
	body = b
	model = m
	ground = ground_fn
	var sks := m.find_children("*", "Skeleton3D", true, false)
	if sks.is_empty():
		return false
	sk = sks[0]
	for nm in LEGS:
		var ids := []
		for bn in LEGS[nm]:
			var i := sk.find_bone(bn)
			if i < 0:
				return false
			ids.append(i)
		var rest := []
		for i in ids:
			rest.append(sk.get_bone_pose_rotation(i))
		_legs[nm] = {"ids": ids, "rest": rest, "home": sk.get_bone_global_rest(ids[-1]).origin,
			"planted": Vector3.INF, "from": Vector3.ZERO, "to": Vector3.ZERO, "t": -1.0}
	return true


func _physics_process(delta: float) -> void:
	if not sk or not is_instance_valid(body):
		return
	var p := body.global_position
	if _last != Vector3.INF and delta > 0.0:
		_vel = _vel.lerp((p - _last) / delta, clampf(delta * 8.0, 0.0, 1.0))
	_last = p
	var speed := Vector2(_vel.x, _vel.z).length()
	var skx := sk.global_transform
	var stride := clampf(0.18 + speed * 0.22, 0.2, 1.0)
	var stepping := [0, 0]
	for nm in _legs:
		if float(_legs[nm].t) >= 0.0:
			stepping[PAIR[nm]] += 1
	var feet_y := 0.0
	for nm in _legs:
		var L: Dictionary = _legs[nm]
		var home: Vector3 = skx * (L.home as Vector3)
		home.y = ground.call(home.x, home.z)
		if L.planted == Vector3.INF:
			L.planted = home
		if float(L.t) >= 0.0:
			L.t = float(L.t) + delta / STEP_TIME
			if float(L.t) >= 1.0:
				L.t = -1.0
				L.planted = L.to
		elif stepping[1 - PAIR[nm]] == 0 and (L.planted as Vector3).distance_to(home) > stride * 0.5:
			# Step: to just ahead of home, in the direction of travel, on the ground there.
			var ahead := home + Vector3(_vel.x, 0, _vel.z).normalized() * stride * 0.35 if speed > 0.05 else home
			ahead.y = ground.call(ahead.x, ahead.z)
			L.from = L.planted
			L.to = ahead
			L.t = 0.0
			stepping[PAIR[nm]] += 1
		var foot: Vector3 = L.planted
		if float(L.t) >= 0.0:
			var u := float(L.t)
			foot = (L.from as Vector3).lerp(L.to, u * u * (3.0 - 2.0 * u)) + Vector3(0, sin(u * PI) * LIFT * clampf(stride * 2.0, 0.5, 1.5), 0)
		L.foot = foot
		feet_y += (L.planted as Vector3).y
	# Body: sit on the average ground under the hooves, with a small bob as pairs swap.
	_bob = lerpf(_bob, 0.025 if (stepping[0] + stepping[1]) > 0 else 0.0, clampf(delta * 6.0, 0, 1))
	body.global_position.y = feet_y / 4.0 + _bob * sin(Time.get_ticks_msec() * 0.012)
	# Legs: start from the rest pose, then reach each hoof down to its foot point.
	for nm in _legs:
		var L: Dictionary = _legs[nm]
		var ids: Array = L.ids
		for k in ids.size():
			sk.set_bone_pose_rotation(ids[k], L.rest[k])
		_ccd(ids, sk.global_transform.affine_inverse() * (L.foot as Vector3))


## Cyclic coordinate descent: turn each joint, hoof-end first, to swing the hoof toward the target.
func _ccd(ids: Array, target: Vector3) -> void:
	var tip: int = ids[-1]
	for it in 6:
		for k in range(ids.size() - 2, -1, -1):
			var j: int = ids[k]
			var jg := sk.get_bone_global_pose(j)
			var end := sk.get_bone_global_pose(tip).origin
			var a := (end - jg.origin)
			var b := (target - jg.origin)
			if a.length() < 0.0001 or b.length() < 0.0001:
				continue
			var q := Quaternion(a.normalized(), b.normalized())
			# Limit how far one pass turns a joint, so the leg bends rather than spins.
			var ang := q.get_angle()
			if ang > 0.35:
				q = Quaternion(q.get_axis(), 0.35)
			var parent := sk.get_bone_parent(j)
			var pg := sk.get_bone_global_pose(parent).basis if parent >= 0 else Basis.IDENTITY
			var new_global := Basis(q) * jg.basis
			sk.set_bone_pose_rotation(j, (pg.inverse() * new_global).get_rotation_quaternion())
		if sk.get_bone_global_pose(tip).origin.distance_to(target) < 0.005:
			break
