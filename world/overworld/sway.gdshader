shader_type canvas_item;
// Vento na folhagem: o alto do desenho balança, e o pé fica parado. Como a
// arte não é filtrada, cada linha anda pixels inteiros. A fase vem da posição
// de cada planta, então o vento corre pelo mundo em ondas. Quem está perto do
// personagem deita para longe dele, e volta quando ele passa. Quem nasceu na
// sombra é mais escuro.
//
// O trigo também se mexe em volta de quem anda no meio dele e se abre na frente dele
// (world/overworld/wheat.gd).

uniform float ticks = 0.0;
// Quanto balança cada pixel de altura.
uniform float strength = 0.012;
// Pés do personagem, no mundo. Longe de tudo, ninguém deita.
uniform vec2 walker = vec2(-9999.0);
// Onde o sol não bate, em transparência, o tamanho do mundo e a cor da sombra.
uniform sampler2D shade : hint_default_transparent, filter_linear;
uniform vec2 area = vec2(1.0);
uniform vec3 dark : source_color = vec3(1.0);
// Altura do mundo acima da qual nada se desenha, para a frente de uma moita não tapar o rosto
// de quem está dentro dela. A beira sai em gomos, como as folhas.
uniform float cut = -9999.0;
// No trigo: os pés do personagem, quanto dele as espigas da frente cobrem e quantos pixels de
// arte as que estão em volta saem do lugar.
uniform vec2 feet = vec2(-9999.0);
uniform float covers = 0.0;
uniform float stir = 0.0;

varying vec2 spot;
// Verdadeiro no que fica na frente do personagem, e a cor sem o desenho.
varying flat int is_before;
varying vec4 tint;

// Até onde ele empurra, em pixels do mundo, e quanto deita e abaixa cada pixel
// de altura.
const float REACH = 24.0;
const float LEAN = 0.75;
const float DUCK = 0.35;
// Até onde o trigo se mexe em volta dele, e a metade do vão que se abre na frente dele.
const float STIRRED = 34.0;
const float GAP = 15.0;

void vertex() {
	vec2 at = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	float tall = max(0.0, -VERTEX.y);
	float phase = at.x * 0.021 + at.y * 0.013;
	float wind = sin(ticks * 0.021 - phase) + 0.5 * sin(ticks * 0.047 - phase * 2.3);
	vec2 gap = at - walker;
	float push = 1.0 - smoothstep(0.3, 1.0, length(gap * vec2(1.0, 1.5)) / REACH);
	VERTEX.x += tall * (wind * strength + push * LEAN * clamp(gap.x / 7.0, -1.0, 1.0));
	VERTEX.y += tall * push * DUCK;
	COLOR.rgb *= mix(vec3(1.0), dark, textureLod(shade, at / area, 0.0).a);
	spot = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	is_before = int(at.y > feet.y);
	tint = COLOR;
}

void fragment() {
	float ragged = 4.0 * abs(sin(spot.x * 0.42));
	if (spot.y < cut - ragged) {
		discard;
	}
	if (is_before > 0 && abs(spot.x - feet.x) < GAP && spot.y < feet.y - covers - ragged) {
		discard;
	}
	if (stir != 0.0) {
		float near = 1.0 - smoothstep(0.2, 1.0, length(spot - feet) / STIRRED);
		vec2 step_x = vec2(round(stir * near), 0.0);
		COLOR = texture(TEXTURE, UV - step_x * TEXTURE_PIXEL_SIZE) * tint;
	}
}
