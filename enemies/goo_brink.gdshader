shader_type canvas_item;
// A beira da poça de gosma junto de um buraco (enemies/grenade.gd). A poça só é desenhada nas
// casas de chão, e ali acabava num corte reto. Com isto ela para um pouco antes do buraco, em
// gomos redondos, com o contorno e a luz da borda dela (tools/pixel/goo.py). Tudo é medido em
// pixels de arte, a partir do meio da poça.

#include "res://util/noise.gdshaderinc"

// Os tons da gosma, do escuro ao claro, em blocos iguais.
uniform sampler2D ramp : filter_nearest, repeat_disable;
// Quais das nove casas da poça são buraco: um bit para cada uma, linha por linha.
instance uniform int pits = 0;

const float DENSITY = 1.5;
const float TONES = 6.0;
const float TILE = 48.0;
// Os gomos ficam em fila ao longo da beira do buraco: a que distância dela, e de quanto em
// quanto.
const float DEEP = 15.0;
const float STEP = 21.0;
// De onde para dentro a poça é inteira, com ou sem gomo.
const float WHOLE = 11.0;
// A largura do pescoço entre dois gomos, a da borda abaulada e a do contorno.
const float SOFT = 5.0;
const float RIM = 8.0;
const float LINE = 1.5;
// O tom do meio da poça, de frente para a luz.
const float FLAT = 2.0;

varying vec2 world;

void vertex() {
	world = VERTEX * DENSITY;
}

// Quanto falta até o buraco mais perto.
float hole(vec2 at) {
	float least = 4.0 * TILE;
	for (int i = 0; i < 9; i++) {
		if ((pits >> i & 1) == 1) {
			vec2 middle = TILE * (vec2(float(i % 3), float(i / 3)) - 1.0);
			least = min(least, length(max(abs(at - middle) - 0.5 * TILE, 0.0)));
		}
	}
	return least;
}

// O quanto o ponto está para dentro da beira em gomos. Fora dela, é negativo.
float shore(vec2 at) {
	float inside = hole(at) - WHOLE;
	// A beira de um buraco corre de pé ou deitada, sempre a meia casa do meio da poça.
	for (int way = 0; way < 2; way++) {
		vec2 spot = way == 0 ? at : at.yx;
		float off = abs(spot.x) > 0.5 * TILE ? DEEP : -DEEP;
		float row = sign(spot.x) * (0.5 * TILE + off);
		for (int i = -1; i <= 1; i++) {
			float turn = floor(spot.y / STEP) + float(i);
			float place = hash(vec2(turn, row + float(way)));
			float size = hash(vec2(row - float(way), turn + 40.0));
			vec2 middle = vec2(row, (turn + 0.5 + 0.5 * (place - 0.5)) * STEP);
			middle = way == 0 ? middle : middle.yx;
			float reach = min(8.5 + 5.0 * size, hole(middle) - 2.0);
			float lobe = reach - distance(at, middle);
			float near = max(SOFT - abs(inside - lobe), 0.0) / SOFT;
			inside = max(inside, lobe) + 0.25 * SOFT * near * near;
		}
	}
	return inside;
}

float dome(vec2 at) {
	float slope = 1.0 - clamp(shore(at) / RIM, 0.0, 1.0);
	return RIM * (1.0 - slope * slope);
}

vec3 tint(float tone) {
	return texture(ramp, vec2((tone + 0.5) / TONES, 0.5)).rgb;
}

// O tom que o desenho já tem ali: a poça que seca é mais escura.
float tone_of(vec3 color) {
	float found = 0.0;
	for (float tone = 1.0; tone < TONES; tone++) {
		if (distance(color, tint(tone)) < distance(color, tint(found))) {
			found = tone;
		}
	}
	return found;
}

void fragment() {
	vec2 at = floor(world) + 0.5;
	if (COLOR.a > 0.0 && hole(at) < WHOLE + RIM) {
		float inside = shore(at);
		if (inside <= 0.0) {
			COLOR.a = 0.0;
		} else if (inside < LINE) {
			COLOR.rgb = tint(0.0);
		} else if (inside < RIM) {
			float here = dome(at);
			vec2 lean = vec2(dome(at + vec2(1.0, 0.0)), dome(at + vec2(0.0, 1.0))) - here;
			float light = (dot(lean, vec2(0.50, 0.62)) + 0.56) / sqrt(dot(lean, lean) + 1.0);
			float lit = floor(mix(0.14, 0.66, clamp(light, 0.0, 1.0)) * TONES) - FLAT;
			COLOR.rgb = tint(clamp(tone_of(COLOR.rgb) + lit, 0.0, TONES - 1.0));
		}
	}
}
