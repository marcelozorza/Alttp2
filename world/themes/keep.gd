extends DungeonTheme
## O castelo final do capítulo 8: armas, estandartes, corvos e a lava no fundo dos buracos.


func _furnish() -> void:
	corners = [&"spears", &"chain", &"web"]
	_light_own()
	var window: Texture2D = load("res://art/keep_window.res")
	_open_window(window, load("res://art/keep_light.res"))
	_open_roof(load("res://art/keep_skylight.res"), load("res://art/night_shaft.res"))
	sky_glow = NIGHT_LIGHT
	_hang(load("res://art/keep_banner.res"), load("res://art/keep_banner_loop.res"))
	_hang(load("res://art/keep_shield.res"))
	_hang(window)
	_hang(load("res://art/keep_poster.res"))
	window_glow = Color(0.40, 0.14, 0.18)
	guard = load("res://art/keep_armor.res")
	_stand(load("res://art/weapon_rack.res"))
	_stand(load("res://art/war_table.res"))
	_stand(load("res://art/war_drum.res"))
	_stand(load("res://art/helm_rack.res"))
	_stand(load("res://art/iron_cage.res"))
	var hearth: Texture2D = load("res://art/hearth_keep.res")
	_feature(hearth, load("res://art/hearth_keep_loop.res"))
	_kindle(hearth, HEARTH_FIRE, TORCH_REACH)
	_feature(load("res://art/cat_king.res"))
	var forge: Texture2D = load("res://art/forge.res")
	_feature(forge, load("res://art/forge_loop.res"))
	_kindle(forge, Vector2(20.0, 29.0), TORCH_REACH)
	var war_map: Texture2D = load("res://art/war_map.res")
	_feature(war_map, load("res://art/war_map_loop.res"))
	_kindle(war_map, Vector2(37.0, 38.0), TORCH_REACH)
	_host_boss(load("res://art/lair_keep.res"), load("res://art/arena_keep.res"))
	side_windows = [load("res://art/keep_window_west.res"), load("res://art/keep_window_east.res")]
	side_light = load("res://art/keep_moonlight.res")
	_lay_rug()
	flock = "raven"
	shine = 0.24
	ice_opens = false
	_dig("res://art/pit_lava.res", Vector2(1.5, 0.5))
	pit_glow = Color(0.22, 0.05, 0.03)
	lit_black = true
	ambient = Color(0.85, 0.77, 0.87)
	bar_tint = ambient
	gate_light = Color(0.67, 0.51, 0.89)
