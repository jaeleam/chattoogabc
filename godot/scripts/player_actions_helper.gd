class_name PlayerActionsHelper
extends RefCounted
## Small shared helpers for models.


## Bounding box of every mesh under n, in n's own space.
static func aabb_of(n: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi in n.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var xf := Transform3D.IDENTITY
		var cur: Node = m
		while cur and cur != n:
			if cur is Node3D:
				xf = (cur as Node3D).transform * xf
			cur = cur.get_parent()
		var a := xf * m.get_aabb()
		out = a if first else out.merge(a)
		first = false
	return out


## A scene instanced and scaled so its longest side (or its height, with by_height) is `size` metres,
## centred on x/z and standing on y = 0.
static func fit(scene: PackedScene, size: float, by_height := false) -> Node3D:
	var inst: Node3D = scene.instantiate()
	var holder := Node3D.new()
	holder.add_child(inst)
	var aabb := aabb_of(inst)
	var ref := aabb.size.y if by_height else maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z))
	var s := size / maxf(ref, 0.001)
	inst.scale = Vector3.ONE * s
	var c := aabb.get_center() * s
	inst.position = Vector3(-c.x, -aabb.position.y * s, -c.z)
	return holder
