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
// A largura do pescoço entre dois gomos, a do contorno, a da curva em que a beira encontra o
// resto da borda da poça e a da fita de gosma que já não se aguenta.
const float SOFT = 5.0;
const float LINE = 1.3;
const float TURN = 6.0;
const float THIN = 6.0;
// O lado do quadrado em volta do ponto em que se procura a borda.
const int NEAR = 11;
// Onde a luz bate e onde ela falta: a mesma beira, empurrada para um lado e para o outro.
const vec2 LIT = vec2(-2.0, -3.0);
const vec2 SHADED = vec2(3.0, 3.0);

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
	if (COLOR.a > 0.0 && hole(at) < WHOLE + TURN) {
		float inside = shore(at);
		// Quanto falta até a borda desenhada mais perto, se ela está a menos de uma curva.
		float other = TURN;
		for (int i = 0; i < NEAR * NEAR && inside > 0.0 && inside < TURN; i++) {
			vec2 off = vec2(float(i % NEAR), float(i / NEAR)) - 5.0;
			if (textureLod(TEXTURE, UV + off * TEXTURE_PIXEL_SIZE, 0.0).a < 0.5) {
				other = min(other, length(off) - 0.5);
			}
		}
		if (other < TURN) {
			// As duas bordas se encontram em curva, e a fita fina entre elas some.
			float curve = TURN - length(TURN - vec2(inside, other));
			inside = min(curve, 0.7 * (inside + other - THIN));
		}
		if (inside <= 0.0) {
			COLOR.a = 0.0;
		} else if (inside < LINE) {
			COLOR.rgb = tint(0.0);
		} else {
			float tone = tone_of(COLOR.rgb);
			if (shore(at + SHADED) <= 0.0) {
				COLOR.rgb = tint(max(tone - 1.0, 0.0));
			} else if (shore(at + LIT) <= 0.0 && tone > 0.0 && tone < 4.0) {
				COLOR.rgb = tint(tone + 1.0);
			}
		}
	}
}
