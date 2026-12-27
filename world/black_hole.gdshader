shader_type canvas_item;
// O redemoinho do buraco negro (world/black_hole.gd). Duas camadas de pinceladas, enroladas em
// espiral, giram e escorrem para o meio, cada vez mais claras, até o anel de luz em volta do
// escuro do fundo. Com over_floor é o ar que a boca puxa, por cima do piso em volta. Anda de
// pixel de arte em pixel de arte.

#include "res://ui/bayer.gdshaderinc"

uniform sampler2D strokes : filter_linear, repeat_enable;
uniform sampler2D ramp : filter_nearest;
// O meio da boca e os dois raios dela, em pixels do mundo: numa boca comprida, a espiral se
// deita junto.
uniform vec2 eye = vec2(0.0);
uniform vec2 radius = vec2(64.0);
// O sentido do giro, 1 ou -1, e a volta em que as pinceladas começam.
uniform vec2 way = vec2(1.0, 0.0);
// Segundos de jogo, para parar com ele.
uniform float seconds = 0.0;
uniform bool over_floor = false;

// Pixels de arte por pixel do mundo (ArtTexture.DENSITY).
const float DENSITY = 1.5;
// Meia tela, em pixels do mundo.
const vec2 MIDDLE = vec2(320.0, 180.0);
// Voltas que uma pincelada dá a cada vez que chega 2,7 vezes mais perto do meio (TWIST, em
// black_hole.gd).
const float TWIST = 0.55;
// Voltas por segundo de cada camada e quanto ela escorre para o meio.
const vec2 SPIN = vec2(0.10, 0.16);
const vec2 PULL = vec2(0.34, 0.62);
// O comprimento das pinceladas de cada camada.
const vec2 LONG = vec2(0.36, 0.92);
// Raio do escuro do meio, em partes do da boca (CORE, em black_hole.gd), e a largura do anel de
// luz em volta dele, em pixels de arte.
const float CORE = 0.26;
const float RING = 3.0;
// Quanto do passo da câmera o meio acompanha, por estar mais fundo (LEAN, em black_hole.gd).
const float LEAN = 0.16;
const float TONES = 8.0;
// Quanto da borda entre dois tons é pontilhado.
const float DITHER = 0.5;
// Até onde vai o ar puxado sobre o piso, em raios da boca, os degraus da transparência dele e o
// tom, na rampa.
const float DRAW = 2.1;
const float AIR_STEPS = 3.0;
const float AIR = 0.55;
const float AIR_TONE = 5.0;

varying vec2 world;
varying flat vec2 camera;

void vertex() {
	world = VERTEX;
	camera = (inverse(CANVAS_MATRIX) * vec4(0.0, 0.0, 0.0, 1.0)).xy;
}

vec4 tone_of(float tone) {
	return texture(ramp, vec2((clamp(tone, 0.0, TONES - 1.0) + 0.5) / TONES, 0.5));
}

void fragment() {
	vec2 point = floor(world * DENSITY) + 0.5;
	vec2 reach = radius * DENSITY;
	vec2 aside = point - floor(eye * DENSITY);
	vec2 lean = floor((camera + MIDDLE - eye) * DENSITY * LEAN);
	aside -= lean * clamp(1.0 - length(aside / reach), 0.0, 1.0);
	aside /= reach;
	float share = length(aside);
	float deep = log(max(share, 0.02));
	float turn = way.x * atan(aside.y, aside.x) / TAU + way.y + TWIST * deep;
	float near = texture(strokes, vec2(turn * 2.0 + SPIN.y * seconds, deep * LONG.y + PULL.y * seconds)).a;
	float dither = bayer4(point);
	if (over_floor) {
		float air = near * clamp((DRAW - share) / (DRAW - 1.0), 0.0, 1.0);
		COLOR = tone_of(AIR_TONE);
		COLOR.a = floor(air * AIR_STEPS + dither) / AIR_STEPS * AIR;
	} else {
		float far = texture(strokes, vec2(turn + SPIN.x * seconds, deep * LONG.x + PULL.x * seconds)).a;
		float lit = max(far, near);
		float glow = exp(-max(share - CORE, 0.0) / 0.24);
		float tone = 1.35 + 2.5 * far + 1.7 * near * clamp(1.5 - share, 0.0, 1.0) + glow * (0.8 + 2.4 * lit);
		// O lado de cá é mais escuro, como o de dentro de um funil com a luz no fundo da sala.
		tone -= 0.8 * aside.y / max(share, 0.02) * clamp(1.25 - share, 0.0, 1.0);
		tone -= 1.8 * clamp(share - 0.95, 0.0, 1.0);
		tone = max(tone, 1.0);
		float past = (share - CORE) * min(reach.x, reach.y);
		if (past < 0.0) {
			tone = 0.0;
		} else if (past < RING) {
			tone = 5.6 + 1.9 * lit;
		}
		COLOR = tone_of(floor(tone + 0.5 + (dither - 0.5) * DITHER));
	}
}
