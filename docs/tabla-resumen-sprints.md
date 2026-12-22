# Tabla resumen de Sprints, Historias de Usuario e incrementos

**Corte documental: 15 de diciembre de 2026.** Ubicación sugerida en el informe: sección 6.2, «Duración y cronograma».

La siguiente tabla organiza retrospectivamente las entregas técnicas en siete ciclos propuestos de Sprint. Conserva los identificadores 01–14 del levantamiento de Historias de Usuario del informe. No se encontraron actas ni fechas de apertura y cierre que permitan acreditar estos ciclos como Sprints ejecutados; su numeración es una agrupación documental y no equivale a la numeración de las SPEC. La duración de dos a tres semanas corresponde a la planificación metodológica del informe, no a una duración comprobada de estas entregas.

| Sprint propuesto | Historias de Usuario relacionadas | Incremento entregado y verificable | Alcance y trazabilidad |
| --- | --- | --- | --- |
| 1. Acceso | HU-01: Como usuario, quiero crear mi cuenta para acceder. HU-02: Quiero iniciar sesión para usar las funciones autorizadas. HU-14: Quiero recuperar mi contraseña para restablecer el acceso. | Cuentas por invitación, verificación de correo, inicio y cierre de sesión, recuperación de contraseña e inicio diferenciado para alumno, docente y administrador. | SPEC 01–02. HU-01 ajustada: registro mediante invitación, sin inscripción pública. El recorrido de bienvenida y creación de contraseña se refuerza en el ciclo 5. |
| 2. Actividades | HU-03: Como docente, quiero gestionar contenido para mantener las actividades. HU-04: Como usuario, quiero buscar actividades por categorías para encontrarlas con facilidad. | Carga y publicación controlada de paquetes Godot Web, revisión docente, asignación individual y catálogo visible según los permisos del estudiante. | SPEC 03. Cobertura parcial de HU-03 y HU-04: el catálogo autorizado está disponible; la búsqueda y los filtros por categorías de HU-04 quedan pendientes. No se acredita la entrega de tres actividades validadas por el PIE. |
| 3. Adaptación y resultados | HU-10: Como docente, quiero adaptar contenido con IA para preparar actividades revisables. HU-11: Como usuario, quiero consultar mi seguimiento para conocer los avances. | Preparación de Word, generación de borradores con Gemini, editor de cuatro formatos, rúbrica y publicación humana. Evaluación en el servidor, registro de intentos e informes docentes con métricas e interpretación de IA revisable. | SPEC 04. HU-10 se orienta al apoyo docente. HU-11 tiene cobertura parcial: el registro no acredita tiempo activo, preferencias por áreas ni todos los porcentajes solicitados originalmente. |
| 4. Accesibilidad y orientación | HU-06: Como usuario, quiero personalizar la interfaz para usarla según mis preferencias. HU-07: Quiero escuchar textos e instrucciones para facilitar su comprensión. HU-08: Quiero un tutorial para conocer las funciones. | Preferencias de tipografía, tamaño, colores, contraste y volumen; lectura en voz alta y tutorial contextual por cuenta y página. Ayudas de teclado y foco en la interfaz. | SPEC 05, SPEC 06 de interfaz SENADIS y SPEC 07. Implementación técnica local; no acredita conformidad integral con WCAG ni validación pedagógica institucional. |
| 5. Creación y estabilización | HU-01: Acceder mediante una invitación. HU-03: Corregir y publicar contenido. HU-10: Adaptar material con revisión humana. | Invitaciones mediante Resend y bienvenida que exige crear contraseña. Extracción de texto de Word o preparación de PDF para IA. Imágenes privadas, fichas y secuencias en cuatro formatos; recorrido guiado, vista previa y errores accionables. Pistas revisadas tras tres fallos en la misma unidad. | SPEC 06 de pistas y SPEC 08–10. El chat estudiantil se retira por cambio de alcance. El PDF se prepara desde Word; no se acredita adaptación de cualquier documento. Duplicar y eliminar ejercicios se pospone. |
| 6. Soporte | HU-05: Como usuario, quiero comunicarme con el personal para informar errores, consultas o sugerencias. | Formulario para cuentas verificadas con categoría, mensaje y una imagen PNG, JPG o WebP de hasta 5 MiB; confirmación accesible y correo mediante Resend. Envío y recepción reales comprobados con datos ficticios. | SPEC 11. Disponible para alumnos, docentes y administradores. Buzón de pruebas; configuración institucional y operación en producción pendientes. |
| 7. Cursos y progreso | HU-13: Como docente, quiero reunir alumnos para asignar actividades y acompañar su aprendizaje. HU-11: Como alumno, quiero consultar mi progreso para ver mis prácticas. | Cursos con un docente responsable, selección de alumnos registrados por correo, pertenencia a varios cursos y asignación colectiva o individual. Mi progreso muestra prácticas autorizadas, partes resueltas y estado; permite continuar o repetir. | SPEC 12 y corrección de Mi progreso. HU-13 ajustada: incorporación por el docente, sin aceptación de invitación al curso por el alumno. HU-11 continúa parcial. Implementación local aún sin publicar en GitHub al corte. |

**Historias pendientes:** HU-09, eliminación de cuenta confirmada por correo, y HU-12, acceso público a tres actividades fijas sin persistencia de visitantes. Tampoco se consideran entregados los criterios pendientes de las historias con cobertura parcial.

**Evidencia y límites:** la documentación más reciente registra 668 pruebas Django correctas en PostgreSQL y 16 archivos de pruebas JavaScript, además de recorridos locales en navegador. Esta evidencia no constituye aceptación del PIE, validación con menores ni despliegue productivo. No se asignan fechas, puntos de historia, velocidad, ceremonias o aprobaciones que no estén documentados.

**Fuente:** elaboración propia a partir del levantamiento de Historias de Usuario del informe, las SPEC 01–12 y los registros de validación del repositorio. Las dos SPEC 06 existentes se distinguen por su título.

## Referencias internas

- [SPEC 01: autenticación por invitación](../specs/01-autenticacion-por-invitacion.md).
- [SPEC 02: inicio por rol](../specs/02-pagina-principal-por-rol.md).
- [SPEC 03: actividades de Godot](../specs/03-actividades-de-godot.md).
- [Validación de SPEC 04](validacion-spec04.md).
- [SPEC 05: personalización](../specs/05-funciones-de-personalizacion.md).
- [Validación de interfaz SENADIS](validacion-spec06-senadis.md).
- [SPEC 06: pistas docentes](../specs/06-pistas-docentes-tras-tres-intentos.md).
- [SPEC 07: tutorial](../specs/07-tutorial.md).
- [SPEC 08: configuración y pruebas](spec-08-configuracion-y-pruebas.md).
- [Validación de SPEC 09](spec-09-validacion.md).
- [Validación de SPEC 10](spec-10-validacion.md).
- [Validación de SPEC 11](spec-11-validacion.md).
- [Validación de SPEC 12](spec-12-validacion.md).
- [Corrección de Mi progreso](mi-progreso-del-alumno.md).
