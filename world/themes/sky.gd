extends DungeonTheme
## A torre no céu do capítulo 6: sem tochas, com o vão aberto em volta das ilhas.


func _furnish() -> void:
	corners = [&"cloud", &"laurel", &"garland"]
	_open_window(load("res://art/sky_arch.res"), null, load("res://art/sky_arch_loop.res"))
	_hang(load("res://art/star_banner.res"), load("res://art/star_banner_loop.res"))
	_hang(load("res://art/sky_dial.res"), load("res://art/sky_dial_loop.res"))
	_hang(load("res://art/wind_chime.res"), load("res://art/wind_chime_loop.res"))
	_hang(load("res://art/star_string.res"), load("res://art/star_string_loop.res"))
	_hang(load("res://art/laurel_wreath.res"))
	_hang(load("res://art/pennants.res"), load("res://art/pennants_loop.res"))
	# Não há tocha entre as peças, e a parede cheia de ponta a ponta cansava.
	hanging_chance = 78
	guard = load("res://art/sky_column.res")
	_stand(load("res://art/armillary.res"))
	_stand(load("res://art/dovecote.res"))
	_stand(load("res://art/star_chart.res"))
	_stand(load("res://art/carp_pole.res"), load("res://art/carp_pole_loop.res"))
	_stand(load("res://art/telescope.res"))
	_feature(load("res://art/winged_hound.res"))
	_feature(load("res://art/wind_harp.res"), load("res://art/wind_harp_loop.res"))
	_feature(load("res://art/orrery.res"), load("res://art/orrery_loop.res"))
	_feature(load("res://art/fish_airship.res"), load("res://art/fish_airship_loop.res"))
	_host_over_pit(load("res://art/lair_sky.res"), load("res://art/lair_sky_loop.res"))
	flock = "dove"
	shine = 0.26
	decal_chance = 6
	wall_detail_chance = 0
	ambient = Color(1.0, 1.0, 1.0)
	gate_light = Color(0.35, 0.61, 0.88)
	# Fraca, porque passa também pelo céu dos vãos, onde pareceria sombra em água.
	clouds = 0.09
	loose_emblems = true
	open_sky = true
	pit = "res://art/pit_sky.res"
	pit_clouds = "res://art/pit_clouds.res"
	pit_below = "res://art/pit_below_sky.res"
	pit_clearing = load("res://art/pit_clearing.res")
	depth = Color(0.25, 0.49, 0.80)
