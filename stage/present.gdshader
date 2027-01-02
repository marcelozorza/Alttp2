shader_type canvas_item;
// Amplia o quadro do jogo sem deformar a pixel art: cada pixel fica com a
// mesma largura, e só a fronteira entre dois pixels é suavizada, em no
// máximo um pixel da janela. Em escala inteira o resultado é exato.

void fragment() {
	vec2 size = 1.0 / TEXTURE_PIXEL_SIZE;
	vec2 point = UV * size;
	vec2 seam = floor(point + 0.5);
	vec2 step_size = max(fwidth(point), vec2(0.0001));
	point = seam + clamp((point - seam) / step_size, -0.5, 0.5);
	COLOR = texture(TEXTURE, point / size);
}
