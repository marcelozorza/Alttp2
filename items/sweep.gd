class_name Sweep
## Cone à frente do personagem, do sopro da ventarola e do lança-chamas. Diz
## quem está nele e à vista.

## Bloqueios baixos ou soltos que a visada pode atravessar antes de desistir.
const MAX_PASSES := 8

## Alcance e meia largura do cone junto ao personagem e no fim, em pixels.
var reach := 0.0
var near := 0.0
var far := 0.0
## Ligado, passa por cima das tochas, que são baixas.
var over_torches := false

var _cone := ConvexPolygonShape2D.new()


func _init(cone_reach: float, near_half_width: float, far_half_width: float) -> void:
	reach = cone_reach
	near = near_half_width
	far = far_half_width
	_cone.points = PackedVector2Array(
		[Vector2(0.0, -near), Vector2(reach, -far), Vector2(reach, far), Vector2(0.0, near)]
	)


## Meia largura do cone a tantos pixels da origem.
func half_width(along: float) -> float:
	return lerpf(near, far, along / reach)


## O que um jato de age ticks espalhou pelo cone, do mais longe para o mais
## perto: a distância, o desvio para o lado e o número de cada sopro. Sai um a
## cada every ticks, e o desvio segue a razão áurea, que não forma fileiras.
func spray(age: int, every: int, speed: float) -> PackedVector3Array:
	var puffs := PackedVector3Array()
	var newest := age / every
	for number: int in range(maxi(newest - int(reach / speed) / every, 0), newest + 1):
		var along := (age - number * every) * speed
		var side := fposmod(number * 0.618, 1.0) * 2.0 - 1.0
		puffs.append(Vector3(along, side * half_width(along), number))
	return puffs


## Diz se o ponto está no cone que sai de origin na direção dada.
func covers(origin: Vector2, direction: Vector2, point: Vector2) -> bool:
	var offset := point - origin
	var along := offset.dot(direction)
	if along <= 0.0 or along > reach:
		return false
	return absf(offset.dot(direction.orthogonal())) <= half_width(along)


## Corpos no cone que nada parado esconde, cada um uma vez.
func targets(player: Player, direction: Vector2) -> Array[Object]:
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = _cone
	query.transform = Transform2D(direction.angle(), player.global_position)
	query.collision_mask = Layers.SCENERY | Layers.ENEMY
	var excluded: Array[RID] = [player.get_rid()]
	query.exclude = excluded
	var found: Array[Object] = []
	for result: Dictionary in player.get_world_2d().direct_space_state.intersect_shape(query, 32):
		var target: Object = result["collider"]
		if not target in found and _in_sight(player, target as Node2D):
			found.append(target)
	return found


## Paredes e bloqueios seguram o sopro e o fogo. Corpos que se movem, não.
func _in_sight(player: Player, target: Node2D) -> bool:
	if not target:
		return false
	var excluded: Array[RID] = [player.get_rid()]
	var body := target as CollisionObject2D
	if body:
		excluded.append(body.get_rid())
	var space := player.get_world_2d().direct_space_state
	for _pass: int in MAX_PASSES:
		var query := PhysicsRayQueryParameters2D.create(
			player.global_position + Vector2(0.0, -1.0), _aim_point(target), Layers.SCENERY
		)
		query.exclude = excluded
		var hit := space.intersect_ray(query)
		if hit.is_empty():
			return true
		var blocker: Object = hit["collider"]
		if not (blocker is MomentumBody or (over_torches and blocker is TimedTorch)):
			return false
		excluded.append((blocker as CollisionObject2D).get_rid())
	return true


## Ponto do alvo para onde a visada mira: o centro de um bloqueio, que tem a
## origem no canto, e a base dos outros.
func _aim_point(target: Node2D) -> Vector2:
	var obstacle := target as Obstacle
	if obstacle:
		return obstacle.global_position + obstacle.size / 2.0
	return target.global_position + Vector2(0.0, -2.0)
