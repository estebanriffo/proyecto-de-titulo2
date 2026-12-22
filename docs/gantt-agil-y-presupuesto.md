# Carta Gantt ágil y presupuesto de inversión y operación

**Antecedente sustituido:** la [revisión de cronograma y presupuesto del 16/12/2026](revision-cronograma-y-presupuesto.md) incorpora las fechas 13/08–16/12, 16 semanas de trabajo y dos de margen, CAPEX por horas nominales y la propuesta de OPEX de piloto. Los valores y el calendario de este archivo se conservan como antecedente de la versión anterior.

Actualización del informe al 15 de diciembre de 2026. Se conserva la tabla resumen de siete ciclos propuesta en `tabla-resumen-sprints.md`. El usuario eligió calcular el desarrollo con **16 semanas, equivalentes a cuatro meses presupuestarios**, y dos desarrolladores a $1.200.000 CLP mensuales cada uno.

## Carta Gantt ágil propuesta

El horizonte de referencia es de 16 semanas relativas: dos semanas de preparación y siete Sprints de dos semanas. Esta replanificación utiliza los mismos ciclos de la tabla resumen; no reconstruye fechas reales ni acredita ceremonias realizadas. Cada Sprint incluye selección del trabajo, diseño, implementación, pruebas, demostración del incremento y retrospectiva. Accesibilidad, seguridad, revisión del contenido y refinamiento se ejecutan durante los ciclos, en lugar de concentrarse al final.

| Trabajo | 1–2 | 3–4 | 5–6 | 7–8 | 9–10 | 11–12 | 13–14 | 15–16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P0. Preparación y backlog | X / H0 | | | | | | | |
| S1. Acceso y perfiles | | X / H1 | | | | | | |
| S2. Actividades y catálogo | | | X / H2 | | | | | |
| S3. Adaptación y resultados | | | | X / H3 | | | | |
| S4. Accesibilidad y tutorial | | | | | X / H4 | | | |
| S5. Creación visual y estabilidad | | | | | | X / H5 | | |
| S6. Soporte | | | | | | | X / H6 | |
| S7. Cursos y progreso | | | | | | | | X / H7 |
| Refinamiento y diseño del siguiente ciclo | X | X | X | X | X | X | X | X |
| Accesibilidad, seguridad y pruebas | X | X | X | X | X | X | X | X |
| Revisión, demostración y retrospectiva | H0 | H1 | H2 | H3 | H4 | H5 | H6 | H7 |

X indica trabajo durante el período; H0–H7 indican hitos al cierre. Las tareas transversales están incluidas en la capacidad de cada ciclo y no representan equipos o meses adicionales.

**Dependencias técnicas.** P0 fija el alcance y la base técnica. S1 habilita identidades y permisos para S2, S4 y S6. S2 aporta actividades y asignaciones a S3. S3 aporta el contrato, el editor y la publicación que S5 amplía con recursos visuales. S7 integra cursos y progreso sobre actividades, resultados y permisos de S1–S3, y comprueba su compatibilidad con S5. S6 requiere también el correo configurado y comprobado en S5. El trabajo especializado de S4 se apoya en correcciones de accesibilidad realizadas desde los primeros ciclos; la accesibilidad no espera hasta S4.

**Ruta crítica de referencia.** Con el mismo equipo de dos desarrolladores y un único Sprint activo, la cadena de capacidad es P0 → S1 → S2 → S3 → S4 → S5 → S6 → S7 → H7: 16 semanas, sin reserva adicional. La cadena técnica principal es P0 → S1 → S2 → S3 → S5 → S7; S4 y S6 ocupan capacidad del equipo, aunque no sean prerrequisitos técnicos de todos los demás módulos. La ruta de referencia combina dependencias y disponibilidad del equipo; no es un cálculo CPM de tareas detalladas ni una duración observada. Un retraso exige reducir o repriorizar alcance, o revisar capacidad y plazo, manteniendo las pruebas y la revisión humana.

**Hitos de entrega.** H0: backlog y criterios de aceptación acordados para la planificación. H1: acceso por rol; H2: actividad controlada y asignación; H3: recorrido de adaptación, publicación revisada y resultados; H4: personalización y tutorial; H5: creación visual estabilizada y pistas docentes; H6: soporte con envío y recepción comprobables; H7: cursos, progreso y demostración integrada del prototipo. La aceptación pedagógica del PIE y la autorización de paso a producción son hitos externos con fecha pendiente, no entregas acreditadas por este calendario.

Fuente: elaboración propia a partir de las SPEC y sus registros de validación. Las fechas de calendario, disponibilidad de la contraparte y estimaciones de cada Sprint deben acordarse antes de adoptar esta replanificación.

## CAPEX — inversión inicial estimada

Base: cuatro meses presupuestarios para cada desarrollador. La equivalencia de cuatro semanas por mes se utiliza solo para presupuestar el horizonte de 16 semanas. Las estaciones de trabajo existentes son aportadas por el equipo y no se contempla su compra en esta estimación. No se agrega un valor de adquisición sin cotización.

| Concepto | Base de cálculo | Inversión estimada (CLP) |
| --- | --- | ---: |
| Desarrollo backend e infraestructura | $1.200.000 al mes × 4 meses | $4.800.000 |
| Desarrollo frontend y actividades web | $1.200.000 al mes × 4 meses | $4.800.000 |
| Licencias de herramientas libres | Sin costo de licencia presupuestado | $0 |
| Total CAPEX estimado | Dos desarrolladores durante cuatro meses | **$9.600.000** |

## OPEX — referencia histórica y costos pendientes

Actualización del 16/12/2026: no existe despliegue ni facturación de nube. Se reemplaza el presupuesto anterior sin respaldo cambiario por una referencia en su moneda original. El costo real anual de nube no está disponible.

| Concepto | Referencia disponible | Estado |
| --- | --- | --- |
| Nube del Anexo 4 | USD 83,56 mensuales × 12 = USD 1.002,72 anuales | Referencia histórica; falta actualizar configuración y cobertura |
| Conversión de nube a CLP | Tipo de cambio y fecha no documentados | Pendiente |
| Dominio web | $9.990 CLP al año | Estimación histórica, por recotizar |
| IA, correo, operación y servicios adicionales | Sin cotización completa | Pendiente |
| OPEX anual real de nube | Sin facturas | No disponible |
| OPEX anual proyectado completo en CLP | Conversión y partidas incompletas | Pendiente |

El primer año será CAPEX de $9.600.000 CLP más doce meses de OPEX, cuyo total permanece pendiente. Los $972.119 CLP de nube, $982.109 CLP de OPEX conocido y $10.582.109 CLP de base del primer año de la versión anterior dejan de ser el presupuesto vigente: no tenían tipo de cambio documentado ni cobertura completa. No representan gasto ejecutado.

La captura de AWS contempla una reserva EC2 a tres años, que no constituye un compromiso aprobado. Se deben recotizar región, capacidad, servicios y consumo, documentar tipo de cambio, fecha e impuestos y evitar doble conteo. La calculadora ofrece estimaciones, no cargos facturados. Véase [modelo institucional y costos](modelo-institucional-y-costos.md) para las fuentes y condiciones.

La asignación de responsabilidad es una propuesta de planificación, no un registro de horas efectivamente trabajadas.
