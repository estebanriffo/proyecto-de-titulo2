# Verificación antes de subir la preparación de AWS

La rama `codex/preparacion-aws-learner-lab` consolida las mejoras locales del
prototipo, la SPEC 12 de cursos, progreso estudiantil, correcciones y evidencias
de las pruebas, y la preparación para una instalación nueva en Learner Lab.

## Resultado de las comprobaciones

| Comprobación | Resultado observado |
| --- | --- |
| Suite Django completa con PostgreSQL, configuración QA separada | 705 pruebas correctas, 288,452 segundos; base temporal eliminada al terminar |
| Suites JavaScript de cuentas, actividades, adaptaciones, cursos, aprendizaje y soporte | 18 archivos correctos |
| Paquete de Godot e invariantes del perfil HTTPS | 15 pruebas correctas con unittest |
| Dependencias Python instaladas | `pip check` sin incompatibilidades |
| Configuración del perfil con credenciales ficticias | Sin errores; dos advertencias HSTS intencionales W005/W021, explicadas en la guía |
| `collectstatic` con perfil de despliegue y destino QA aislado | Correcto, sin conexión a la base de datos |
| Caddyfile | Adaptación y validación correctas con Caddy 2.11.9 local; no se inició un sitio público |
| Paquete real de plantillas | 20 archivos instalados en un destino privado de prueba, hashes coincidentes |
| Revisión de publicación | Sin coincidencias de secretos del `.env` local ni patrones de claves reales en los archivos seleccionados |
| Formato de cambios | `git diff --check` correcto |

Las comprobaciones se ejecutaron en Windows con Python 3.14.4. No se afirma que
la instalación Ubuntu, las unidades systemd, DNS, emisión de certificados,
permisos de AWS o conectividad externa hayan sido probados en EC2. La
[guía del laboratorio](despliegue-aws-learner-lab.md) indica esa validación pendiente.

## Contenido compartido

Se publica código, migraciones, pruebas, plantillas de interfaz, documentación y
el paquete de las dos exportaciones Godot vigentes. Los archivos privados de QA
y los informes detallados permanecen locales; los resúmenes documentados se
incluyen sin cookies ni claves. Las cuentas, sesiones y registros de progreso
de la instalación de desarrollo no se transfieren a GitHub.

Se mantienen fuera `.env`, credenciales AWS/Resend/Gemini, entornos virtuales,
materiales cargados, respaldos, archivos privados y configuración del editor.
Los tres archivos de entrega local `Manual_de_inicio.pdf`, `Preparar_entrega.py`
y `Requisitos_y_entrega.txt` se conservan en el PC sin incluirlos en este commit.

No se creó infraestructura AWS en esta preparación. La guía utiliza EC2 con
almacenamiento persistente y servicios locales para una demostración adulta;
las metas de producción del colegio y la validación pedagógica siguen separadas.
