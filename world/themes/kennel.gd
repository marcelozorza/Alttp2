extends DungeonTheme
## O canil do capítulo 4: casinhas, coleiras, cartazes de procurado e feno nos cantos.


func _furnish() -> void:
	corners = [&"hay", &"leash", &"chain"]
	_light_own()
	_open_window(load("res://art/kennel_bars.res"), load("res://art/kennel_light.res"))
	_open_roof(load("res://art/kennel_skylight.res"), DAY_SHAFT)
	wall_shaft = load("res://art/wall_shaft.res")
	lair_skylight = load("res://art/lair_kennel_light.res")
	_hang(load("res://art/chain.res"), load("res://art/chain_loop.res"))
	_hang(load("res://art/collar_rack.res"))
	_hang(load("res://art/wanted_poster.res"))
	floor_props = [
		load("res://art/dog_bowl.res"),
		BONES,
		load("res://art/newspaper.res"),
		load("res://art/slipper.res"),
	]
	_stand(load("res://art/dog_house_red.res"))
	_stand(load("res://art/kibble.res"))
	_stand(load("res://art/hydrant.res"))
	_stand(load("res://art/dog_house_teal.res"))
	_stand(load("res://art/toy_basket.res"))
	_stand(load("res://art/dog_bed.res"))
	_feature(load("res://art/trophy_shelf.res"))
	_feature(load("res://art/bath_tub.res"))
	_feature(load("res://art/cat_tree.res"), load("res://art/cat_tree_loop.res"))
	_feature(load("res://art/dog_wheel.res"), load("res://art/dog_wheel_loop.res"))
	_house("mouse_gray")
	_dig("res://art/pit_bones.res", Vector2.ZERO)
	_host_boss(load("res://art/lair_kennel.res"), load("res://art/arena_kennel.res"))
	has_cover = true
	ambient = Color(0.79, 0.72, 0.78)
