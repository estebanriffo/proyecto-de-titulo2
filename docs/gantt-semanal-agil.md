# Gantt ágil semanal con responsables y dependencias

**Antecedente sustituido:** la [revisión de cronograma y presupuesto del 16/12/2026](revision-cronograma-y-presupuesto.md) incorpora las fechas 13/08–16/12, 16 semanas de trabajo y dos de margen, CAPEX por horas nominales y la propuesta de OPEX de piloto. Los valores y el calendario de este archivo se conservan como antecedente de la versión anterior.

Replanificación propuesta de 16 semanas relativas: dos de preparación y siete Sprints de dos semanas. No representa un calendario real ejecutado. La fecha de inicio debe confirmarse; no se reutiliza el intervalo 13/08–26/11 porque sus extremos distan 15 semanas y no identifican inequívocamente 16 semanas completas.

La asignación de responsabilidad es una propuesta basada en los roles del equipo: Esteban Riffo, backend y datos; Cristóbal Iturriaga, frontend y recursos Godot. Ambos coordinan los incrementos. La revisión pedagógica corresponde a la contraparte PIE, con disponibilidad y fecha por acordar.

| Ciclo | Semanas | Responsables propuestos | Dependencias técnicas | Hito de cierre |
| --- | --- | --- | --- | --- |
| P0. Preparación y backlog | 1–2 | Esteban y Cristóbal | Sin predecesor | H0: base técnica y backlog |
| S1. Acceso y perfiles | 3–4 | Esteban y Cristóbal | P0 | H1: acceso por rol |
| S2. Actividades y catálogo | 5–6 | Esteban y Cristóbal | S1 | H2: actividad controlada y asignada |
| S3. Adaptación y resultados | 7–8 | Esteban y Cristóbal | S2 | H3: adaptación, revisión, publicación y resultados |
| S4. Accesibilidad y tutorial | 9–10 | Esteban y Cristóbal | S1 | H4: preferencias y orientación |
| S5. Creación visual y estabilidad | 11–12 | Esteban y Cristóbal | S3 | H5: figuras, pistas e invitaciones estabilizadas |
| S6. Soporte | 13–14 | Esteban y Cristóbal | S1 y S5 | H6: soporte con envío y recepción comprobables |
| S7. Cursos y progreso | 15–16 | Esteban y Cristóbal | S1, S2, S3 y S5 | H7: prototipo integrado y documentación |

El backend y los datos, la interfaz y Godot, las pruebas y la accesibilidad se trabajan durante los Sprints. El refinamiento prepara el siguiente ciclo. Cada ciclo incluye diseño, implementación, pruebas, demostración y retrospectiva. Las filas transversales consumen la capacidad de los mismos desarrolladores; no añaden personal ni meses al CAPEX.

La cadena técnica principal es **P0 → S1 → S2 → S3 → S5 → S7**. Con un único Sprint activo y capacidad compartida, la secuencia de referencia completa es **P0 → S1 → S2 → S3 → S4 → S5 → S6 → S7 → H7**, sin reserva adicional. Esta secuencia condiciona el plazo de 16 semanas bajo esos supuestos; no sustituye un cálculo CPM con duraciones y holguras de tareas detalladas.

La aceptación pedagógica y el pase a producción son hitos externos pendientes. No se representan como aprobaciones obtenidas ni como tareas cerradas dentro del calendario.

El informe conserva la tabla resumen de Historias de Usuario e incrementos y el CAPEX estimado de $9.600.000 CLP. Actualización del 16/12/2026: el OPEX completo y el presupuesto del primer año permanecen pendientes; la nube conserva solo su referencia histórica de USD 83,56 mensuales. No hay despliegue ni facturas. Véase [modelo institucional y costos](modelo-institucional-y-costos.md).
