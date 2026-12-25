shader_type canvas_item;
// Parede de fogo (obstacles/fire_wall.gd): um fogo só, do tamanho da passagem, com o corpo de
// util/fire.gdshaderinc. O leito vai de um canto ao outro dela. Embaixo fica o chão queimado,
// que o fogo apagado deixa à vista por alguns segundos, com as brasas que esfriam nele. Tudo é
// medido a partir do canto da parede.

#include "res://util/fire.gdshaderinc"

// Os lados da parede.
instance uniform vec2 area = vec2(96.0, 48.0);
// Quanto do fogo ainda queima, de 0 a 1.
instance uniform float force = 1.0;

// A maior altura de uma língua, em alturas dela.
const float REACH = 1.4;
// Quanto do fogo falta para o primeiro canto apagar. Os outros resistem mais.
const float UNEVEN = 0.6;

// Quanto do fogo ainda queima num ponto do leito, porque ele apaga aos pedaços.
float left_at(vec2 at) {
	return clamp(force * (1.0 + UNEVEN) - UNEVEN * noise(at / 18.0 + seed), 0.0, 1.0);
}

// Calor do leito. De frente ele é uma faixa deitada, e de lado, uma em pé.
float bed_heat(vec2 at, vec4 bed, bool ahead) {
	float along = ahead ? at.x : at.y;
	float slow = noise(vec2(along / 12.0 + 5.0 + seed, seconds * 2.2 + 3.0)) * 2.0 - 1.0;
	float fast = noise(vec2(along / 7.0 + 40.0 + seed, seconds * 4.0 + 9.0)) * 2.0 - 1.0;
	float across;
	float past;
	if (ahead) {
		across = (at.y - bed.w + 8.0 + max(slow, -0.3) * 3.0) / (10.0 + fast * 2.0);
		past = max(bed.x + 6.0 - at.x, at.x - bed.z + 6.0) / 7.0;
	} else {
		across = (at.x - (bed.x + bed.z) / 2.0 + slow * 3.0) / (13.0 + fast * 2.0);
		past = max(bed.y - at.y, at.y - bed.w + 4.0) / 6.0;
	}
	past = max(past, 0.0);
	float heat = (1.0 - across * across - past * past) * (1.0 + 0.1 * slow + 0.06 * fast);
	return max(heat - 1.4 * (1.0 - left_at(at)), -1.0);
}

// Tom da fagulha que passa pelo ponto, ou zero.
float any_spark(vec2 at, vec4 bed) {
	int count = int(max(area.x, area.y) / 24.0);
	for (int i = 0; i < count; i++) {
		vec4 spark = spark_of(float(i));
		float tone = spark_tone(at, mix(bed.xy, bed.zw, spark.xy), spark);
		if (tone > 0.0 && spark.z < force) {
			return tone;
		}
	}
	return 0.0;
}

// Quanto o chão queimou num ponto: passa um pouco do leito, com a borda roída, e para na
// parede de cada lado da passagem.
float burnt(vec2 at, vec4 bed, bool ahead) {
	vec2 half_size = ahead ? vec2((bed.z - bed.x) / 2.0 + 6.0, 15.0) : vec2(19.0, (bed.w - bed.y) / 2.0 + 6.0);
	vec2 center = ahead ? vec2(area.x / 2.0, bed.w - 7.0) : (bed.xy + bed.zw) / 2.0;
	vec2 past = max(abs(at - center) - half_size + 14.0, 0.0) / 14.0;
	float side = ahead ? min(at.x, area.x - at.x) : min(at.y, area.y - at.y);
	float bite = 0.6 * noise(at / 5.0 + seed) + 0.4 * noise(at / 2.5 + seed * 2.0);
	return side < 0.0 ? 0.0 : 1.35 - dot(past, past) - bite;
}

void fragment() {
	vec2 at = floor(world) + 0.5;
	bool ahead = area.x >= area.y;
	// O leito, de canto a canto, e as línguas dele: uma por casa de gap.
	vec4 bed = ahead ? vec4(2.0, 24.0, area - vec2(2.0, 3.0)) : vec4(14.0, 6.0, area - vec2(14.0, 4.0));
	vec2 gap = ahead ? vec2(15.0, 11.0) : vec2(30.0, 16.0);
	vec2 size = ahead ? vec2(10.5, 62.0) : vec2(9.5, 48.0);
	ivec2 count = ivec2(max(round((bed.zw - bed.xy) / gap), vec2(1.0)));
	gap = (bed.zw - bed.xy) / vec2(count);
	vec2 center = (bed.xy + bed.zw) / 2.0;

	float heat = bed_heat(at, bed, ahead);
	float rise = clamp((bed.w - at.y) / size.y, 0.0, 1.0);
	int column = int(floor((at.x - bed.x - wind.x * pow(rise, 1.5) * size.y) / gap.x));
	int row = max(int(floor((at.y - 5.0 - bed.y) / gap.y - 0.8)), 0);
	int last_row = min(row + int(ceil(size.y * REACH / gap.y)) + 1, count.y - 1);
	for (int j = row; j <= last_row; j++) {
		for (int i = max(column - 2, 0); i <= min(column + 2, count.x - 1); i++) {
			vec4 luck = luck_of(vec2(float(i), float(j)));
			vec2 foot = bed.xy + (vec2(float(i), float(j)) + 0.5 + (luck.xy - 0.5) * vec2(0.7, 0.6)) * gap;
			float lean;
			float tall = size.y * (0.7 + 0.45 * luck.z);
			if (ahead) {
				// As da ponta são mais baixas e abrem para fora.
				float out_there = (foot.x - center.x) / (center.x - bed.x);
				lean = 0.44 * sign(out_there) * max(abs(out_there) - 0.6, 0.0);
				tall *= 0.72 + 0.28 * min(min(foot.x - bed.x, bed.z - foot.x) / 18.0, 1.0);
			} else {
				// De lado elas vão em zigue-zague, cada uma aberta para o lado dela.
				foot.x = center.x + (j % 2 == 0 ? -4.0 : 4.0) * (1.0 + luck.x);
				lean = 0.03 * (foot.x - center.x);
			}
			float left = left_at(foot);
			if (left <= 0.0) {
				continue;
			}
			tall *= left * height_now(luck, wind);
			float wide = size.x * (0.85 + 0.35 * luck.w) * (0.5 + 0.5 * left);
			heat = with_tongue(heat, at, foot, vec2(wide, tall), lean + wind.x, luck, 1.0);
		}
	}
	float tone = tone_of(heat);
	float burn = burnt(at, bed, ahead);
	if (tone == 0.0 && burn > 0.35 && spent > 0.0) {
		tone = min(ember_tone(at, burn), 5.0);
	}
	if (tone == 0.0) {
		tone = any_spark(at, bed);
	}
	if (tone > 0.0) {
		COLOR = fire_color(tone);
	} else {
		// O miolo da mancha é mais escuro que a borda dela.
		COLOR = vec4(soot.rgb, soot.a * (burn > 0.45 ? 0.72 : burn > 0.12 ? 0.4 : 0.0));
	}
}
