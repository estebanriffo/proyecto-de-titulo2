"""Guías breves de la página actual, sin acciones ni seguimiento de pasos."""
from .access import get_educational_roles, get_roles

SECTION_TITLES = {"progress": "Mi progreso"}


def tutorial_role(user, roles=None):
    if not user.is_authenticated or not user.is_active:
        return None
    educational = get_educational_roles(get_roles(user) if roles is None else roles)
    return next(iter(educational)) if len(educational) == 1 else None


def guide(title, *paragraphs):
    return {"title": "Tutorial de " + title, "paragraphs": paragraphs}


def section_tutorial(section, role):
    if role not in {"estudiante", "docente"} or (section == "progress" and role != "estudiante"):
        return None
    texts = {
        "progress": "Aquí puedes ver tus prácticas recientes, cuántas partes resolviste y cuáles puedes continuar. Continuar actividad abre la misma actividad; Volver a practicar permite intentarla otra vez. Las prácticas finalizadas pueden tener partes pendientes. Solo aparecen tus registros vigentes de actividades que sigues teniendo asignadas. Las actividades que no registran resultados no aparecen en este historial.",
    }
    return guide(SECTION_TITLES[section], texts[section]) if section in texts else None


def home_tutorial(role):
    if role == "estudiante":
        text = "Desde este inicio puedes abrir Actividades para practicar lo que te haya asignado tu docente. Mi progreso muestra tus prácticas y las partes que resolviste. Soporte permite enviar un mensaje con una imagen opcional. Configuración permite ajustar la presentación y el volumen; Escuchar los textos permite elegir un texto y oírlo con la bocina lateral. Ayuda de uso explica los controles."
    elif role == "docente":
        text = "Desde este inicio puedes gestionar Mis cursos, Adaptar actividades, Gestionar actividades Godot, Revisar resultados y Enviar invitaciones. Toda propuesta de inteligencia artificial requiere revisión docente antes de publicarse. Soporte permite enviar un mensaje con una imagen opcional. Configuración ajusta la presentación y el volumen; la bocina lateral permite escuchar los textos. Ayuda de uso explica los controles."
    else:
        return None
    return guide("Inicio", text)


def legacy_activity_tutorial(role, can_review=False):
    if role not in {"estudiante", "docente"}:
        return None
    text = "Iniciar actividad abre Godot en el recuadro. Escape devuelve el foco a la página; Detener actividad descarga el motor y reinicia su avance interno. Este paquete no registra intentos ni resultados. Si necesitas otra forma de interacción, solicita una alternativa accesible."
    if role == "docente" and can_review:
        text += " Antes de publicar, prueba la actividad y confirma los criterios de revisión para habilitarla a los estudiantes seleccionados."
    return guide("la actividad Godot", text)


def adaptive_activity_tutorial(content):
    aids = ["Repetir consigna vuelve a mostrar la instrucción."]
    for key, description in (
        ("worked_examples", "Ver ejemplo abre una explicación de referencia."),
        ("graded_hints", "Pedir una pista ofrece ayuda."),
        ("unlimited_retries", "Volver a intentar permite repetir la pregunta."),
        ("optional_read_aloud", "Leer consigna en voz alta y Detener lectura controlan su audio."),
    ):
        if content.get("supports", {}).get(key):
            aids.append(description)
    return guide("esta actividad",
        "Responde las consignas y pulsa Comprobar respuesta para ver la retroalimentación. Los enlaces Ejercicio cambian de pregunta. " + " ".join(aids),
        "Puedes usar los controles de la página o abrir Godot; volver a los controles descarga el motor. Escape sale del recuadro. Se registran los intentos enviados y las pistas solicitadas; Finalizar actividad cierra la práctica.")


def tutorial_for_view(view_name, role):
    if view_name.startswith("courses:") and role in {"docente", "administrador"}:
        return guide("Cursos", "Crea un curso y busca alumnos por su correo completo. Buscar no los incorpora: confirma los accesos antes de añadirlos. Un alumno puede estar en varios cursos. Asignar actividad comparte una publicación del responsable con los integrantes actuales y futuros. Retirar un alumno o archivar el curso elimina solo esa vía de acceso; las asignaciones individuales permanecen. Un conflicto indica que debes revisar la versión actual.")
    if view_name == "accounts:support" and role in {"estudiante", "docente", "administrador"}:
        helper = "a tu docente" if role == "estudiante" else "al administrador de tu institución"
        return guide("Soporte", "Elige un tema y explica qué ocurrió. Puedes añadir una imagen PNG, JPG o WebP. Enviar mensaje lo remite al correo de soporte; la confirmación aparece después del envío aceptado. Comprobar envío consulta un envío pendiente sin repetirlo. No compartas contraseñas ni datos de otras personas. Si el servicio no está disponible, pide ayuda " + helper + ".")
    if role not in {"estudiante", "docente"}:
        return None
    if view_name == "accounts:authorized":
        return home_tutorial(role)
    for section in SECTION_TITLES:
        if view_name == "accounts:" + section:
            return section_tutorial(section, role)
    common = {
        "accessibility_help": ("Ayuda de uso", "El índice permite ir a las explicaciones de navegación, lectura, tutoriales, actividades y guardado. Configuración ajusta la presentación; la bocina lateral lee el texto que elijas. El mapa del sitio reúne los accesos de tu rol."),
        "site_map": ("Mapa del sitio", "Aquí se reúnen los enlaces a las funciones disponibles para tu cuenta. Elige una sección para abrirla. Las actividades individuales se encuentran dentro de su sección."),
        "activities:play": ("Actividad", "Lee las instrucciones y utiliza los controles disponibles. La página indica si registra resultados y cómo detener o finalizar la actividad."),
    }
    if view_name in common:
        return guide(*common[view_name])
    if role == "estudiante":
        if view_name == "activities:list":
            return guide("Actividades", "La cuadrícula muestra las actividades asignadas a tu cuenta, con nombre, descripción y portada. Abrir actividad permite entrar a cada una y consultar sus instrucciones. Cada actividad indica si registra resultados; abrir una tarjeta no la completa.")
        return None
    pages = {
        "activities:manage": ("Gestionar actividades", "Aquí puedes consultar tus actividades y abrirlas para probarlas. Subir actividad permite preparar una exportación Web de Godot, su portada y los estudiantes autorizados. La revisión y publicación se realizan después de la carga; cada paquete indica si registra resultados."),
        "activities:upload": ("Subir actividad", "Este formulario permite guardar el nombre, la descripción, una portada y el ZIP de una exportación Web de Godot compatible. Las ayudas indican formatos y límites. Selecciona los estudiantes autorizados; después de guardar podrás probar la actividad y revisar su publicación."),
        "adaptations:list": ("Adaptar actividades", "Aquí puedes consultar materiales originales y continuar los borradores de tus propuestas. Preparar material permite cargar Word o un ZIP compatible. Los ejemplos de formatos permiten probar la interacción antes de preparar una propuesta."),
        "adaptations:new": ("Preparar material", "Puedes cargar un documento Word o paquete adaptable con sus datos. Las ayudas indican los tamaños permitidos. Revisar material valida el archivo y abre su revisión, conservando el original. Incluye solo contenido educativo, sin identidades ni datos de salud."),
        "adaptations:source": ("Revisar material", "Comprueba el texto extraído, objetivo, nivel, formato y apoyos. Si hay imágenes, prepara y descarga el PDF para revisarlo, o descríbelas en el texto. Actualizar estado permite consultar la preparación. Confirma la revisión antes de enviar contenido visual. Retira los datos personales. Generar adaptación prepara una propuesta para revisión, sin publicarla."),
        "adaptations:editor": ("Editar borrador", "Edita textos, soluciones y apoyos. Puedes añadir fichas, secuencias e imágenes autorizadas, corregir sus cantidades y describirlas sin revelar la solución. La vista del ejercicio se actualiza mientras editas. Guarda antes de salir y usa Prueba para revisar HTML y Godot. Un conflicto no sobrescribe tu trabajo; guardar no publica."),
        "adaptations:prepare": ("Preparar una actividad", "Sigue Material, Actividad y Generación para preparar una propuesta. Selecciona imágenes, revisa su descripción y guarda la selección. En Actividad puedes comparar cómo funcionan los cuatro formatos y abrir sus demostraciones. Distingue entre enviar texto revisado o el PDF que confirmes: seleccionar imágenes no significa que Gemini haya leído sus píxeles. Revisa objetivo, nivel y apoyos en el resumen. Los errores indican qué revisar antes de reintentar. Después podrás editar, probar y aprobar la publicación. Guardar no llama a la IA ni publica."),
        "adaptations:publish": ("Revisar publicación", "Puedes preparar la portada y los destinatarios de la copia. Guarda esa preparación, prueba la versión y confirma la rúbrica antes de publicar. Cambiar la preparación invalida la revisión anterior; publicar habilita únicamente la copia revisada a sus estudiantes seleccionados."),
        "learning:results": ("Resultados de estudiantes", "Aquí puedes consultar ejecuciones e informes de actividades compatibles dentro de tus permisos. Los enlaces abren el historial del estudiante o el detalle del informe; la paginación muestra más registros. Los paquetes sin registro no generan métricas ni informes."),
        "learning:student_history": ("Historial del estudiante", "Aquí puedes revisar las prácticas autorizadas del estudiante, con su actividad, estado y métricas disponibles. Los enlaces de informes abren su detalle. Solo se muestran resultados vigentes dentro de tus permisos."),
        "learning:analysis_status": ("Informe de aprendizaje", "Aquí puedes consultar el estado del informe y distinguir los datos registrados de la interpretación propuesta por inteligencia artificial. Revisa sus referencias y limitaciones antes de confirmar la revisión. Las opciones de reintento dependen del estado y de la revisión actuales."),
        "accounts:invitations": ("Enviar invitaciones", "Este formulario permite invitar a una persona por correo a crear su cuenta. Comprueba la dirección antes del envío y consulta su confirmación o los errores indicados. La asignación de roles corresponde a un administrador."),
    }
    if view_name in {"adaptations:example_preview", "adaptations:source_preview", "adaptations:draft_preview"}:
        return guide("Previsualización", "Aquí puedes probar las preguntas y los apoyos habilitados con los controles de la página o con Godot cuando esté disponible. Comprobar respuesta muestra la retroalimentación; los enlaces Ejercicio cambian de pregunta. Volver a los controles descarga Godot. Esta prueba docente no registra resultados estudiantiles.")
    return guide(*pages[view_name]) if view_name in pages else None
