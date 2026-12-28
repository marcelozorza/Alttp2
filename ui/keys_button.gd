class_name KeysButton
## O botão Teclado da pausa, que abre a tela das teclas (ui/keys_screen.gd) por cima dela.


static func make() -> Button:
	var button := MenuKit.button("Teclado", func() -> void: pass, true)
	button.pressed.connect(_press.bind(button))
	return button


static func _press(button: Button) -> void:
	KeysScreen.open(button.get_viewport(), button)
