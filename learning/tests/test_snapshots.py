from copy import deepcopy
from types import SimpleNamespace

from django.test import SimpleTestCase

from adaptations.tests.content_fixtures import activity_content
from learning.snapshots import content_snapshot


def adaptation_for(content, revision=1):
    return SimpleNamespace(content=content, revision=revision, **{
        key: content[key] for key in ("activity_type", "learning_objective", "supports")
    })


class ContentSnapshotTests(SimpleTestCase):
    def test_unidades_de_los_cuatro_formatos(self):
        for kind, count in (("relacionar", 2), ("clasificar", 2), ("elegir", 1), ("ordenar", 1)):
            snapshot = content_snapshot(adaptation_for(activity_content(kind), revision=3))
            with self.subTest(kind=kind):
                self.assertEqual(snapshot["content_revision"], 3)
                self.assertEqual(len(snapshot["unit_manifest"]), count)
                keys = [unit["unit_key"] for unit in snapshot["unit_manifest"]]
                self.assertEqual(len(set(keys)), count)
                self.assertTrue(all(len(key) <= 128 for key in keys))

    def test_hash_estable_ante_orden_de_claves_y_normalizacion(self):
        content = activity_content()
        reordered = dict(reversed(list(content.items())))
        reordered["title"] = "  Animales  "
        self.assertEqual(content_snapshot(adaptation_for(content)), content_snapshot(adaptation_for(reordered)))

    def test_cambio_de_contenido_modifica_hash_sin_mezclar_revisiones(self):
        content = activity_content()
        before = content_snapshot(adaptation_for(content))
        content["items"][0]["prompt"] = "Clasifica cada elemento."
        after = content_snapshot(adaptation_for(content, revision=2))
        self.assertNotEqual(before["content_sha256"], after["content_sha256"])
        self.assertEqual(before["content_revision"], 1)
        self.assertEqual(after["content_revision"], 2)

    def test_manifiesto_no_conserva_textos_soluciones_o_respuestas(self):
        for kind in ("relacionar", "clasificar", "elegir", "ordenar"):
            snapshot = content_snapshot(adaptation_for(activity_content(kind)))
            for unit in snapshot["unit_manifest"]:
                self.assertEqual(set(unit), {"unit_key", "item_id", "element_id", "hint_count"})

    def test_numero_de_pistas_depende_del_apoyo_habilitado(self):
        content = activity_content()
        disabled = content_snapshot(adaptation_for(content))
        self.assertTrue(all(unit["hint_count"] == 0 for unit in disabled["unit_manifest"]))
        content["supports"]["graded_hints"] = True
        content["items"][0]["hints"] = ["Primera pista.", "Segunda pista."]
        enabled = content_snapshot(adaptation_for(content))
        self.assertTrue(all(unit["hint_count"] == 2 for unit in enabled["unit_manifest"]))

    def test_claves_de_longitud_maxima_sin_colisiones_entre_items(self):
        content = activity_content()
        item = content["items"][0]
        item["id"] = "a" * 40
        item["elements"][0]["id"] = "b" * 40
        item["solution_categories"][0]["element_id"] = "b" * 40
        second = deepcopy(item)
        second["id"] = "c" * 40
        content["items"].append(second)
        keys = [unit["unit_key"] for unit in content_snapshot(adaptation_for(content))["unit_manifest"]]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(max(map(len, keys)), 81)
