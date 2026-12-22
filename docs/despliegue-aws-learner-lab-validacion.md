# Instalación y validación de infraestructura en AWS Academy Learner Lab

## Estado observado

La plataforma está instalada en EC2 y abre públicamente por HTTPS en
`https://44.214.143.135/accounts/login/`, dirección observada después de reanudar
el laboratorio. El commit `d0a742d` se aplicó en la instancia: la conexión curl
normal respondió HTTP 200 con `ssl_verify_result=0`, sin omitir validación TLS.
La pantalla se abrió en Edge sin advertencias y permitió abrir y cerrar el
panel Configuración. Los seis servicios permanecieron activos tras el reinicio.

No se acredita todavía un recorrido completo con usuarios en AWS, envío de
invitaciones, generación de IA ni capacidad para 100 usuarios simultáneos.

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

## Datos y funciones pendientes

La base es nueva: la consulta comprobó **cero cuentas**. No se trasladaron
cuentas, documentos ni datos estudiantiles del equipo Windows. Tampoco se
copiaron las claves de su `.env`.
`/etc/aprendo/production.env` tiene permisos root:aprendo 0640 y una SECRET_KEY
generada en la instancia. Resend y Gemini no tienen claves configuradas;
Gemini y el proveedor simulado permanecen deshabilitados.

Con HTTPS comprobado quedan la configuración privada de proveedores,
la creación manual de la cuenta inicial y su verificación de correo, y el
recorrido completo con datos ficticios. Las contraseñas y claves se introducen
directamente en el entorno autorizado, sin guardarlas en este documento ni Git.
Respaldos, alertas, carga en AWS y validación pedagógica
requieren comprobaciones propias; la instalación no acredita esos resultados.
