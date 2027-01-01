class_name OptionsRows
## As opções da pausa: os volumes, o teclado e Voltar, que o botão Opções põe no lugar dos
## outros. É igual no mundo, na casa e ao lado do mapa da dungeon, onde os volumes e o teclado,
## com todo o resto, apertavam a legenda até uma linha encostar na outra (Marcelo mandou fazer
## os pontos da lista em 2027-01-01).

const TEXT := "Opções"
const BACK := "Voltar"


## As linhas, de cima para baixo. back volta aos botões de sempre.
static func make(back: Callable, width := 0.0) -> Array[Button]:
	var rows := VolumeRow.both()
	rows.append(KeysButton.make())
	rows.append(MenuKit.button(BACK, back, true))
	for row: Button in rows:
		row.custom_minimum_size.x = width
	return rows
