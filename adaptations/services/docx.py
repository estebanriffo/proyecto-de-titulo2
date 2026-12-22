"""Inspección OOXML y extracción de texto visible, sin enlaces ni objetos activos."""
import json
from pathlib import PurePosixPath

from defusedxml import ElementTree as SafeXML
from defusedxml.common import DefusedXmlException
from django.core.exceptions import ValidationError

from .archives import open_archive, read_entry

MAX_UPLOAD = 10 * 1024 * 1024
MAX_EXPANDED = 50 * 1024 * 1024
MAX_XML_DEPTH = 128
NESTED_TABLE_WARNING = "Las tablas anidadas se simplificaron en texto; revisa su distribución en el original o PDF."
WORD_TYPES = {"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"}
WORD_NAMESPACES = {"http://schemas.openxmlformats.org/wordprocessingml/2006/main", "http://purl.oclc.org/ooxml/wordprocessingml/main"}


def local(tag):
    return tag.rsplit("}", 1)[-1]


def parse_xml(data):
    try:
        root = SafeXML.fromstring(data, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    except (SafeXML.ParseError, DefusedXmlException, ValueError):
        raise ValidationError("El documento contiene XML inválido, DTD o entidades no permitidas.") from None
    # Evitar desbordar la pila al recorrer estructuras manipuladas. El límite se
    # comprueba sin recursión y antes de extraer cualquier contenido del archivo.
    pending = [(root, 1)]
    while pending:
        element, depth = pending.pop()
        if depth > MAX_XML_DEPTH:
            raise ValidationError("El documento tiene una estructura demasiado profunda. Simplifica el Word e inténtalo nuevamente.")
        pending.extend((child, depth + 1) for child in element)
    return root


def inspect_docx(upload):
    if not upload.name.lower().endswith(".docx"):
        raise ValidationError("Selecciona un documento Word .docx, sin macros.")
    try:
        with open_archive(upload, max_upload=MAX_UPLOAD, max_expanded=MAX_EXPANDED, max_files=1000) as archive:
            names = set(archive.namelist())
            if not {"[Content_Types].xml", "_rels/.rels", "word/document.xml"} <= names:
                raise ValidationError("Falta la estructura OOXML de un documento Word.")
            types = parse_xml(read_entry(archive, "[Content_Types].xml", MAX_EXPANDED))
            main = [element for element in types if element.attrib.get("PartName") == "/word/document.xml"]
            if len(main) != 1 or main[0].attrib.get("ContentType") not in WORD_TYPES:
                raise ValidationError("El archivo no es un documento Word estándar sin macros.")
            warnings = set()
            document = None
            for entry in archive.infolist():
                if entry.is_dir():
                    continue
                name = entry.filename.casefold()
                if (any(part in name for part in ("vbaproject", "activex/", "embeddings/", "altchunk"))
                        or (not name.endswith(".rels") and PurePosixPath(name).suffix not in {".xml", ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".emf", ".wmf", ".svg", ".odttf", ".ttf", ".woff", ".woff2"})):
                    raise ValidationError("No se admiten macros, objetos incrustados ni contenido ejecutable.")
                # Leer también los binarios comprueba CRC y tamaño real sin extraerlos.
                data = read_entry(archive, entry.filename, MAX_EXPANDED)
                if name.endswith((".xml", ".rels")):
                    root = parse_xml(data)
                    if any(any(token in element.attrib.get("ContentType", "").lower() for token in
                               ("macroenabled", "vbaproject", "oleobject", "activex")) for element in root.iter()):
                        raise ValidationError("El documento declara contenido activo no permitido.")
                    for element in root.iter():
                        if local(element.tag) in {"altChunk", "OLEObject", "control"}:
                            raise ValidationError("El documento contiene objetos activos no permitidos.")
                        if element.attrib.get("TargetMode") == "External":
                            warnings.add("Los enlaces y recursos externos no se consultaron.")
                    if entry.filename == "word/document.xml":
                        document = root
            if document is None or document.tag not in {f"{{{namespace}}}document" for namespace in WORD_NAMESPACES}:
                raise ValidationError("La estructura principal de Word no es válida.")
            return document, sorted(warnings)
    finally:
        upload.seek(0)


def _visible_text(node):
    kind = local(node.tag)
    if kind in {"del", "moveFrom", "instrText", "delText", "drawing", "pict", "object"}:
        return ""
    if kind == "r":
        for child in node:
            if local(child.tag) == "rPr" and any(local(item.tag) in {"vanish", "webHidden"}
                and next(iter(item.attrib.values()), "true") not in {"0", "false", "off"} for item in child):
                return ""
    if kind == "t":
        return node.text or ""
    if kind == "tab":
        return "\t"
    if kind in {"br", "cr"}:
        return "\n"
    return "".join(_visible_text(child) for child in node)


def normalized_text(content):
    parts = []
    order = content.get("order") or ([{"kind": "paragraph", "index": i} for i in range(len(content.get("paragraphs", [])))]
                                     + [{"kind": "table", "index": i} for i in range(len(content.get("tables", [])))])
    for block in order:
        if block["kind"] == "paragraph":
            parts.append(content["paragraphs"][block["index"]])
        else:
            parts.extend("\t".join(row) for row in content["tables"][block["index"]])
    return "\n".join(parts)


def _table_rows(table, warnings):
    rows = []
    for row in table:
        if local(row.tag) != "tr":
            continue
        cells = []
        for cell in row:
            if local(cell.tag) != "tc":
                continue
            parts = []
            for block in cell:
                if local(block.tag) == "p":
                    text = _visible_text(block).strip()
                    if text:
                        parts.append(text)
                elif local(block.tag) == "tbl":
                    if NESTED_TABLE_WARNING not in warnings:
                        warnings.append(NESTED_TABLE_WARNING)
                    parts.extend("\t".join(values) for values in _table_rows(block, warnings))
            cells.append("\n".join(parts))
        rows.append(cells)
    return rows


def normalize_docx(upload):
    document, warnings = inspect_docx(upload)
    result = {"paragraphs": [], "tables": [], "order": [], "warnings": warnings}
    body = next((child for child in document if local(child.tag) == "body"), None)
    if body is None:
        raise ValidationError("El documento no tiene un cuerpo de texto interpretable.")
    result["has_visual_content"] = any(local(element.tag) in {"drawing", "pict", "object", "oMath", "oMathPara", "graphic", "AlternateContent"} for element in document.iter())
    if result["has_visual_content"]:
        warnings.append("Las imágenes u objetos sin texto no se interpretaron; no se aplica OCR.")
    for block in body:
        kind = local(block.tag)
        if kind == "p":
            text = _visible_text(block).strip()
            if text:
                result["order"].append({"kind": "paragraph", "index": len(result["paragraphs"])})
                result["paragraphs"].append(text)
        elif kind == "tbl":
            rows = _table_rows(block, warnings)
            if rows:
                result["order"].append({"kind": "table", "index": len(result["tables"])})
                result["tables"].append(rows)
        elif kind not in {"sectPr"}:
            warnings.append("Se omitieron bloques especiales; revisa que el texto extraído sea suficiente.")
    if NESTED_TABLE_WARNING in warnings:
        result["has_visual_content"] = True
    text = normalized_text(result)
    if not text.strip() and not result["has_visual_content"]:
        raise ValidationError("No se encontró texto educativo interpretable. Usa un Word con párrafos o tablas.")
    if len(text) > 30000 or len(json.dumps(result, ensure_ascii=False).encode("utf-8")) > 256 * 1024:
        raise ValidationError("El material supera 30.000 caracteres o su límite de estructura. Reduce o selecciona el contenido.")
    return result
