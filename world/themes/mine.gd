extends DungeonTheme
## A mina do capítulo 7: escoras, trilhos, ouro e a água que pinga do teto.


func _furnish() -> void:
	corners = [&"rocks", &"brace", &"web"]
	_light_with(LANTERN, null, TORCH_WICKS)
	_hang(load("res://art/mine_beam.res"))
	_hang(load("res://art/helmet_pegs.res"))
	_hang(load("res://art/gold_vein.res"), load("res://art/gold_vein_loop.res"))
	_hang(load("res://art/glow_shrooms.res"), load("res://art/glow_shrooms_loop.res"))
	ceiling_lamp = load("res://art/ceiling_lamp.res")
	pillar_pairs = [
		load("res://art/pillar_mine_pair.res"),
		load("res://art/pillar_mine_pair_cracked.res"),
	]
	track = load("res://art/mine_track.res")
	emblems = [Vector2i(4, 4)]
	floor_props = [
		load("res://art/mine_ore.res"),
		load("res://art/mine_pick.res"),
		load("res://art/scree.res"),
		load("res://art/rope_coil.res"),
	]
	_stand(load("res://art/tool_rack.res"))
	_stand(load("res://art/winch.res"))
	_stand(load("res://art/gold_scale.res"), load("res://art/gold_scale_loop.res"))
	_stand(load("res://art/canary_cage.res"), load("res://art/canary_cage_loop.res"))
	_stand(load("res://art/sluice.res"), load("res://art/sluice_loop.res"))
	_stand(load("res://art/ore_cart.res"))
	var pump: Texture2D = load("res://art/steam_pump.res")
	_feature(pump, load("res://art/steam_pump_loop.res"))
	_kindle(pump, Vector2(16.0, 36.0), FURNACE_REACH)
	var furnace: Texture2D = load("res://art/smelter.res")
	_feature(furnace, load("res://art/smelter_loop.res"))
	_kindle(furnace, Vector2(18.0, 42.0), FURNACE_REACH)
	_feature(load("res://art/pit_props.res"))
	_feature(load("res://art/drill_cart.res"), load("res://art/drill_cart_loop.res"))
	_host_over_pit(load("res://art/lair_mine.res"), load("res://art/lair_mine_loop.res"))
	headlight_pool = load("res://art/headlight_pool.res")
	headlight_beams = load("res://art/headlight_beams.res")
	headlights = Vector2(74.0, 21.0)
	burrows = load("res://art/burrows.res")
	_house("beetle")
	pairs = 1
	water = Water.CLEAR
	soil = &"mine"
	wall_detail_chance = 0
	_dig("res://art/pit_lake.res", Vector2(3.0, 0.0))
	pit_below = "res://art/pit_below_mine.res"
	ambient = Color(0.73, 0.74, 0.89)
	bar_tint = ambient
	gate_light = Color(0.98, 0.83, 0.37)
