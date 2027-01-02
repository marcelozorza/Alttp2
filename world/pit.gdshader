shader_type canvas_item;
// Fundo dos buracos (world/pit_canvas.gd): um padrão que se repete, preso ao
// mundo e correndo devagar, com uma segunda camada mais rápida por cima. Anda
// de pixel de arte em pixel de arte.

uniform sampler2D clouds : filter_nearest, repeat_enable, hint_default_transparent;
uniform vec2 drift = vec2(0.0);
uniform vec2 cloud_drift = vec2(0.0);
// Segundos de jogo, para parar com ele.
uniform float seconds = 0.0;

// Pixels de arte por pixel do mundo (ArtTexture.DENSITY).
const float DENSITY = 1.5;

varying vec2 world;

void vertex() {
	world = VERTEX;
}

void fragment() {
	vec2 point = floor(world * DENSITY) + 0.5;
	vec2 back = point - floor(drift * seconds * DENSITY);
	vec2 front = point - floor(cloud_drift * seconds * DENSITY);
	vec4 color = texture(TEXTURE, back / vec2(textureSize(TEXTURE, 0)));
	vec4 over = texture(clouds, front / vec2(textureSize(clouds, 0)));
	COLOR = vec4(mix(color.rgb, over.rgb, over.a), 1.0);
}
