import json
from copy import deepcopy
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from google.genai.types import GenerateContentConfig

from adaptations.schemas import (
    MAX_CONTENT_BYTES, SUPPORT_KEYS, activity_json_schema, validate_activity_content,
)

from .content_fixtures import activity_content


KINDS = ("relacionar", "clasificar", "elegir", "ordenar")


class ActivitySchemaTests(SimpleTestCase):
    def test_cuatro_tipos_validos_desde_objeto_json_y_bytes(self):
        for kind in KINDS:
            content = activity_content(kind)
            for value in (content, json.dumps(content, ensure_ascii=False), json.dumps(content).encode("utf-8")):
                with self.subTest(kind=kind, format=type(value).__name__):
                    self.assertEqual(validate_activity_content(value), content)

    def test_campos_comunes_obligatorios(self):
        content = activity_content()
        for key in content:
            invalid = deepcopy(content)
            del invalid[key]
            with self.subTest(key=key), self.assertRaises(ValidationError):
                validate_activity_content(invalid)

    def test_campos_de_items_obligatorios_en_las_cuatro_variantes(self):
        for kind in KINDS:
            content = activity_content(kind)
            for key in content["items"][0]:
                invalid = deepcopy(content)
                del invalid["items"][0][key]
                with self.subTest(kind=kind, key=key), self.assertRaises(ValidationError):
                    validate_activity_content(invalid)

    def test_sin_coerciones_de_tipos_ni_versiones_desconocidas(self):
        for value in (True, 1.0, "1", 0, 2, None):
            with self.subTest(version=value), self.assertRaises(ValidationError):
                validate_activity_content(activity_content(schema_version=value))
        for field, value in (("title", 1), ("description", None), ("instructions", []),
                             ("items", {}), ("activity_type", "chat")):
            content = activity_content()
            content[field] = value
            with self.subTest(field=field), self.assertRaises(ValidationError):
                validate_activity_content(content)
        content = activity_content()
        content["items"][0]["elements"][0]["label"] = 9
        with self.assertRaises(ValidationError):
            validate_activity_content(content)

    def test_apoyos_exactos_y_booleanos(self):
        valid = dict.fromkeys(SUPPORT_KEYS, False)
        for supports in ([], {}, {**valid, "diagnosis": False}, {**valid, SUPPORT_KEYS[0]: 1},
                         {**valid, SUPPORT_KEYS[0]: "false"}, {key: False for key in SUPPORT_KEYS[1:]}):
            with self.subTest(supports=supports), self.assertRaises(ValidationError):
                validate_activity_content(activity_content(supports=supports))

    def test_apoyos_de_ejemplo_y_pistas_tienen_contenido(self):
        content = activity_content()
        content["worked_example"] = ""
        self.assertEqual(validate_activity_content(content)["worked_example"], "")
        content["supports"]["worked_examples"] = True
        with self.assertRaises(ValidationError):
            validate_activity_content(content)
        content["worked_example"] = "Una vaca es un animal."
        content["supports"]["graded_hints"] = True
        content["items"][0]["hints"] = []
        with self.assertRaises(ValidationError):
            validate_activity_content(content)
        content["items"][0]["hints"] = ["Busca un ser vivo."]
        self.assertTrue(validate_activity_content(content)["supports"]["graded_hints"])

    def test_tipo_objetivo_y_apoyos_fijados_por_docente(self):
        content = activity_content()
        expected = {key: deepcopy(content[key]) for key in ("activity_type", "learning_objective", "supports")}
        self.assertEqual(validate_activity_content(content, **expected), content)
        for key, value in (("activity_type", "elegir"), ("learning_objective", "Un objetivo diferente."),
                           ("supports", {**content["supports"], "brief_instructions": True})):
            request = {**expected, key: value}
            with self.subTest(key=key), self.assertRaises(ValidationError) as error:
                validate_activity_content(content, **request)
            self.assertEqual(error.exception.code, "adaptation_configuration_mismatch")

    def test_normalizacion_de_espacios_unicode_y_copia_independiente(self):
        content = activity_content(title="  Matema\u0301ticas  ")
        original = deepcopy(content)
        normalized = validate_activity_content(content)
        self.assertEqual(normalized["title"], "Matemáticas")
        normalized["items"][0]["elements"][0]["label"] = "Cambio en la copia"
        self.assertEqual(content, original)

    def test_limites_de_textos_comunes(self):
        for field, maximum in (("title", 100), ("description", 300), ("learning_objective", 1000),
                               ("instructions", 600), ("worked_example", 600)):
            with self.subTest(field=field):
                self.assertEqual(validate_activity_content(activity_content(**{field: "á" * maximum}))[field], "á" * maximum)
                with self.assertRaises(ValidationError):
                    validate_activity_content(activity_content(**{field: "á" * (maximum + 1)}))
        for field in ("title", "learning_objective", "instructions"):
            with self.subTest(blank=field), self.assertRaises(ValidationError):
                validate_activity_content(activity_content(**{field: " \t\n"}))

    def test_limites_de_consignas_retroalimentacion_pistas_y_etiquetas(self):
        for field in ("prompt", "feedback_correct", "feedback_incorrect"):
            content = activity_content()
            content["items"][0][field] = "a" * 600
            validate_activity_content(content)
            content["items"][0][field] += "a"
            with self.subTest(field=field), self.assertRaises(ValidationError):
                validate_activity_content(content)
        content = activity_content()
        content["items"][0]["hints"] = ["a" * 200] * 3
        content["items"][0]["elements"][0]["label"] = "a" * 120
        validate_activity_content(content)
        content["items"][0]["hints"][0] += "a"
        with self.assertRaises(ValidationError):
            validate_activity_content(content)
        content = activity_content()
        content["items"][0]["elements"][0]["label"] = "a" * 121
        with self.assertRaises(ValidationError):
            validate_activity_content(content)
        content["items"][0]["elements"][0]["label"] = "Oveja"
        content["items"][0]["hints"] = ["Una pista."] * 4
        with self.assertRaises(ValidationError):
            validate_activity_content(content)

    def test_entre_uno_y_veinte_items_con_ids_unicos(self):
        for kind in KINDS:
            content = activity_content(kind)
            content["items"] = [{**deepcopy(content["items"][0]), "id": f"item_{i}"} for i in range(20)]
            with self.subTest(kind=kind):
                self.assertEqual(len(validate_activity_content(content)["items"]), 20)
                content["items"].append({**deepcopy(content["items"][0]), "id": "item_extra"})
                with self.assertRaises(ValidationError):
                    validate_activity_content(content)
                content["items"] = []
                with self.assertRaises(ValidationError):
                    validate_activity_content(content)
                content["items"] = [activity_content(kind)["items"][0]] * 2
                with self.assertRaises(ValidationError):
                    validate_activity_content(content)

    def test_ids_locales_sin_uuid_correo_rutas_o_identificadores_numericos(self):
        for value in (str(uuid4()), "alumno@aprendo.example", "../archivo", "a/b", "a\\b", "123", 123,
                      "item\n", "id_" + "a" * 38):
            content = activity_content()
            content["items"][0]["id"] = value
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_activity_content(content)
        content["items"][0]["id"] = "a" * 40
        validate_activity_content(content)

    def test_claves_desconocidas_en_todos_los_niveles(self):
        for extra in ("code", "script", "html", "path", "user_id"):
            with self.subTest(extra=extra), self.assertRaises(ValidationError):
                validate_activity_content(activity_content(**{extra: "valor ficticio"}))
        for kind in KINDS:
            for target in ("item", "element", "solution", "supports"):
                content = activity_content(kind)
                item = content["items"][0]
                if target == "item":
                    item["code"] = "dato ficticio"
                elif target == "element":
                    item[{"relacionar": "left", "clasificar": "elements", "elegir": "options", "ordenar": "elements"}[kind]][0]["path"] = "dato ficticio"
                elif target == "supports":
                    content["supports"]["other"] = True
                elif kind == "relacionar":
                    item["solution_pairs"][0]["other"] = "dato ficticio"
                elif kind == "clasificar":
                    item["solution_categories"][0]["other"] = "dato ficticio"
                else:
                    continue
                with self.subTest(kind=kind, target=target), self.assertRaises(ValidationError):
                    validate_activity_content(content)

    def test_rechaza_html_entidades_rutas_enlaces_y_controles_en_textos(self):
        for value in ("<script>alert(1)</script>", "Hola <b>mundo</b>", "<!-- comentario -->", "<!DOCTYPE html>",
                      "&lt;img src=x onerror=alert(1)&gt;", "&amp;lt;b&amp;gt;texto&amp;lt;/b&amp;gt;",
                      "../privado", "./archivo", "/private/archivo", "C:\\privado\\archivo.docx",
                      "\\\\servidor\\archivo", "assets/imagen.png", "assets\\imagen.png", "https://aprendo.example", "javascript:alert(1)",
                      "texto\x00oculto", "texto\x1boculto"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_activity_content(activity_content(instructions=value))
        content = activity_content()
        content["items"][0]["elements"][0]["label"] = "<img src=x>"
        with self.assertRaises(ValidationError):
            validate_activity_content(content)

    def test_texto_matematico_y_acentos_se_conservan(self):
        text = "Compara 2 < 3 y 4 > 1. Calcula 1/2 + 1/4.\n¿Qué observas?"
        self.assertEqual(validate_activity_content(activity_content(instructions=text))["instructions"], text)
        windows_text = text.replace("\n", "\r\n")
        self.assertEqual(validate_activity_content(activity_content(instructions=windows_text))["instructions"], text)

    def test_json_invalido_claves_duplicadas_y_numeros_no_finitos(self):
        for value in (None, [], 1, "{", "[]", b"\xff", '{"a":NaN}', '{"a":Infinity}', '{"a":1e999}',
                      '{"a":1,"a":2}', {"content": float("nan")}, {"content": object()}, {"content": "\ud800"}):
            with self.subTest(format=type(value).__name__), self.assertRaises(ValidationError):
                validate_activity_content(value)
        raw = json.dumps(activity_content()).replace('"label": "Oveja"', '"label": "Oculto", "label": "Oveja"')
        with self.assertRaises(ValidationError):
            validate_activity_content(raw)

    def test_limite_global_en_bytes_utf8_no_en_caracteres(self):
        raw = json.dumps(activity_content(title="🧩"), ensure_ascii=False).encode("utf-8")
        exact = b" " * (MAX_CONTENT_BYTES - len(raw)) + raw
        self.assertEqual(validate_activity_content(exact)["title"], "🧩")
        with self.assertRaises(ValidationError):
            validate_activity_content(b" " + exact)
        with self.assertRaises(ValidationError):
            validate_activity_content({"title": "🧩" * (MAX_CONTENT_BYTES // 4)})

    def test_error_no_expone_texto_soluciones_o_claves_arbitrarias(self):
        secret = "dato-ficticio-que-no-debe-aparecer"
        content = activity_content(title={"secreto": secret}, **{secret: secret})
        with self.assertRaises(ValidationError) as error:
            validate_activity_content(content)
        self.assertNotIn(secret, str(error.exception))
        self.assertNotIn("secreto", str(error.exception))

    def test_esquema_por_tipo_estricto_serializable_y_aceptado_por_config_del_sdk(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                schema = activity_json_schema(kind)
                json.dumps(schema, allow_nan=False)
                self.assertFalse(schema["additionalProperties"])
                self.assertEqual(schema["properties"]["activity_type"]["const"], kind)
                self.assertEqual(schema["properties"]["schema_version"]["const"], 1)
                self.assertEqual(schema["properties"]["items"]["minItems"], 1)
                self.assertEqual(schema["properties"]["items"]["maxItems"], 20)
                for definition in schema["$defs"].values():
                    self.assertFalse(definition["additionalProperties"])
                config = GenerateContentConfig(response_mime_type="application/json", response_json_schema=schema)
                self.assertEqual(config.response_json_schema, schema)
                schema["properties"].clear()
                self.assertIn("title", activity_json_schema(kind)["properties"])
        with self.assertRaises(ValidationError):
            activity_json_schema("chat")


class MatchingSchemaTests(SimpleTestCase):
    def test_minimo_y_maximo_de_elementos_por_lado(self):
        for count in (2, 6):
            content = activity_content("relacionar")
            item = content["items"][0]
            item["left"] = [{"id": f"l_{i}", "label": f"Elemento {i}"} for i in range(count)]
            item["right"] = [{"id": f"r_{i}", "label": f"Grupo {i}"} for i in range(count)]
            item["solution_pairs"] = [{"left_id": f"l_{i}", "right_id": f"r_{i}"} for i in range(count)]
            self.assertEqual(len(validate_activity_content(content)["items"][0]["left"]), count)

    def test_rechaza_colecciones_demasiado_pequenas_o_grandes(self):
        for side in ("left", "right"):
            for count in (1, 7):
                content = activity_content("relacionar")
                content["items"][0][side] = [{"id": f"e_{i}", "label": f"Elemento {i}"} for i in range(count)]
                with self.subTest(side=side, count=count), self.assertRaises(ValidationError):
                    validate_activity_content(content)

    def test_rechaza_faltantes_referencias_ajenas_y_repeticiones(self):
        mutations = (
            lambda item: item["solution_pairs"].pop(),
            lambda item: item["solution_pairs"][1].update(left_id="oveja"),
            lambda item: item["solution_pairs"][1].update(right_id="animales"),
            lambda item: item["solution_pairs"][1].update(left_id="ajeno"),
            lambda item: item["solution_pairs"][1].update(right_id="ajeno"),
            lambda item: item["left"][1].update(id="oveja"),
            lambda item: item["right"][1].update(id="animales"),
            lambda item: item["right"].append({"id": "extra", "label": "Extra"}),
        )
        for index, mutate in enumerate(mutations):
            content = activity_content("relacionar")
            mutate(content["items"][0])
            with self.subTest(case=index), self.assertRaises(ValidationError):
                validate_activity_content(content)


class ClassificationSchemaTests(SimpleTestCase):
    def test_limites_de_elementos_y_categorias_con_clasificacion_completa(self):
        for count in (1, 12):
            for categories in (2, 4):
                content = activity_content()
                item = content["items"][0]
                item["elements"] = [{"id": f"e_{i}", "label": f"Elemento {i}"} for i in range(count)]
                item["categories"] = [{"id": f"c_{i}", "label": f"Categoría {i}"} for i in range(categories)]
                item["solution_categories"] = [{"element_id": f"e_{i}", "category_id": f"c_{i % categories}"} for i in range(count)]
                with self.subTest(count=count, categories=categories):
                    self.assertEqual(len(validate_activity_content(content)["items"][0]["elements"]), count)

    def test_rechaza_cantidades_fuera_de_limite(self):
        for field, count in (("elements", 0), ("elements", 13), ("categories", 1), ("categories", 5)):
            content = activity_content()
            content["items"][0][field] = [{"id": f"e_{i}", "label": f"Elemento {i}"} for i in range(count)]
            with self.subTest(field=field, count=count), self.assertRaises(ValidationError):
                validate_activity_content(content)

    def test_rechaza_clasificacion_incompleta_repetida_o_ajena(self):
        mutations = (
            lambda item: item["solution_categories"].pop(),
            lambda item: item["solution_categories"][1].update(element_id="oveja"),
            lambda item: item["solution_categories"][1].update(element_id="ajeno"),
            lambda item: item["solution_categories"][1].update(category_id="ajena"),
            lambda item: item["elements"][1].update(id="oveja"),
            lambda item: item["categories"][1].update(id="animales"),
        )
        for index, mutate in enumerate(mutations):
            content = activity_content()
            mutate(content["items"][0])
            with self.subTest(case=index), self.assertRaises(ValidationError):
                validate_activity_content(content)


class ChoiceSchemaTests(SimpleTestCase):
    def test_dos_a_cuatro_opciones_y_una_correcta(self):
        for count in (2, 4):
            content = activity_content("elegir")
            item = content["items"][0]
            item["options"] = [{"id": f"o_{i}", "label": f"Opción {i}"} for i in range(count)]
            item["correct_option_id"] = f"o_{count - 1}"
            self.assertEqual(len(validate_activity_content(content)["items"][0]["options"]), count)

    def test_rechaza_cantidad_invalida_y_respuesta_ajena_o_multiple(self):
        for count in (1, 5):
            content = activity_content("elegir")
            content["items"][0]["options"] = [{"id": f"o_{i}", "label": f"Opción {i}"} for i in range(count)]
            with self.subTest(count=count), self.assertRaises(ValidationError):
                validate_activity_content(content)
        for answer in ("ajena", ["animales", "frutas"], None):
            content = activity_content("elegir")
            content["items"][0]["correct_option_id"] = answer
            with self.subTest(answer=answer), self.assertRaises(ValidationError):
                validate_activity_content(content)

    def test_rechaza_ids_y_textos_duplicados_incluso_con_mayusculas_y_espacios(self):
        for mutation in ({"id": "animales"}, {"label": " animales "}, {"label": "ANIMALES"}):
            content = activity_content("elegir")
            content["items"][0]["options"][1].update(mutation)
            with self.subTest(mutation=mutation), self.assertRaises(ValidationError):
                validate_activity_content(content)


class OrderingSchemaTests(SimpleTestCase):
    def test_tres_a_seis_elementos_y_permutacion_completa(self):
        for count in (3, 6):
            content = activity_content("ordenar")
            item = content["items"][0]
            item["elements"] = [{"id": f"e_{i}", "label": f"Paso {i}"} for i in range(count)]
            item["correct_order"] = [f"e_{i}" for i in reversed(range(count))]
            self.assertEqual(len(validate_activity_content(content)["items"][0]["elements"]), count)

    def test_rechaza_cantidades_incompletas_ids_ajenos_y_repeticiones(self):
        for order in (["paso_1", "paso_2"], ["paso_1", "paso_2", "ajeno"],
                      ["paso_1", "paso_2", "paso_2"], ["paso_1", "paso_2", "paso_3", "paso_4"]):
            content = activity_content("ordenar")
            content["items"][0]["correct_order"] = order
            with self.subTest(order=order), self.assertRaises(ValidationError):
                validate_activity_content(content)
        for count in (2, 7):
            content = activity_content("ordenar")
            content["items"][0]["elements"] = [{"id": f"e_{i}", "label": f"Paso {i}"} for i in range(count)]
            with self.subTest(count=count), self.assertRaises(ValidationError):
                validate_activity_content(content)
        content = activity_content("ordenar")
        content["items"][0]["elements"][1]["id"] = "paso_1"
        with self.assertRaises(ValidationError):
            validate_activity_content(content)
