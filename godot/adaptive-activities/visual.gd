extends VBoxContainer

func configure(spec: Dictionary, resources: Dictionary = {}, enlarge: bool = true) -> void:
	add_theme_constant_override("separation", 8)
	if spec.get("kind") == "sequence":
		for frame in spec.get("frames", []):
			var title := Label.new()
			title.text = str(frame.get("label", "Figura"))
			add_child(title)
			var visual := VBoxContainer.new()
			visual.set_script(load("res://visual.gd"))
			add_child(visual)
			visual.configure(frame.visual, resources, false)
	elif spec.get("kind") == "tokens":
		var canvas := Control.new()
		canvas.set_script(load("res://tokens_canvas.gd"))
		add_child(canvas)
		canvas.configure(spec)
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
			texture.custom_minimum_size = Vector2(160, 180)
			add_child(texture)
		else:
			var error := Label.new()
			error.text = "Imagen no disponible. Usa los controles HTML para reintentar."
			add_child(error)
	var description := Label.new()
	description.text = str(spec.get("description", ""))
	description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(description)
	if enlarge:
		var button := Button.new()
		button.text = "Ampliar figura"
		button.custom_minimum_size.y = 44
		button.pressed.connect(func():
			var dialog := AcceptDialog.new()
			dialog.title = "Figura ampliada"
			var copy := VBoxContainer.new()
			copy.set_script(load("res://visual.gd"))
			dialog.add_child(copy)
			copy.configure(spec, resources, false)
			get_tree().root.add_child(dialog)
			dialog.popup_centered(Vector2i(600, 500))
			dialog.confirmed.connect(func(): dialog.queue_free(); button.grab_focus())
			dialog.canceled.connect(func(): dialog.queue_free(); button.grab_focus()))
		add_child(button)
