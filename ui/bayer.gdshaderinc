// Limiares do pontilhado, de 0 a 1, na matriz de Bayer: é como um tom passa ao
// outro nas telas grandes (rays.gdshader e clouds.gdshader). at é em pixels de arte.

float bayer2(vec2 at) {
	at = floor(at);
	return fract(at.x * 0.5 + at.y * at.y * 0.75);
}

float bayer4(vec2 at) {
	return bayer2(at * 0.5) * 0.25 + bayer2(at);
}

float bayer8(vec2 at) {
	return bayer4(at * 0.5) * 0.25 + bayer2(at);
}
