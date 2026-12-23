# Instalación y validación de infraestructura en AWS Academy Learner Lab

## Estado observado

La plataforma está instalada en EC2 y abre públicamente por HTTPS en
`https://44.214.143.135/accounts/login/`, dirección observada después de reanudar
el laboratorio. El commit `d0a742d` se aplicó en la instancia: la conexión curl
normal respondió HTTP 200 con `ssl_verify_result=0`, sin omitir validación TLS.
La pantalla se abrió en Edge sin advertencias y permitió abrir y cerrar el
panel Configuración. Los seis servicios permanecieron activos tras el reinicio.

Resend y Gemini se configuraron y comprobaron desde la instancia con las claves
locales, tras autorización explícita del usuario. No se acredita todavía un
recorrido completo con usuarios en AWS, envío de invitaciones, adaptación educativa
completa ni capacidad para 100 usuarios simultáneos.

## Recursos creados

| Recurso | Configuración comprobada |
| --- | --- |
| Región | us-east-1 |
| Instancia | i-0810eb01c17cda66c, aprendo-a-mi-ritmo-demo |
| Sistema | Ubuntu Server 24.04 LTS, x86_64 |
| Capacidad | t3.medium, 2 vCPU y 4 GiB; créditos CPU standard |
| Disco | 30 GiB gp3 cifrado; eliminación al terminar la instancia |
| Dirección observada | 44.214.143.135; anteriormente 13.222.96.203. Puede cambiar al detener y arrancar |
| Acceso administrativo | Session Manager con LabInstanceProfile existente |
| Grupo de seguridad | sg-0f490745d78b20739, aprendo-demo-web |
| Puertos públicos | TCP 80 y 443; SSH y PostgreSQL cerrados |
| Metadatos | IMDSv2 obligatorio |

Se creó una sola EC2. Esta instalación no añadió RDS, balanceador, NAT Gateway,
IP elástica, bucket S3 ni dominio contratado. Es un entorno de demostración
con presupuesto y duración limitados por Learner Lab.

## Comprobaciones completadas

- Dependencias WSGI instaladas en Python 3.12.3; `pip check` sin conflictos.
- PostgreSQL en localhost, con autenticación peer por socket Unix. Los usuarios
  `aprendo` y `aprendo-converter` pudieron conectarse con sus roles correspondientes.
- Migraciones y recolección de estáticos completadas.
- Instalación de 20 archivos Godot del paquete controlado con hashes comprobados.
- Dos servicios web y los trabajadores de documentos e informes activos.
- Inicio de sesión interno en 127.0.0.1:8101, con Host autorizado y protocolo
  HTTPS del proxy, respondió HTTP 200.
- Conversión de un DOCX ficticio creado en memoria: PDF de una página,
  ejecutado como `aprendo-converter` con la imagen Docker aislada. No se creó
  material de usuario para esta comprobación.
- `check --deploy` conservó únicamente W005 y W021, documentadas en la guía.
- Las 13 pruebas de configuración pasaron en Windows y en EC2 antes del ajuste
  SNI. Tras ese ajuste, las 13 pruebas volvieron a pasar tanto en Windows como
  en la EC2 Linux.
- Los diez recursos CSS y JavaScript del inicio de sesión respondieron HTTP 200
  con los tipos MIME correspondientes. HSTS devolvió `max-age=3600`.
- Las rutas `/.env`, `/private/` y `/media/` devolvieron 404. `/admin/` redirigió
  al inicio de sesión; no se creó una cuenta para eludir el acceso.

## HTTPS y corrección aplicada

Caddy 2.11.9 se instaló desde el paquete oficial, comprobando SHA-256
`bbea4aeaadc86b233c168cc33bad9daa1cbce756dc08949b783b45398f8e65cb`.
El usuario autorizó la solicitud y renovación del certificado y aceptó los
términos de Let's Encrypt. Caddy registró `certificate obtained successfully`.
OpenSSL, enviando explícitamente la IP como SNI, mostró emisor Let's Encrypt YE1
y vigencia del 22 de diciembre de 2026 al 29 de diciembre de 2026.

La conexión normal con curl a la primera IP falló durante la sesión: el cliente
omitía SNI. El commit `d0a742d` añade `default_sni` con la IP pública validada.
No se desactivaron las comprobaciones TLS ni las cookies seguras.
Después de recuperar la sesión de AWS Academy se aplicó la corrección. AWS
asignó la nueva IP `44.214.143.135`; el servicio de dirección actualizó el origen
y Caddy emitió un certificado para ella. OpenSSL sin SNI explícito mostró emisor
Let's Encrypt YE1, vigente del 22 de diciembre de 2026 a las 21:53:20 UTC al
29 de diciembre de 2026 a las 13:53:19 UTC. La redirección HTTP desde
`ec2-44-214-143-135.compute-1.amazonaws.com` respondió 301 hacia la nueva IP HTTPS.

Esta fue la actualización aplicada en la instalación existente; no requiere
repetir la creación de usuarios, base o instancia:

```bash
sudo -u aprendo git -C /opt/aprendo/app pull --ff-only
sudo install -o root -g root -m 0644 /opt/aprendo/app/deploy/learner_lab/address.py /usr/local/lib/aprendo/configure_address.py
sudo systemctl restart aprendo-address
sudo caddy fmt --overwrite /etc/caddy/Caddyfile
sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
sudo systemctl reload caddy
```

Para futuras actualizaciones, ejecutar los pasos en orden y detenerse si alguno
falla. Volver a comprobar la dirección actual, el certificado, los estáticos y
la página real en el navegador. El servicio de dirección consulta IMDSv2 al arrancar y
actualiza el origen cuando AWS cambia la IP; su copia ejecutada como root está
fuera del directorio modificable por el usuario web.

## Configuración de Resend y Gemini

El usuario autorizó copiar únicamente `RESEND_API_KEY` y `GEMINI_API_KEY` desde
su `.env` local a esta EC2. Se cifró cada valor con RSA-OAEP/SHA-256 mediante
`cryptography`, usando una clave pública generada en la instancia y cuya huella
se comprobó antes del traslado. OpenSSL abrió el contenido solo en la instancia.
No se copió el `.env` completo ni se imprimieron claves en claro en los comandos.
La clave privada temporal del receptor se retiró al completar la escritura.
El entorno conservó propietario root:aprendo y permisos 0640.

La entrada manual anterior rechazaba el formato `AQ.` por una validación
demasiado restrictiva. El commit `f6aefde` admite claves de autorización `AQ.`
además del formato `AIza`, manteniendo el rechazo de espacios, asignaciones,
comillas e intercambio de proveedores. Google documenta la transición a claves
de autorización en [Using Gemini API keys](https://aistudio.google.com/docs/api-key).
Las **23 pruebas** de configuración pasaron en Windows y en EC2 Linux.

Se reiniciaron los dos procesos web y ambos trabajadores; los cuatro quedaron
activos. `check --deploy` mantuvo únicamente las dos advertencias HSTS conocidas.
La página HTTPS volvió a abrir correctamente en Edge después del reinicio.

- **Resend:** backend de la aplicación, remitente de pruebas acordado y destino
  de la cuenta Resend. Una llamada real de `send_mail` devolvió 1: el proveedor
  aceptó el correo de prueba. Posteriormente, el usuario recibió la confirmación
  de su cuenta, verificó el correo e inició sesión en el administrador. No se
  probó todavía la aceptación de una invitación por otra cuenta en AWS.
- **Gemini:** backend developer, modelo `gemini-3.5-flash`, pensamiento low
  para adaptación y minimal para informes; simulación deshabilitada. Una llamada
  real mediante el adaptador de la aplicación devolvió el JSON solicitado
  `{"ok": true}`, con 30 tokens de entrada y 5 de salida reportados. Se usaron
  únicamente datos ficticios sin identidades. Esta prueba comprueba conexión y
  salida estructurada mínima; no valida el contrato educativo completo ni autoriza
  uso con menores.

## Datos y funciones pendientes

La base es nueva: inicialmente la consulta comprobó cero cuentas. El usuario
creó después la cuenta inicial con su propia contraseña, verificó su correo y
completó el acceso al panel. La consulta final confirmó **una cuenta activa de
administrador**, con correo principal verificado e inicio de sesión registrado.
Se revisaron 24 rutas base del perfil: [resultados y límites de la revisión](revision-administrador-aws.md).
No se trasladaron
cuentas, documentos ni datos estudiantiles del equipo Windows. Solo se copiaron
las dos claves de proveedores autorizadas, según la comprobación anterior.
`/etc/aprendo/production.env` tiene permisos root:aprendo 0640 y una SECRET_KEY
generada en la instancia. Resend y Gemini están configurados; el proveedor
simulado permanece deshabilitado.

La continuación completó 59 comprobaciones de cursos, roles, preparación,
publicación y permisos, con una copia ficticia publicada y dos correcciones
visuales desplegadas. El registro anterior describe la base inicial; el estado
posterior y los límites están en [pruebas de cursos y publicación](pruebas-cursos-publicacion-aws.md).
Tras reiniciar la misma instancia, la IP actual es `100.31.239.109`.
Quedan los recorridos de invitación real a otra cuenta, generación educativa
completa con Gemini y práctica estudiantil con informe en AWS.
Las contraseñas y claves se introducen
directamente en el entorno autorizado, sin guardarlas en este documento ni Git.
Respaldos, alertas, carga en AWS y validación pedagógica
requieren comprobaciones propias; la instalación no acredita esos resultados.
