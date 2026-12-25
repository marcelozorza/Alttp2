extends DungeonTheme
## A pedra do tutorial, também das salas debaixo dos castelos.


func _furnish() -> void:
	corners = [&"web", &"leaves", &"damp"]
	_light_with(TORCH, TORCH_FLAME, TORCH_WICKS)
	floor_props = [BONES, load("res://art/rubble.res"), load("res://art/old_helm.res")]
	_stand(load("res://art/stone_hound.res"))
	_stand(load("res://art/fountain.res"), load("res://art/fountain_loop.res"))
	_stand(load("res://art/lectern.res"))
	_stand(load("res://art/well.res"), load("res://art/well_loop.res"))
	_stand(load("res://art/colossus_paw.res"))
	_feature(load("res://art/bone_shrine.res"))
	_feature(load("res://art/knight_tomb.res"))
	var altar: Texture2D = load("res://art/candle_altar.res")
	_feature(altar, load("res://art/candle_altar_loop.res"))
	_kindle(altar, Vector2(27.0, 24.0), TORCH_REACH)
	_hang(load("res://art/bone_tapestry.res"), load("res://art/bone_tapestry_loop.res"))
	_hang(load("res://art/hound_medallion.res"))
	hanging_chance = 45
	_host_boss(
		load("res://art/lair_stone.res"),
		load("res://art/arena_stone.res"),
		load("res://art/lair_stone_loop.res")
	)
	_house("mouse_gray")
	_dig("res://art/pit_tarn.res", Vector2(1.5, 0.0))
	pairs = 1
	water = Water.CLEAR
