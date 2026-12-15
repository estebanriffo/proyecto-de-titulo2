"""Ayuda docente; no genera actividades ni sustituye decisiones del docente."""
TEMPLATE_GUIDANCE = (
    {"kind": "relacionar", "name": "Relacionar", "interaction": "Vincular cada elemento con un destino.",
     "examples": "Matemáticas: operación y resultado. Lenguaje: palabra y significado. Ciencias: animal y hábitat. Historia: personaje y acontecimiento.",
     "limit": "De 2 a 6 elementos por lado, con una pareja distinta para cada uno. Si varios elementos comparten destino, considera Clasificar."},
    {"kind": "clasificar", "name": "Clasificar", "interaction": "Asignar cada elemento a una categoría según un criterio.",
     "examples": "Matemáticas: figuras geométricas. Lenguaje: tipos de palabras. Ciencias: seres vivos. Historia: objetos de distintas épocas.",
     "limit": "De 1 a 12 elementos y de 2 a 4 categorías. Cada elemento debe pertenecer a una categoría prevista."},
    {"kind": "elegir", "name": "Elegir una respuesta", "interaction": "Escoger una alternativa para comprender, aplicar o anticipar.",
     "examples": "Matemáticas: problemas y crecimiento de figuras. Lenguaje: comprensión lectora. Ciencias e Historia: identificar una relación a partir del material.",
     "limit": "De 2 a 4 alternativas distintas y una respuesta correcta. Para anticipar una figura, explica cómo crece el patrón en el material."},
    {"kind": "ordenar", "name": "Ordenar secuencias", "interaction": "Organizar elementos en una secuencia con sentido.",
     "examples": "Matemáticas: secuencias de figuras. Lenguaje: fragmentos de una narración. Ciencias: etapas de un proceso. Historia: acontecimientos cronológicos.",
     "limit": "De 3 a 6 elementos, todos diferentes por su identificador, y un orden completo justificado por el material."},
)

INPUT_LABELS = {"text": "Texto educativo revisado", "pdf": "PDF revisado con imágenes"}
VISUAL_LABELS = {"text": "Textual", "visual": "Con figuras e imágenes", "mixed": "Texto y apoyos visuales"}
