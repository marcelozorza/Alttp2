// A superfície do rio e do lago, do mundo de chegada: o tom da água num pixel de arte,
// de 0 no fundo a 6 na espuma, dada a distância da margem. O chão a pinta
// (world/overworld/ground.gdshader), e os peixes ficam por baixo dela
// (world/overworld/fish.gdshader). Precisa de res://util/noise.gdshaderinc.

// O tom da água parada.
float still(float shore) {
	return shore < 1.5 ? 4.0 : (shore < 8.0 ? 3.0 : 2.0);
}

float river(vec2 at, float shore, float time) {
	float tone = still(shore);
	// Rede de luz: onde dois ruídos se cruzam, uma linha clara que serpenteia.
	vec2 drift = vec2(-time * 1.4, time * 0.6);
	float a = noise((at + drift) / vec2(17.0, 9.0));
	float b = noise((at - drift * 0.7 + 71.0) / vec2(13.0, 7.0));
	float web = abs(a - b);
	if (web < 0.035) {
		tone += 1.0;
	} else if (web > 0.52) {
		tone -= 1.0;
	}
	// Traços de brilho que nascem, correm e somem.
	vec2 cell = floor((at + vec2(-time * 2.0, 0.0)) / vec2(26.0, 11.0));
	vec2 inside = at + vec2(-time * 2.0, 0.0) - cell * vec2(26.0, 11.0);
	float luck = hash(cell + 7.0);
	float beat = fract(time * 0.05 + luck);
	if (luck > 0.72 && beat < 0.35) {
		float wide = 9.0 * sin(beat / 0.35 * 3.14);
		if (abs(inside.y - 4.0) < 0.6 && abs(inside.x - 12.0) < wide) {
			tone = 5.0;
		}
	}
	// Espuma que vai e volta na margem.
	float reach = 0.55 + 0.45 * sin(time * 0.35 + noise(at / 21.0) * 9.0);
	if (shore < reach) {
		tone = 6.0;
	} else if (shore < reach + 0.6) {
		tone = 5.0;
	}
	return tone;
}
