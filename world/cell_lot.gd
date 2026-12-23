class_name CellLot
extends RefCounted
## O sorteio dos enfeites. Sai só da casa e de um sal, então a mesma dungeon fica
## igual em toda partida.


## Número de 0 a 99 que depende só da casa e do sal.
static func chance(cell: Vector2i, salt: int) -> int:
	var h := (cell.x * 73856093) ^ (cell.y * 19349663) ^ (salt * 83492791)
	h = (h ^ (h >> 13)) * 1274126177
	return (h & 0x7fffffff) % 100


## Um de count, sorteado pela casa e pelo sal. O resto da divisão não serve: os cantos das
## salas são múltiplos de 10, e o sorteio cairia quase sempre no mesmo.
static func pick(cell: Vector2i, salt: int, count: int) -> int:
	return chance(cell, salt) * count / 100


## As casas pela vez de cada uma no sorteio.
static func in_turn(cells: Array[Vector2i]) -> Array[Vector2i]:
	var lots: Array[Vector3i] = []
	for cell: Vector2i in cells:
		lots.append(Vector3i(chance(cell, 5), cell.x, cell.y))
	lots.sort()
	var drawn: Array[Vector2i] = []
	for lot: Vector3i in lots:
		drawn.append(Vector2i(lot.y, lot.z))
	return drawn
