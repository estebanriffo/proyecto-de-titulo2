# Modelo institucional de acceso, despliegue y costos

Actualización: 16 de diciembre de 2026. Sustituye las conclusiones presupuestarias anteriores que presentaban $972.119 CLP de nube y $982.109 CLP de OPEX conocido sin un tipo de cambio documentado. El colegio no ha confirmado su proveedor de identidad y el proyecto aún no tiene despliegue ni facturas de nube, según lo informado por el responsable del proyecto.

## Operación institucional

Aprendo a mi Ritmo se plantea como una herramienta del equipo PIE del Colegio Mary Ward. El acceso de alumnos y docentes depende de su habilitación institucional y de sus cursos; no requiere pagos ni contrataciones personales. La institución deberá acordar quién administra el dominio, las identidades, la infraestructura, el presupuesto y el soporte. No se atribuye al colegio una contratación o aprobación que todavía no existe.

| Componente | Estado comprobable | Definición para el despliegue |
| --- | --- | --- |
| Identidad | Django/allauth, correo y contraseña, invitaciones y correo verificado; registro público cerrado | Confirmar proveedor, dominio y responsable institucional antes de habilitar SSO |
| Permisos | Roles y autorización por recurso y curso en el servidor | Conservarlos al integrar la identidad externa |
| Inicio de sesión institucional | No implementado ni configurado | OpenID Connect sobre OAuth 2.0, condicionado al proveedor confirmado |
| Infraestructura | Desarrollo y pruebas locales; sin facturas de nube | Arquitectura N-capas en AWS propuesta, sujeta a dimensionamiento y cotización |
| Eliminación de cuenta (HU-09) | Flujo de autoservicio pendiente | Confirmación por correo y tratamiento documentado de los datos; no elimina la identidad institucional |

## Integración de identidad propuesta

Si el colegio confirma Google Workspace for Education, registrar un cliente web OIDC institucional con URL de retorno HTTPS. Utilizar flujo de código con intercambio en Django; validar firma, emisor, audiencia, vencimiento, `state` y `nonce`. Identificar la cuenta mediante emisor y `sub`, no solo por correo. Solicitar `openid email`; añadir `profile` únicamente si resulta necesario. Validar el dominio permitido en la declaración `hd`: el parámetro enviado como sugerencia y el sufijo del correo no bastan. Google documenta estas propiedades en su [guía de OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect).

La autorización seguirá siendo local: solo cuentas previamente habilitadas mediante invitación o un procedimiento institucional acordado podrán acceder a recursos protegidos. El dominio no otorga el rol docente ni administrador. Vincular una cuenta local existente exigirá verificar ambas identidades, evitando enlaces automáticos solo por coincidencia de correo. Las contraseñas institucionales permanecerán en el proveedor; Django conservará el identificador externo, los datos mínimos acordados y su propia sesión protegida. La baja institucional requerirá un procedimiento para deshabilitar el acceso local e invalidar sesiones; no se presume sincronización automática.

Si el colegio utiliza otro proveedor compatible, se definirá su configuración OIDC; si no dispone de él, se mantendrá el acceso por invitación, correo verificado y contraseña local mientras se acuerda una alternativa. La recuperación de contraseña institucional se realizará en su proveedor; la local seguirá el flujo de allauth. Antes de implementar: confirmar proveedor y dominio, administrador autorizado, política de altas/bajas y uso por estudiantes, entorno de prueba y URL definitiva. No se habilitan integraciones con Drive, Gmail o Classroom por este inicio de sesión.

## HU-09 revisada

Como usuario, necesito solicitar la eliminación de mi cuenta de la plataforma. El flujo previsto exige confirmación por correo, revoca el acceso y las sesiones y ejecuta el tratamiento de datos según una política de conservación acordada. Se deberá explicar qué se elimina y qué se conserva, con su fundamento y plazo, antes de confirmar. No modifica ni elimina la cuenta del colegio en el proveedor de identidad. Este flujo sigue pendiente de implementación; no equivale a desactivar una actividad.

## Despliegue propuesto

Se conserva N-capas: navegador y actividades web, Django/DRF, PostgreSQL privado. AWS, S3/CDN, WAF y gestión de secretos son decisiones previstas; no servicios actualmente desplegados. Deben definirse región, capacidad, almacenamiento, transferencia, respaldos, monitoreo y recuperación, sin suponer cumplimiento de disponibilidad o concurrencia por el solo diseño. La cuenta de nube y los responsables operativos y de pago deben acordarse institucionalmente. Las claves de IA y correo permanecerán en el servidor. La integración de identidad no resuelve las condiciones de uso del proveedor de IA.

## CAPEX y OPEX

Revisión vigente del 16/12/2026: el CAPEX se valoriza por horas nominales, con 16 semanas de trabajo y una base de 42 h semanales por integrante. Conservando la referencia de $1.200.000 CLP mensuales, convertida mediante 182 h nominales al mes, resulta un total estimado de $8.861.538 CLP. Sustituye la equivalencia anterior de cuatro meses completos y $9.600.000 CLP; no acredita gasto ejecutado. Véase [revisión de cronograma y presupuesto](revision-cronograma-y-presupuesto.md).

| Partida | Base disponible | Tratamiento actualizado |
| --- | --- | --- |
| Nube | Captura del Anexo 4: USD 83,56 al mes; USD 1.002,72 por 12 meses | Referencia histórica, no costo real ni cotización actualizada |
| Conversión de nube a CLP | Sin tipo de cambio ni fecha documentados | Pendiente; no conservar la conversión anterior como costo validado |
| Dominio | Estimación histórica de $9.990 CLP al año | Pendiente de recotizar; no acredita un pago |
| IA, correo, operación y servicios adicionales | Sin cotización completa | Pendiente; un cupo gratuito no asegura costo anual cero |
| OPEX anual real de nube | Sin despliegue ni facturas | No disponible; no se registra como cero |
| OPEX anual proyectado completo y primer año | Partidas y conversión pendientes | Pendientes de determinar |

La captura de AWS contiene una reserva EC2 a tres años: no se asume ese compromiso como aprobado. Verificar que la nueva cotización incluya cómputo, base de datos, almacenamiento, transferencia, CDN, WAF, DNS, copias de seguridad, monitoreo y secretos, evitando doble conteo. Registrar configuración, región, período, moneda, tipo de cambio con fecha, impuestos y compromisos. No atribuir los USD 83,56 a una arquitectura completa sin comprobar la cobertura de la estimación.

La proyección de nube en pesos será USD mensuales × 12 × tipo de cambio documentado, antes de impuestos y diferencias de alcance. El Excel deja la conversión vacía y los totales pendientes hasta completar sus entradas. Los datos del escenario son estimaciones; para obtener un OPEX real anual se deberán conciliar doce meses de cargos facturados, consumos y créditos. Una anualización de pocos meses deberá rotularse como proyección. [AWS distingue expresamente las estimaciones del costo efectivo e indica que no incluyen impuestos](https://docs.aws.amazon.com/cost-management/latest/userguide/pricing-calculator.html).

Fuentes: informe original, Anexo 4 y Plan de recursos; confirmaciones del responsable del proyecto del 16/12/2026; configuración actual de Django/allauth en `config/settings.py`. Esta actualización es documental y presupuestaria: no habilita SSO ni despliega servicios.

La revisión propone además un OPEX de piloto de $2.054.790 CLP anuales con mantenimiento y contingencia, o $1.334.790 de desembolso externo si el mantenimiento se aporta. Usa un tipo de cambio ilustrativo de $1.000 CLP/USD y no constituye costo real ni contratación aprobada. El costo real y el presupuesto institucional definitivo siguen pendientes.
