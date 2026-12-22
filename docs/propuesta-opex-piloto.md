# Propuesta de OPEX para el piloto de Aprendo a mi Ritmo

Fecha de consulta: 16 de diciembre de 2026. Estado: propuesta presupuestaria para revisar; no constituye gasto real, cotización cerrada ni aprobación del colegio. Complementa `modelo-institucional-y-costos.md` sin sustituir el informe entregado.

## Escenario y alcance

Se propone un piloto institucional durante doce meses, con hasta 100 alumnos y 10 docentes habilitados y unas 20 sesiones simultáneas como hipótesis de dimensionamiento. Estos valores sirven para presupuestar, no acreditan capacidad ni describen una matrícula confirmada. El objetivo general de validar 100 usuarios simultáneos permanece pendiente de pruebas y podría requerir ampliar recursos.

La propuesta mantiene AWS y la arquitectura N-capas, y plantea Lightsail como alternativa económica a la combinación EC2/RDS del diseño original. Las capas siguen siendo navegador, Django/DRF y PostgreSQL separado. El cambio de productos de infraestructura se propone para el piloto; no se considera implementado ni aprobado. Se usa us-east-1 como región de referencia, sujeta a disponibilidad de planes, latencia desde el colegio y decisión institucional sobre alojamiento de datos.

El servidor de aplicación alojaría Django, el trabajador existente de informes y el conversor LibreOffice, con concurrencia acotada. No se añade Redis, Kubernetes ni otro servidor de IA al presupuesto: la inferencia continuaría mediante API. Se asume un máximo inicial de 20 GB de archivos, 100 GB de distribución mensual y alrededor de 200 solicitudes mensuales de IA entre adaptaciones e interpretación de resultados. Son supuestos a medir; el gasto de IA dependerá de los tokens y el modelo validado. No se presupuesta chat estudiantil ni generación de imágenes por IA.

## Presupuesto de servicios externos

Los importes en USD se mantienen separados de los CLP. Las partidas marcadas como provisión son asignaciones propuestas para consumo, no tarifas fijas publicadas ni límites automáticos de facturación.

| Partida | Base propuesta y naturaleza del importe | USD mensuales | USD anuales |
| --- | --- | ---: | ---: |
| Aplicación y conversión de documentos | Lightsail Linux, IPv4, 4 GB RAM, 2 vCPU y 80 GB SSD; tarifa publicada de referencia | 24,00 | 288,00 |
| PostgreSQL administrado privado | Lightsail Standard, 2 GB RAM y 80 GB, con cifrado; tarifa publicada. Seleccionar versión compatible, por ejemplo PostgreSQL 16 | 30,00 | 360,00 |
| CDN, WAF, DNS y TLS | CloudFront Pro a precio fijo; tarifa publicada, dentro de condiciones y límites del plan | 15,00 | 180,00 |
| Almacenamiento y solicitudes de archivos | Provisión para S3, solicitudes y transferencia no cubierta; no es un plan S3 de precio fijo | 5,00 | 60,00 |
| Respaldos adicionales | Provisión para snapshots de aplicación y copias adicionales; la base de datos ya incluye respaldo automático de siete días | 5,00 | 60,00 |
| Monitoreo de aplicación y alertas | Provisión para logs de Django, métricas y alertas fuera de lo incluido en CloudFront | 5,00 | 60,00 |
| Gestión de secretos | Provisión para cuatro secretos y pocas consultas: USD 1,60 de almacenamiento mensual más margen para solicitudes | 2,00 | 24,00 |
| Gemini para tareas docentes e informes | Provisión inicial de consumo por API; no se atribuye a una tarifa por solicitud ni a una cuenta comercial individual | 10,00 | 120,00 |
| Correo transaccional | Resend Free, mientras se mantenga bajo 3.000 correos al mes y 100 al día, con dominio autorizado | 0,00 | 0,00 |
| **Subtotal servicios externos** | **Nube AWS: USD 86/mes; IA: USD 10/mes** | **96,00** | **1.152,00** |
| Reserva de contingencia | 15 % del subtotal de servicios externos; previsión propia, no cargo del proveedor | 14,40 | 172,80 |
| **Presupuesto externo con contingencia** | **No incluye dominio, mantenimiento humano ni impuestos** | **110,40** | **1.324,80** |

No se duplican DNS, certificado, WAF y logs de borde incluidos en el plan de CloudFront. La provisión S3 solo cubre costos que no absorban sus créditos aplicables; se debe descontar cualquier cobertura que se confirme. Los respaldos adicionales no vuelven a cobrar el respaldo automático de PostgreSQL. Se debe verificar la cobertura final en la calculadora y en las condiciones del plan antes de contratar.

Se conserva la base de datos en modo privado y se elige un plan con cifrado. El plan de base de datos de USD 15 no es el utilizado en este cálculo porque la tabla de precios lo identifica sin cifrado. Las credenciales deben entregarse al servidor por un mecanismo controlado; presupuestar Secrets Manager no implica que esa integración ya exista. Las descargas privadas conservarán autorización y se excluirán de caché compartida. El origen deberá restringirse para que el WAF no pueda eludirse accediendo directamente al servidor.

## Dominio y trabajo operativo

| Partida | Base de cálculo propuesta | CLP mensuales equivalentes | CLP anuales |
| --- | --- | ---: | ---: |
| Dominio .cl propio | Tarifa NIC Chile de un año; exenta de IVA según su publicación | 832,50 | 9.990 |
| Mantenimiento técnico | 4 horas al mes × $15.000 CLP por hora, valorización propuesta sin cotización de prestador | 60.000 | 720.000 |

El mantenimiento incluye actualización de dependencias y sistema, revisión de alertas y consumos, comprobación de respaldos, restauraciones de prueba e incidentes menores. No incluye nuevas funcionalidades, atención permanente 24/7 ni una bolsa ilimitada de incidencias. Si lo asume el equipo como aporte, se informa como costo valorizado y se separa del desembolso externo; no desaparece la necesidad de realizar ese trabajo. El despliegue inicial y el desarrollo de SSO pertenecen a implementación, no a estas cuatro horas recurrentes.

Si el colegio autoriza un subdominio existente podría evitarse comprar otro dominio; se conserva la partida de $9.990 hasta confirmarlo. No se asume que dispone de Google Workspace ni se agregan licencias individuales. Una contratación institucional adicional de identidad, si finalmente fuera necesaria, debe cotizarse aparte.

## Conversión ilustrativa y total recomendado

Para mostrar un monto de planificación se utiliza **$1.000 CLP por USD como supuesto ilustrativo**. No es el dólar observado del 16/12/2026 ni un tipo de cambio verificado; deberá sustituirse por una referencia fechada y el costo efectivo de conversión antes de aprobar el presupuesto.

| Componente | Operación anual ilustrativa (CLP) |
| --- | ---: |
| Servicios externos: USD 1.152 × $1.000 | 1.152.000 |
| Contingencia: USD 172,80 × $1.000 | 172.800 |
| Dominio .cl | 9.990 |
| **Desembolso externo presupuestado, con contingencia** | **1.334.790** |
| Mantenimiento técnico valorizado | 720.000 |
| **OPEX total anual propuesto antes de impuestos aplicables** | **2.054.790** |

Promedio mensual equivalente: **$171.232,50 CLP**, que puede expresarse como aproximadamente **$171.000 CLP al mes**. El dominio se paga por año y la contingencia es una reserva, por lo que este promedio no representa una factura mensual.

La fórmula de actualización es: **OPEX anual = USD 1.324,80 × tipo de cambio + $9.990 CLP + $720.000 CLP**, antes de impuestos aplicables. Si se separa el aporte de mantenimiento, el presupuesto externo queda en USD 1.324,80 × tipo de cambio + $9.990 CLP.

| Tipo de cambio hipotético (CLP/USD) | OPEX anual propuesto (CLP) |
| --- | ---: |
| 900 | 1.922.310 |
| 1.000 | 2.054.790 |
| 1.100 | 2.187.270 |

El tratamiento y monto de impuestos y comisiones de pago deben verificarse según la contratación y facturación institucional. No se aplica un impuesto uniforme a todo el presupuesto. No se descuentan promociones temporales ni créditos iniciales para hacer viable el costo del segundo año.

## Condiciones para revisar el presupuesto

Esta configuración tiene una sola instancia de aplicación y base de datos Standard, sin alta disponibilidad. No acredita los objetivos de disponibilidad, RTO ni concurrencia. Si el piloto necesita atender a todo el colegio o 100 usuarios simultáneos, se deben ejecutar pruebas de carga y recuperación y revisar capacidad, redundancia y presupuesto antes de ampliar el uso.

Se propone revisar consumo y alcance después del primer mes. Las alertas de gasto no son un corte automático de facturación; las cuotas de IA y la concurrencia de conversión deben configurarse en la aplicación. La habilitación de IA con datos educativos sigue condicionada al modelo, las condiciones del proveedor y las decisiones de privacidad ya pendientes; la provisión no constituye autorización para enviar información de menores.

Si se supera el límite diario de Resend, las invitaciones pueden programarse en lotes o se deberá evaluar su plan Pro de USD 20/mes. Mantenerlo doce meses añadiría USD 240 de servicio y USD 36 de contingencia: $276.000 CLP anuales bajo el supuesto cambiario utilizado. La decisión no debe esperar a que falle un envío.

## Fuentes de las tarifas

Precios consultados el 16/12/2026. Las provisiones de consumo, las horas de mantenimiento, la contingencia y el tipo de cambio son decisiones de esta propuesta, no tarifas tomadas de estas páginas.

- [Amazon Lightsail: instancia, base de datos y snapshots](https://aws.amazon.com/lightsail/pricing/).
- [AWS: versiones PostgreSQL disponibles en Lightsail](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-choosing-a-database.html).
- [AWS: modo privado y respaldo de bases de datos](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-faq-databases.html).
- [Amazon CloudFront: plan Pro y servicios incluidos](https://aws.amazon.com/cloudfront/pricing/).
- [Amazon S3: conceptos facturables](https://aws.amazon.com/s3/pricing/).
- [AWS Secrets Manager: precios por secreto y solicitud](https://aws.amazon.com/secrets-manager/pricing/).
- [Gemini API: precios por modelo y tokens](https://ai.google.dev/gemini-api/docs/pricing).
- [Resend: planes y límites de envío](https://resend.com/pricing).
- [NIC Chile: tarifas anuales de dominios .cl](https://www.nic.cl/dominios/tarifas.html).
