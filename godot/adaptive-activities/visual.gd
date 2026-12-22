extends VBoxContainer

func _scroll_figure(event: InputEvent, scrolling: ScrollContainer) -> void:
	if not event is InputEventKey or not event.pressed or event.alt_pressed or event.ctrl_pressed or event.meta_pressed:
		return
	var page := maxi(48, roundi(scrolling.size.y * 0.8))
	match event.keycode:
		KEY_DOWN: scrolling.scroll_vertical += 48
		KEY_UP: scrolling.scroll_vertical -= 48
		KEY_PAGEDOWN: scrolling.scroll_vertical += page
		KEY_PAGEUP: scrolling.scroll_vertical -= page
		KEY_HOME: scrolling.scroll_vertical = 0
		KEY_END: scrolling.scroll_vertical = roundi(scrolling.get_v_scroll_bar().max_value)
		_: return
	scrolling.get_viewport().set_input_as_handled()

func configure(spec: Dictionary, resources: Dictionary = {}, enlarge: bool = true, magnification: float = 1.0) -> void:
	add_theme_constant_override("separation", 8)
	if spec.get("kind") == "sequence":
		for frame in spec.get("frames", []):
			var title := Label.new()
			title.text = str(frame.get("label", "Figura"))
			title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			title.add_theme_font_size_override("font_size", roundi(get_theme_default_font_size() * magnification))
			add_child(title)
			var visual := VBoxContainer.new()
			visual.set_script(load("res://visual.gd"))
			add_child(visual)
			visual.configure(frame.visual, resources, false, magnification)
	elif spec.get("kind") == "tokens":
		var canvas := Control.new()
		canvas.set_script(load("res://tokens_canvas.gd"))
		add_child(canvas)
		canvas.configure(spec)
		canvas.custom_minimum_size.y *= magnification
		if int(spec.get("count", 0)) == 0:
			var empty := Label.new()
			empty.text = "Sin fichas."
			add_child(empty)
	elif spec.get("kind") == "image":
		var key := str(spec.get("resource_key", ""))
		var record: Dictionary = resources.get(key, {})
		var bytes := Marshalls.base64_to_raw(str(record.get("data", "")))
		var hash_context := HashingContext.new()
		hash_context.start(HashingContext.HASH_SHA256)
		hash_context.update(bytes)
		var image := Image.new()
		if bytes.size() <= 524288 and hash_context.finish().hex_encode() == record.get("sha256", "") and image.load_png_from_buffer(bytes) == OK and image.get_width() <= 1024 and image.get_height() <= 1024:
			var texture := TextureRect.new()
			texture.texture = ImageTexture.create_from_image(image)
			texture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			texture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			texture.custom_minimum_size = Vector2(0, 180 * magnification)
			add_child(texture)
		else:
			var error := Label.new()
			error.text = "Imagen no disponible. Usa los controles HTML para reintentar."
			error.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			add_child(error)
	var description := Label.new()
	description.text = str(spec.get("description", ""))
	description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	description.add_theme_font_size_override("font_size", roundi(get_theme_default_font_size() * magnification))
	add_child(description)
	if enlarge:
		var button := Button.new()
		button.text = "Ampliar figura"
		button.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		button.custom_minimum_size.y = 44
		button.pressed.connect(func():
			var dialog := AcceptDialog.new()
			dialog.title = "Figura ampliada"
			var themed_control: Control = self
			while themed_control and not themed_control.theme:
				themed_control = themed_control.get_parent_control()
			if themed_control:
				dialog.theme = themed_control.theme
			dialog.get_ok_button().text = "Cerrar"
			var scrolling := ScrollContainer.new()
			scrolling.follow_focus = true
			scrolling.focus_mode = Control.FOCUS_ALL
			scrolling.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
			dialog.add_child(scrolling)
			dialog.window_input.connect(_scroll_figure.bind(scrolling))
			var copy := VBoxContainer.new()
			copy.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			copy.set_script(load("res://visual.gd"))
			scrolling.add_child(copy)
			get_tree().root.add_child(dialog)
			var instructions := Label.new()
			instructions.text = "Usa las flechas o AvPág y RePág para recorrer la figura."
			instructions.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			copy.add_child(instructions)
			copy.configure(spec, resources, false, 2.0)
			var available := get_viewport_rect().size - Vector2(24, 48)
			dialog.popup_centered(Vector2i(min(720, available.x), min(600, available.y)))
			dialog.confirmed.connect(func(): dialog.queue_free(); button.grab_focus())
			dialog.canceled.connect(func(): dialog.queue_free(); button.grab_focus()))
		add_child(button)
