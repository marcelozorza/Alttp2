extends DungeonTheme
## A geleira do capítulo 2: neve no pé das paredes, peixes embaixo do piso e lanternas azuis.


func _furnish() -> void:
	corners = [&"snow", &"seep", &"shrub"]
	_light_own()
	_hang(load("res://art/mitten_line.res"), load("res://art/mitten_line_loop.res"))
	_hang(load("res://art/trophy_fish.res"))
	_hang(load("res://art/snowshoes.res"))
	drifts = [
		load("res://art/drift_west.res"),
		load("res://art/drift_small_east.res"),
		load("res://art/drift_low.res"),
		load("res://art/drift_east.res"),
		load("res://art/drift_small_west.res"),
	]
	var litter: Array[Texture2D] = [
		load("res://art/branch_dry.res"),
		load("res://art/stones_capped.res"),
		load("res://art/branch_bent.res"),
		load("res://art/stones_few.res"),
	]
	# A luva aparece menos.
	floor_props = litter + litter
	floor_props.append(load("res://art/mitten_lost.res"))
	_stand(load("res://art/snow_hound.res"))
	_stand(load("res://art/fish_rack.res"))
	var lantern: Texture2D = load("res://art/snow_lantern.res")
	solemn.append(lantern)
	_stand(lantern, load("res://art/snow_lantern_loop.res"))
	_kindle(lantern, Vector2(19.0, 27.0), TORCH_REACH)
	_stand(load("res://art/ski_rack.res"))
	_stand(load("res://art/snow_seal.res"))
	_stand(load("res://art/sled.res"))
	_stand(load("res://art/wood_shed.res"))
	_feature(load("res://art/igloo.res"))
	_feature(load("res://art/longship.res"))
	var camp: Texture2D = load("res://art/camp_fire.res")
	_feature(camp, load("res://art/camp_fire_loop.res"))
	_kindle(camp, Vector2(27.0, 38.0), TORCH_REACH)
	_host_boss(load("res://art/lair_ice.res"), load("res://art/arena_ice.res"))
	has_fish = true
	slants_shade = true
	wall_detail_chance = 34
	soil = &"frost"
	has_cover = true
	ambient = Color(0.65, 0.72, 0.88)
	gate_light = Color(0.35, 0.58, 0.78)
	torch_light = ICE_LIGHT
