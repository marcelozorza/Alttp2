extends DungeonTheme
## O moinho do capítulo 5: farinha, engrenagens e as tábuas congeladas.


func _furnish() -> void:
	corners = [&"flour", &"pulley", &"broom", &"web"]
	_light_own(LAMP_DROP)
	_open_window(load("res://art/sky_window.res"), load("res://art/mill_light.res"))
	_open_roof(load("res://art/mill_skylight.res"), DAY_SHAFT)
	sail = load("res://art/mill_sail.res")
	_hang(load("res://art/gear.res"), load("res://art/gear_loop.res"))
	_hang(load("res://art/cuckoo_clock.res"), load("res://art/cuckoo_clock_loop.res"))
	floor_props = [
		load("res://art/flour_sack.res"),
		load("res://art/fallen_sheaf.res"),
		load("res://art/sieve.res"),
		load("res://art/flour_shovel.res"),
	]
	ice = load("res://art/ice_boards.res")
	ice_breaks = false
	_stand(load("res://art/flour_stack.res"))
	_stand(load("res://art/mill_cog.res"), load("res://art/mill_cog_loop.res"))
	_stand(load("res://art/dough_table.res"))
	_stand(load("res://art/wheat_sheaves.res"))
	_stand(load("res://art/weather_cat.res"), load("res://art/weather_cat_loop.res"))
	_stand(load("res://art/millstones.res"))
	var oven: Texture2D = load("res://art/bread_oven.res")
	_feature(oven, load("res://art/bread_oven_loop.res"))
	_kindle(oven, Vector2(27.0, 32.0), TORCH_REACH)
	_feature(load("res://art/hopper.res"), load("res://art/hopper_loop.res"))
	_feature(load("res://art/spinning_wheel.res"), load("res://art/spinning_wheel_loop.res"))
	_feature(load("res://art/loom.res"), load("res://art/loom_loop.res"))
	_house("mouse_white")
	wall_detail_chance = 0
	_dig("res://art/pit_beams.res", Vector2.ZERO)
	_host_boss(
		load("res://art/lair_windmill.res"),
		load("res://art/arena_windmill.res"),
		load("res://art/lair_windmill_loop.res")
	)
	ambient = Color(0.81, 0.75, 0.73)
