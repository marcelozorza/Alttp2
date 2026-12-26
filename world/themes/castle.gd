extends DungeonTheme
## O castelo do capítulo 1: janelas, retratos e tapeçarias, com os castiçais entre eles.


func _furnish() -> void:
	corners = [&"drape", &"web", &"roses"]
	_light_with(CANDELABRA, CANDLE_FLAME, CANDLE_WICKS)
	# O inteiro vem duas vezes, e a vela apagada, uma.
	sconces += WORN_CANDELABRAS + sconces
	var window: Texture2D = load("res://art/castle_window.res")
	_open_window(window, load("res://art/castle_light.res"))
	_hang(load("res://art/banner.res"), load("res://art/banner_loop.res"))
	_hang(load("res://art/portrait.res"))
	_hang(window)
	_hang(load("res://art/fish_tapestry.res"), load("res://art/fish_tapestry_loop.res"))
	_hang(load("res://art/duchess.res"))
	window_glow = Color(0.34, 0.20, 0.36)
	_stand(load("res://art/bookcase.res"))
	_stand(load("res://art/clock.res"), load("res://art/clock_loop.res"))
	_stand(load("res://art/armchair.res"))
	_stand(load("res://art/globe.res"))
	_stand(load("res://art/scratching_post.res"), load("res://art/scratching_post_loop.res"))
	var table: Texture2D = load("res://art/laid_table.res")
	_stand(table, load("res://art/laid_table_loop.res"))
	_kindle(table, Vector2(22.0, 11.0), FURNACE_REACH)
	var hearth: Texture2D = load("res://art/hearth_castle.res")
	_feature(hearth, load("res://art/hearth_castle_loop.res"))
	_kindle(hearth, HEARTH_FIRE, TORCH_REACH)
	_feature(load("res://art/organ.res"))
	_feature(load("res://art/aquarium.res"), load("res://art/aquarium_loop.res"))
	var king: Texture2D = load("res://art/royal_portrait.res")
	_feature(king, load("res://art/royal_portrait_loop.res"))
	_kindle(king, Vector2(27.0, 20.0), TORCH_REACH)
	_host_boss(
		load("res://art/lair_castle.res"),
		load("res://art/arena_castle.res"),
		null,
		load("res://art/lair_castle_light.res")
	)
	_lay_rug()
	_house("mouse_brown")
	# O poço do pátio dá na adega, que é de pedra.
	pit_below = "res://art/pit_below_stone.res"
	_dig("res://art/pit_tarn.res", Vector2(1.5, 0.0))
	first_emblem = 1
	shine = 0.24
	ambient = Color(0.85, 0.79, 0.95)
	gate_light = Color(0.87, 0.50, 0.22)
