from django.urls import reverse
from activities.models import Activity
from learning.models import StudentActivityRun
from .test_analysis_pipeline import PipelineFixture


class CatalogueIntegrationTests(PipelineFixture):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.teacher)

    def test_inicio_y_catalogo_conectan_materiales_y_resultados_compatibles(self):
        response = self.client.get(reverse("accounts:authorized"))
        self.assertContains(response, reverse("adaptations:list"))
        self.assertContains(response, reverse("learning:results"))
        response = self.client.get(reverse("activities:manage"))
        self.assertContains(response, "Compatible con el registro de resultados.")
        self.assertContains(response, "?activity="+str(self.activity.pk))

    def test_filtrar_actividad_limita_ejecuciones_e_informes_sin_mezclar_evidencias(self):
        report, _ = self.report_with_answers()
        other, _ = self.publication()
        foreign_run = self.completed_run(activity=other)
        response = self.client.get(reverse("learning:results"), {"activity": self.activity.pk})
        self.assertEqual(response.context["selected_activity"].pk, self.activity.pk)
        self.assertIn(report.pk, [item.pk for item in response.context["reports"]])
        self.assertNotIn(foreign_run.pk, [item.pk for item in response.context["page"]])

    def test_filtro_ajeno_y_uuid_invalido_devuelven_404(self):
        self.client.force_login(self.other)
        for identifier in (self.activity.pk, "invalido"):
            self.assertEqual(self.client.get(reverse("learning:results"), {"activity": identifier}).status_code, 404)

    def test_actividad_habitual_declara_incompatibilidad_y_no_inventa_metricas(self):
        legacy = Activity.objects.create(owner=self.teacher, title="Actividad habitual ficticia", entrypoint="index.html", is_active=True)
        legacy.students.add(self.student)
        response = self.client.get(reverse("activities:manage"))
        self.assertContains(response, "No compatible con el registro de resultados.")
        self.assertNotContains(response, "?activity="+str(legacy.pk))
        response = self.client.get(reverse("learning:results"), {"activity": legacy.pk})
        self.assertContains(response, "No se generan métricas ni informes")
        self.assertEqual(response.context["page"].paginator.count, 0)
        self.client.force_login(self.student)
        before = StudentActivityRun.objects.count()
        self.assertContains(self.client.get(reverse("activities:play", args=[legacy.pk])), "No se guardan intentos")
        self.assertEqual(StudentActivityRun.objects.count(), before)

    def test_estudiante_accede_a_su_progreso_sin_habilitar_resultados_docentes(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("accounts:authorized"))
        self.assertContains(response, "Mi progreso")
        self.assertContains(response, reverse("accounts:progress"))
        progress = self.client.get(reverse("accounts:progress"))
        self.assertContains(progress, "Tus prácticas recientes")
        self.assertNotContains(progress, "solo contiene su tutorial")
        self.assertNotContains(response, reverse("learning:results"))
        self.assertNotContains(response, reverse("adaptations:list"))
        response = self.client.get(reverse("activities:list"))
        self.assertContains(response, "Compatible con el registro de resultados.")
        self.assertNotContains(response, "Ver resultados")
