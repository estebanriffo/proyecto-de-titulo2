# Revisión de duración, cronograma y presupuesto académico

Actualización: 16 de diciembre de 2026. Sustituye la planificación relativa de 16 semanas sin fechas y el CAPEX por meses completos de las versiones anteriores. Fechas indicadas por el responsable: inicio 13/08/2026 y entrega 16/12/2026. Se mantienen **16 semanas de trabajo**, por instrucción expresa, dentro de una ventana calendario de 18 semanas.

## 1.2 Duración y cronograma

El proyecto se organiza en ocho Sprints de dos semanas, del 13 de agosto al 2 de diciembre de 2026. Cada Sprint entrega una funcionalidad utilizable e incluye refinamiento, diseño, implementación, pruebas, revisión del incremento y retrospectiva. Las semanas 17 y 18, del 3 al 16 de diciembre, constituyen margen para observaciones y entrega académica; no agregan dos semanas de dedicación completa al CAPEX. Si su uso exige trabajo que exceda las horas presupuestadas, debe actualizarse la estimación o reducirse el alcance.

Los incrementos se desarrollan por recorridos completos del usuario. La accesibilidad, la seguridad y la revisión pedagógica se verifican en cada ciclo. El calendario no separa una fase extensa de análisis, otra de programación y una única fase final de pruebas. El backlog se refina al menos una vez por semana; el trabajo prioritario del ciclo siguiente puede cambiar a partir de la demostración, conservando las dependencias técnicas y los criterios de calidad. La participación y aprobación de la contraparte deben documentarse cuando ocurran.

La Carta Gantt representa una planificación académica de referencia con fechas de inicio y entrega confirmadas; las fechas intermedias son propuestas, no registros de ejecución ni aprobaciones retrospectivas. La tabla previa de siete ciclos resume entregas observadas del repositorio y no debe interpretarse como siete Sprints celebrados ni como el calendario de esta replanificación de ocho Sprints.

| Ciclo | Semanas de calendario | Inicio | Cierre e hito propuesto | Incremento utilizable | Dependencias técnicas |
| --- | --- | --- | --- | --- | --- |
| S1 | 1–2 | 13/08/2026 | 26/08/2026 — H1 | Acceso por invitación y rol, con una primera actividad de prueba | Base del proyecto |
| S2 | 3–4 | 27/08/2026 | 09/09/2026 — H2 | Catálogo y asignación de actividades a un alumno autorizado | S1 |
| S3 | 5–6 | 10/09/2026 | 23/09/2026 — H3 | Material docente, adaptación, revisión y publicación de un borrador | S2 |
| S4 | 7–8 | 24/09/2026 | 07/10/2026 — H4 | Resultados con permisos, preferencias accesibles y tutorial del recorrido | S1 y S3 |
| S5 | 9–10 | 08/10/2026 | 21/10/2026 — H5 | Creación con figuras, pistas revisadas e invitaciones estabilizadas | S3 |
| S6 | 11–12 | 22/10/2026 | 04/11/2026 — H6 | Soporte con categorías, imagen y envío de correo comprobable | S1 y S5 |
| S7 | 13–14 | 05/11/2026 | 18/11/2026 — H7 | Cursos, asignación colectiva y progreso del alumno | S2, S4 y S5 |
| S8 | 15–16 | 19/11/2026 | 02/12/2026 — H8 | Correcciones integradas, preparación operativa, ensayo de recuperación y documentación | S4, S6 y S7 |
| Margen de entrega | 17–18 | 03/12/2026 | 16/12/2026 — H9 | Atención de observaciones dentro de la capacidad disponible y entrega académica | S8 |

Esteban Riffo es responsable de backend, persistencia, permisos e integraciones. Cristóbal Iturriaga es responsable de interfaz y recursos Godot. Ambos participan en pruebas, revisión e integración. Cada demostración H1–H8 ocurre al cierre del Sprint indicado; H9 corresponde a la entrega del 16/12/2026. La aprobación pedagógica y el pase a producción requieren validación institucional y no se dan por obtenidos por cumplir una fecha.

**Ruta de entrega condicionada por capacidad:** S1 → S2 → S3 → S4 → S5 → S6 → S7 → S8 = 16 semanas de trabajo. Aunque algunas dependencias técnicas permiten paralelismo, se planifica un único Sprint activo con los mismos dos integrantes; las tareas transversales usan esa misma capacidad. Entre el término planificado del desarrollo y H9 existe un margen global de dos semanas. Un retraso de una semana consume una semana de ese margen; uno superior a dos semanas pone en riesgo la entrega, salvo reducción de alcance o ajuste explícito de capacidad. Se trata de una ruta crítica de referencia con restricción de recursos, no de holguras CPM medidas de cada tarea.

## 2. Costo de desarrollo del proyecto — CAPEX

El usuario solicitó valorizar la dedicación equivalente a una jornada ordinaria en Chile durante 16 semanas. Para agosto–diciembre de 2026 se adopta una base de **42 horas semanales**, de acuerdo con la reducción vigente desde el 26/04/2026 informada por la Dirección del Trabajo. Es una referencia de capacidad para presupuestar, no una declaración de vínculo laboral ni una bitácora de horas efectivas.

Horas nominales por integrante: **42 × 16 = 672 horas-profesional**. Total del equipo: **1.344 horas**. Esta capacidad bruta no descuenta feriados, ausencias ni otras obligaciones académicas, y no equivale a 1.344 horas productivas acreditadas. Las reuniones, pruebas, documentación y despliegue inicial están dentro de la misma bolsa, sin duplicarlas como personal adicional.

Se conserva la referencia académica original de $1.200.000 CLP mensuales por profesional, sin presentarla como cotización de mercado ni remuneración pagada. Para convertirla a una tarifa presupuestaria por hora se usa una equivalencia anual consistente: **42 × 52 ÷ 12 = 182 horas nominales mensuales**; **$1.200.000 ÷ 182 = $6.593,406593… CLP por hora**. Es una equivalencia de costos, no una fórmula legal de liquidación de remuneraciones. El cálculo conserva la precisión y redondea los importes finales al peso.

| Concepto | Semanas | Horas por semana | Horas-profesional | Tarifa referencial (CLP/h) | Costo valorizado (CLP) |
| --- | ---: | ---: | ---: | --- | ---: |
| Esteban Riffo — backend e integración | 16 | 42 | 672 | $1.200.000 ÷ 182 | $4.430.769 |
| Cristóbal Iturriaga — frontend y Godot | 16 | 42 | 672 | $1.200.000 ÷ 182 | $4.430.769 |
| Licencias de herramientas libres | — | — | — | Sin compra de licencia prevista | $0 |
| **Total CAPEX estimado** | | | **1.344** | | **$8.861.538** |

El CAPEX corresponde a una valorización única del desarrollo académico. No implica que el colegio pague estos honorarios ni que deba financiar sueldos durante doce meses. Los equipos propios se consideran aportados, sin compra ni valor de adquisición inventado. Para determinar costo ejecutado deben sustituirse las horas nominales por registros de trabajo y gastos acreditados.

## 3. Costo operativo mensual y anual en producción — OPEX

Se adopta como escenario de piloto la propuesta de `propuesta-opex-piloto.md`: AWS Lightsail para aplicación y PostgreSQL administrado privado y cifrado, CloudFront para distribución y protección, almacenamiento y respaldos, monitoreo, secretos, correo e IA solo para tareas docentes e interpretación de resultados. Elegir Lightsail en lugar de EC2/RDS es una alternativa de implementación para mantener N-capas con menor complejidad operativa; sigue pendiente de validación y despliegue.

Supuestos del piloto: hasta 100 alumnos registrados, 10 docentes, unas 20 sesiones simultáneas, 20 GB de archivos, 100 GB de distribución al mes y unas 200 solicitudes mensuales de IA. Son parámetros de presupuesto, no capacidad ni consumos comprobados. El objetivo general de probar 100 usuarios simultáneos requiere validación y puede exigir ampliar recursos.

La tabla usa **$1.000 CLP/USD como supuesto ilustrativo**, no como tipo de cambio observado o vigente verificado. Debe actualizarse con una referencia fechada antes de contratar. Los montos no incluyen impuestos o comisiones que resulten aplicables. Las provisiones no son tarifas planas ni límites automáticos de facturación.

| Partida | Mensual equivalente (CLP) | Anual, 12 meses (CLP) |
| --- | ---: | ---: |
| AWS Lightsail aplicación — USD 24/mes | $24.000,00 | $288.000 |
| PostgreSQL privado y cifrado — USD 30/mes | $30.000,00 | $360.000 |
| CloudFront Pro: CDN, WAF, DNS y TLS — USD 15/mes | $15.000,00 | $180.000 |
| Provisión para S3 y operaciones de archivos — USD 5/mes | $5.000,00 | $60.000 |
| Provisión para respaldos adicionales — USD 5/mes | $5.000,00 | $60.000 |
| Provisión para monitoreo de aplicación — USD 5/mes | $5.000,00 | $60.000 |
| Provisión para secretos — USD 2/mes | $2.000,00 | $24.000 |
| Provisión para API de Gemini — USD 10/mes | $10.000,00 | $120.000 |
| Resend Free dentro de sus límites | $0,00 | $0 |
| Subtotal de servicios — USD 96/mes | $96.000,00 | $1.152.000 |
| Contingencia del 15 % sobre servicios | $14.400,00 | $172.800 |
| Dominio .cl NIC Chile | $832,50 | $9.990 |
| Mantenimiento: 4 h/mes × $15.000 CLP/h, propuesto | $60.000,00 | $720.000 |
| **Total OPEX con mantenimiento y contingencia** | **$171.232,50** | **$2.054.790** |

Las tarifas de aplicación, base de datos y CloudFront son referencias publicadas; almacenamiento, respaldos, monitoreo, secretos e IA son provisiones que deben ajustarse al consumo. El respaldo automático de PostgreSQL y los servicios incluidos en CloudFront no se cobran nuevamente en otras partidas. El dominio se contrata por año: el valor mensual es un promedio. Resend Free contempla hasta 3.000 correos mensuales y 100 diarios; un mayor volumen exige escalonar invitaciones o revisar el plan.

El gasto externo presupuestado, si el mantenimiento se aporta institucionalmente, es **$1.334.790 CLP anuales**, equivalente a **$111.232,50 mensuales** con contingencia. El trabajo de mantenimiento sigue siendo necesario aunque se informe como aporte valorizado. No incluye desarrollo de nuevas funcionalidades ni soporte permanente. El presupuesto no incorpora pagos personales de alumnos o docentes ni presume una contratación de Google Workspace.

La viabilidad se evalúa comparando ese desembolso con el presupuesto que autorice el colegio y revisando consumo real tras el primer mes. No puede afirmarse asequibilidad institucional sin conocer ese presupuesto. La configuración inicial no incorpora alta disponibilidad y no demuestra por sí sola disponibilidad, concurrencia ni RTO. Los costos reales se determinarán mediante facturación; la habilitación del proveedor de IA mantiene pendientes las condiciones institucionales y de privacidad ya identificadas.

## Fuentes y trazabilidad

- Fechas 13/08–16/12/2026, 16 semanas de trabajo y referencia a jornada normal: instrucciones del responsable del proyecto del 16/12/2026.
- Referencia de $1.200.000 CLP mensuales: presupuesto original del informe; no tarifa de mercado validada.
- [Dirección del Trabajo: reducción de jornada a 42 horas desde el 26/04/2026](https://dt.gob.cl/portal/1626/w3-article-129222.html).
- [AWS Lightsail: precios](https://aws.amazon.com/lightsail/pricing/).
- [CloudFront: precios y servicios del plan](https://aws.amazon.com/cloudfront/pricing/).
- [NIC Chile: dominio .cl por un año](https://www.nic.cl/dominios/tarifas.html).
- [Resend: planes y límites](https://resend.com/pricing).
- [Propuesta detallada de OPEX y fuentes adicionales](propuesta-opex-piloto.md).

Los ocho Sprints y sus fechas intermedias son una planificación explicativa propuesta, sin atribuir ceremonias ni validaciones realizadas. El informe y el libro nuevos identifican esta revisión como base vigente del cronograma y presupuesto; las versiones entregadas anteriormente se conservan como antecedentes.
