# Preparación de la demostración en AWS Academy Learner Lab

La rama `codex/preparacion-aws-learner-lab` reúne la versión del prototipo y los
archivos de despliegue. La preparación local no crea recursos AWS ni acredita
que la aplicación esté publicada. El repositorio actual es público; los secretos,
cuentas, base de datos, material cargado y evidencias privadas permanecen fuera.

La instalación realizada y sus comprobaciones parciales se registran por separado
en [Validación de la instancia](despliegue-aws-learner-lab-validacion.md).

## Decisión de infraestructura

Para la demostración adulta con datos ficticios se propone **una EC2 Ubuntu
24.04 LTS x86_64**, con EBS cifrado, Caddy para HTTPS, dos procesos Waitress,
PostgreSQL en loopback y dos trabajadores supervisados por systemd. Mantiene las
capas de presentación, negocio y persistencia; no introduce microservicios.

Es una simplificación temporal de la arquitectura prevista: no instala RDS, S3,
CDN, WAF, balanceador administrado ni un Vault. El entorno guarda secretos en
`/etc/aprendo/production.env`, restringido a root y el grupo del servicio. No se
presenta como el despliegue productivo del colegio ni como una prueba de capacidad
para 100 usuarios en AWS. El trabajador de conversión utiliza una cuenta distinta
con acceso al daemon Docker; la web no pertenece a ese grupo.

Los permisos, regiones, tipos de instancia y presupuesto deben comprobarse en
las instrucciones de **tu** laboratorio. No se fija un crédito ni una duración
universales. [AWS Academy](https://aws.amazon.com/training/awsacademy/) describe
Learner Lab como un entorno de aprendizaje con servicios seleccionados.

## 1. Crear y conectar la instancia

1. Entra al curso, pulsa **Start Lab**, espera el indicador listo y abre AWS.
2. En la región permitida, crea una EC2 Ubuntu 24.04 LTS x86_64. Propuesta inicial:
   `t3.medium` y EBS gp3 cifrado de 30 GiB, **solo si el laboratorio los admite**.
   Son recursos de demostración que consumen presupuesto; no una garantía de
   rendimiento. No crear NAT Gateway, RDS o balanceadores para esta primera demo.
3. Configura acceso mediante tu par de claves, o el mecanismo de conexión
   permitido. Si ese mecanismo requiere un perfil IAM, selecciona el perfil de
   laboratorio existente que indiquen sus instrucciones; no crear roles nuevos.
4. Si usas Session Manager, conserva SSH 22 cerrado. Solo si necesitas SSH,
   permite 22 desde tu IP. Para HTTPS permite 443, y 80 para redirección y
   validación del certificado. **No abrir 5432, 8101,
   8102 ni el daemon Docker**. [Referencia de grupos de seguridad de AWS](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/security-group-rules-reference.html).
5. Apunta un nombre DNS que controles a la IP pública de la instancia. Se necesita
   un origen HTTPS válido para cookies, invitaciones y verificación. No habilitar
   `DEBUG=True` para resolver un problema de certificado. Si aún no tienes DNS,
   usar la alternativa de IP con certificado descrita en el apartado 7;
   una IP con HTTP no es el destino de esta guía.

Conéctate como `ubuntu` por SSH o con el método admitido por el laboratorio.
Los comandos siguientes son para **una instancia nueva**, no para tu PC Windows.

## 2. Dependencias y código

```bash
sudo apt-get update
sudo apt-get install -y git python3 python3-venv postgresql postgresql-client docker.io caddy
sudo systemctl enable --now postgresql docker
sudo useradd --system --user-group --create-home --home-dir /opt/aprendo --shell /usr/sbin/nologin aprendo
sudo useradd --system --no-create-home --gid aprendo --groups docker --shell /usr/sbin/nologin aprendo-converter
sudo install -d -o aprendo -g aprendo -m 2770 /var/lib/aprendo
sudo install -d -o aprendo -g aprendo -m 0755 /var/www/aprendo/static
sudo install -d -o root -g aprendo -m 0750 /etc/aprendo
sudo chmod 0755 /opt/aprendo
sudo -u aprendo git clone --branch codex/preparacion-aws-learner-lab --single-branch https://github.com/estebanriffo/proyecto-de-titulo2.git /opt/aprendo/app
cd /opt/aprendo/app
sudo -u aprendo python3 -m venv .venv
sudo -u aprendo .venv/bin/python -m pip install -r requirements-wsgi.txt
sudo -u aprendo .venv/bin/python -m pip check
```

No copiar `.venv` de Windows. Ubuntu proporciona su Python y PostgreSQL; el
instalador debe resolver las versiones fijadas de `requirements.txt`. La validación
local de esta preparación utiliza Python 3.14.4 en Windows: la instalación de
dependencias y los servicios Linux aún deben comprobarse en la instancia real.
Si un paquete o una versión no está disponible, conservar el error y resolverlo
antes de abrir la aplicación; no sustituir versiones sin revisión.

## 3. Base de datos y secretos

```bash
sudo -u postgres createuser --pwprompt aprendo
sudo -u postgres createdb --owner=aprendo aprendo
sudo install -o root -g aprendo -m 0640 deploy/learner-lab/production.env.example /etc/aprendo/production.env
sudo nano /etc/aprendo/production.env
```

Completa `SECRET_KEY` con una clave nueva, `DATABASE_URL` con la contraseña recién
elegida y `SITE_URL`/`ALLOWED_HOSTS` con el dominio definitivo. Para evitar problemas
de codificación en la URL, utiliza una contraseña de base larga y aleatoria con
caracteres alfanuméricos, o codifica los caracteres reservados de su componente.
No reutilizar las credenciales locales ni publicarlas. Mantener PostgreSQL en
`localhost`, sin reglas públicas para su puerto; comprobar `SHOW listen_addresses`
y las reglas de `pg_hba.conf` de esa instalación.

Configura Resend con una clave propia, remitente autorizado y correo de soporte.
Con `onboarding@resend.dev`, solo se puede probar el envío al correo autorizado de
la cuenta Resend; para destinatarios adicionales debe configurarse un dominio
verificado. Mantener `GEMINI_ENABLED=False` hasta habilitar conscientemente un
modelo y credenciales para la demostración adulta autorizada. Los créditos AWS
no cubren automáticamente Gemini ni Resend.

Los comandos administrativos usan `deploy.learner_lab.manage` para leer el
archivo externo sin imprimirlo ni interpretarlo como un script de shell.

## 4. Plantillas y conversor

```bash
sudo -u aprendo .venv/bin/python tools/godot_bundle.py install --target /var/lib/aprendo/godot-templates
sudo docker build --tag aprendo-document-converter:lab deploy/document-converter
sudo docker image inspect --format '{{.Id}}' aprendo-document-converter:lab
```

Copia el ID real `sha256:...` a `DOCUMENT_CONVERTER_IMAGE` en el archivo externo.
El trabajador usa esa imagen fijada, `--pull=never`, sin red y con límites. No
habilitar un socket Docker de red ni dar acceso a Docker al usuario web `aprendo`.

`deploy/artifacts/godot-templates.zip` contiene solo 20 archivos de las plantillas
controladas **1.0.2 y 1.1.13**, con sus hashes del registro. El instalador verifica
el ZIP, la lista exacta y cada archivo; rechaza modificaciones y no sobrescribe
una versión diferente. No contiene actividades locales publicadas, cuentas,
documentos Word/PDF ni claves. Para crear el paquete desde los artefactos
autorizados: `python tools/godot_bundle.py pack`.

No es un respaldo de la demo de Windows. Una base nueva tendrá sus cuentas,
materiales y actividades nuevos. Restaurar datos existentes es una operación
distinta, con un respaldo coherente y restringido según el
[procedimiento de recuperación](procedimiento-operacion-y-recuperacion.md).

## 5. Migraciones, estáticos y cuenta inicial

### Entrada privada de claves para la demo adulta

`deploy/learner_lab/configure_providers.py` permite introducir las claves de
Resend y Gemini mediante `getpass`, sin ponerlas en argumentos ni comandos del
historial. Instalar una copia propiedad de root fuera del checkout antes de
ejecutarla. Si la terminal no permite ocultar la entrada, el comando se detiene.

```bash
sudo install -o root -g root -m 0644 deploy/learner_lab/configure_providers.py /usr/local/lib/aprendo/configure_providers.py
sudo python3 /usr/local/lib/aprendo/configure_providers.py
sudo -u aprendo .venv/bin/python -m deploy.learner_lab.manage check --deploy
sudo systemctl restart aprendo-web@8101 aprendo-web@8102 aprendo-analyses aprendo-documents
```

Introduce solo los valores de `RESEND_API_KEY` y `GEMINI_API_KEY`, sin sus nombres
ni comillas. La comprobación admite claves Gemini de autorización `AQ.` y
estándar `AIza`; el formato local no acredita por sí solo autenticación ni cuota.
Google describe ambos tipos en [su documentación de claves](https://aistudio.google.com/docs/api-key).
Se conservan los permisos 0640, propietario y grupo del entorno y
las variables de base de datos, dirección y conversión. El comando activa Gemini
con el modelo y parámetros utilizados en la demo adulta local, desactiva la
simulación y usa el remitente de pruebas Resend y su destinatario previamente
acordados. La aceptación de las claves por los proveedores requiere una prueba
real posterior; escribirlas no acredita que funcionen.

Esta configuración no habilita el uso de IA con menores. Antes de cambiar el
remitente de pruebas o usar otro modelo, revisar la configuración y las
condiciones aplicables. La contraseña inicial se introduce personalmente en el
comando `createsuperuser`; conservar la verificación de correo del inicio normal.

```bash
sudo -u aprendo .venv/bin/python -m deploy.learner_lab.manage check --deploy
sudo -u aprendo .venv/bin/python -m deploy.learner_lab.manage migrate
sudo -u aprendo .venv/bin/python -m deploy.learner_lab.manage collectstatic --noinput
sudo -u aprendo .venv/bin/python -m deploy.learner_lab.manage createsuperuser
```

Utiliza un correo adulto que controles y una contraseña nueva. Al entrar, completa
la verificación de correo de allauth; no marcar automáticamente cuentas nuevas
como verificadas para saltarse el flujo. Después invita a las cuentas de prueba
y asigna sus roles desde administración. `create_demo_users` exige DEBUG y no se
utiliza en este perfil HTTPS.

`check --deploy` conserva dos advertencias intencionales, **security.W005 y W021**:
HSTS cubre solo este dominio durante una hora, sin comprometer sus subdominios
ni solicitar preload. No silenciar advertencias nuevas; resolverlas antes de
publicar. No activar preload sobre un dominio temporal de laboratorio.

## 6. Servicios y HTTPS

Edita `deploy/learner-lab/Caddyfile` para sustituir `demo.tu-dominio.cl` por el mismo
dominio usado en el archivo de entorno. Caddy sirve únicamente `/static/`; los
materiales, portadas y paquetes se entregan por las vistas con autorización.
El almacenamiento de estáticos usa archivos 0644 y directorios 0755 para que Caddy
pueda leerlos; las cargas privadas mantienen 0660/0770, con acceso por el servicio.

```bash
sudo install -m 0644 deploy/learner-lab/aprendo-web@.service /etc/systemd/system/
sudo install -m 0644 deploy/learner-lab/aprendo-analyses.service /etc/systemd/system/
sudo install -m 0644 deploy/learner-lab/aprendo-documents.service /etc/systemd/system/
sudo install -m 0644 deploy/learner-lab/Caddyfile /etc/caddy/Caddyfile
sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
sudo systemctl daemon-reload
sudo systemctl enable --now aprendo-web@8101 aprendo-web@8102 aprendo-analyses aprendo-documents
sudo systemctl enable --now caddy
sudo systemctl reload caddy
sudo systemctl --no-pager status aprendo-web@8101 aprendo-web@8102 aprendo-analyses aprendo-documents caddy
```

Waitress escucha solo en loopback y confía en el protocolo remitido por el proxy
local; Caddy establece ese protocolo. Esto evita bucles HTTP/HTTPS manteniendo
cookies seguras. No utilizar `config.local_wsgi`, `runserver` ni el proxy de
pruebas de Windows como servidor público. La configuración de referencia sigue
la [documentación de proxy de Waitress](https://docs.pylonsproject.org/projects/waitress/en/stable/reverse-proxy.html)
y [Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy).

El servicio de documentos conserva un `/tmp` visible para el daemon Docker, que
necesita montar el archivo temporal. Los otros servicios usan `PrivateTmp=true`.
Los registros de acceso de Caddy no están habilitados para evitar capturar enlaces
de invitación, tokens y cookies. Antes del uso institucional faltan configurar y
probar alertas, monitorización, respaldo y sus políticas de privacidad.

## 7. Comprobación en AWS y cierre del laboratorio

### Alternativa sin dominio: dirección automática de EC2

Para el laboratorio se añadió una alternativa a la configuración manual: usar
la IPv4 pública asignada por AWS con HTTPS, y redirigir su nombre DNS de EC2 a
ese origen. Requiere **Caddy 2.11.9**, un certificado ACME del perfil `shortlived`
y aceptación de las condiciones del emisor antes de solicitarlo. La dirección
puede cambiar al arrancar una sesión; no se contrata un dominio ni una IP elástica.

Let's Encrypt admite certificados de IP de 160 horas con renovación automática.
Referencia: [anuncio oficial](https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability)
y [perfil ACME en Caddy](https://caddyserver.com/docs/caddyfile/directives/tls).
El generador fija `default_sni` a la IP validada para atender también a clientes
que omiten SNI al conectar a una dirección IP, conforme a la
[documentación de Caddy](https://caddyserver.com/docs/caddyfile/options#default-sni).
El Caddy 2.6.2 de Ubuntu no cubre esta configuración; no usar un certificado
autofirmado ni desactivar las comprobaciones TLS para reemplazarla.

`deploy/learner_lab/address.py` consulta únicamente la IP y el DNS público por
IMDSv2, comprueba su correspondencia y actualiza `SITE_URL`, `ALLOWED_HOSTS` y
el Caddyfile. Conserva el resto del entorno y sus permisos. Para ejecutarlo al
arrancar, copiarlo **como root** a `/usr/local/lib/aprendo/configure_address.py`,
instalar `aprendo-address.service` y poner `APRENDO_AUTOMATIC_ADDRESS=True` en
el archivo externo. No ejecutar como root un módulo desde un directorio que
pueda modificar el usuario web.

El archivo `address-dependency.conf` debe instalarse como drop-in en las unidades
`caddy.service`, `aprendo-web@.service`, `aprendo-analyses.service` y
`aprendo-documents.service`, para que lean el origen actualizado después de ese
servicio. Validar el Caddyfile antes de abrir el sitio. La renovación necesita
la instancia y sus puertos de validación disponibles; revisar el certificado
después de detener o reanudar el laboratorio.

Para una instalación nueva también puede usarse PostgreSQL por socket Unix y
autenticación local `peer`, con `DATABASE_URL=postgresql:///aprendo`. Crear el rol
`aprendo` como propietario y el rol `aprendo-converter` con pertenencia heredada
a `aprendo`, de modo que cada proceso se autentique con su usuario del sistema.
Esta alternativa no cambia las reglas de autenticación de PostgreSQL ni publica
su puerto. No aplica automáticamente a una base restaurada o a un RDS remoto.

### Recorrido de comprobación

- Abrir HTTPS y verificar certificado, estáticos y ausencia de bucles de redirección.
- Probar invitación/correo y acceso como administrador, profesor y alumno; confirmar
  que un alumno no puede entrar en las rutas docentes.
- Crear curso y asignación, cargar Word y PDF ficticios, convertir un Word con
  imágenes, generar con el proveedor autorizado, revisar/publicar y completar la
  actividad en HTML y Godot. Verificar informe y progreso sin exponer soluciones.
- Comprobar que los trabajadores continúan tras cerrar SSH y que un reinicio
  conserva base, material y plantillas. Registrar los resultados reales del servidor.
- Medir consumo en el presupuesto del laboratorio y guardar respaldos restringidos
  fuera de la instancia antes de terminarla o reiniciar el laboratorio.

Al detener y arrancar EC2 puede cambiar su IP pública; actualizar el DNS antes de
usar los enlaces. EBS persiste en una detención normal, pero terminar la instancia
o reiniciar el laboratorio puede eliminar recursos. Conservar copias aparte.
[Persistencia y cambios de IP al parar/arrancar EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/how-ec2-instance-stop-start-works.html).
No asumir que un recurso detenido tiene costo cero: revisar también almacenamiento
y direcciones reservadas. El laboratorio tiene límites de tiempo y presupuesto.
