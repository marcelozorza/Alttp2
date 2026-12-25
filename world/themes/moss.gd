extends DungeonTheme
## As ruínas do capítulo 3, tomadas pelo mato, com o sol que entra pelo teto aberto.


func _furnish() -> void:
	corners = [&"roots", &"fern", &"mushrooms"]
	_light_own()
	floor_props = [
		BONES,
		load("res://art/grass_tuft.res"),
		load("res://art/idol_shard.res"),
		load("res://art/root_loop.res"),
	]
	_stand(load("res://art/cat_idol.res"))
	_stand(load("res://art/broken_column.res"))
	_stand(load("res://art/seated_cat.res"))
	_stand(load("res://art/nested_cat.res"), load("res://art/nested_cat_loop.res"))
	var trunk: Texture2D = load("res://art/mushroom_log.res")
	_stand(trunk, load("res://art/mushroom_log_loop.res"))
	_kindle(trunk, Vector2(22.0, 15.0), FURNACE_REACH, MUSHROOM_LIGHT)
	_feature(load("res://art/old_roots.res"))
	_feature(load("res://art/stele.res"))
	_feature(load("res://art/mossy_fountain.res"), load("res://art/mossy_fountain_loop.res"))
	_feature(load("res://art/owl_tree.res"), load("res://art/owl_tree_loop.res"))
	var vines: Texture2D = load("res://art/hanging_vines.res")
	_hang(vines, load("res://art/hanging_vines_loop.res"))
	_hang(load("res://art/fossil.res"))
	_hang(vines)
	hanging_chance = 45
	pairs = 1
	wall_detail_chance = 38
	decal_chance = 20
	water = Water.MOSSY
	critter = "frog"
	_dig("res://art/pit_temple.res", Vector2.ZERO)
	_host_boss(load("res://art/lair_moss.res"), load("res://art/arena_moss.res"))
	_open_roof(load("res://art/sun_pool.res"), load("res://art/sunbeam.res"))
	lights_emblem = true
	first_emblem = 1
	has_cover = true
	ambient = Color(0.77, 0.83, 0.81)
	gate_light = Color(0.76, 0.89, 0.48)
