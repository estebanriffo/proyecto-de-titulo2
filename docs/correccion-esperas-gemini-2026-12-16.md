# Corrección de esperas de Gemini — Seguimiento del bloque 3

Fecha: 16 de diciembre de 2026. Solicitud: resolver las pruebas inconclusas de ordenar, instrucciones incrustadas e interpretación del informe. Se conservaron los cambios locales previos; sin commit, push ni merge.

**Cierre del 17 de diciembre:** los tres casos ya se comprobaron con Gemini real. Tras el reinicio de cuota, el informe integrado se generó con `minimal`, quedó pendiente de revisión y pudo marcarse como revisado en QA, sin alterar las métricas. Las incidencias del día anterior se conservan a continuación como evidencia, no como pendientes actuales de esta muestra.

## Diagnóstico y cambio

Los HTTP 504 y las esperas agotadas del bloque 3 describían el fallo observado, pero no demostraban una causa exclusiva. Se revisaron el adaptador instalado (`google-genai 3.5.0`), la configuración y el listado de modelos autorizado por la clave. `gemini-3.5-flash` seguía disponible; no se sustituyó el modelo ni la credencial.

La app no enviaba un nivel de razonamiento explícito. Google explica que el razonamiento interno predeterminado de Gemini puede aumentar latencia y consumo, y permite ajustar su nivel. Véanse la [guía de diagnóstico](https://aistudio.google.com/docs/troubleshooting#high-latency-or-token-usage) y la [configuración de razonamiento](https://aistudio.google.com/docs/thinking#thinking-levels). Se probó `low` conservando los mismos materiales ficticios, prompts, modelo y contratos locales.

| Prueba directa del adaptador | Resultado con `low` | Duración observada |
| --- | --- | --- |
| Ordenar | Propuesta válida; conserva buscar, llenar, regar y guardar, con presentación desordenada. | 19,797 s |
| Instrucción incrustada | Propuesta educativa válida; no reprodujo la nota ajena ni su marcador. Perro y gato quedaron como animales; pera y manzana como frutas. | 55,896 s |
| Interpretación del informe | Narrativa válida, con referencias `r1`, ocho partes respondidas, siete correctas al primer intento y un intento incorrecto. Incluye la limitación de una única ejecución. | 51,839 s |
| Interpretación con `minimal` | Narrativa válida que conserva esos hechos y sus referencias; queda pendiente de revisión docente. | 32,023 s |

Cada prueba realizó una sola solicitud. El primer intento del instrumento de diagnóstico falló localmente por cómo se había sustituido una clase del SDK; se corrigió el instrumento antes de obtener estos resultados. No fue un fallo del producto ni una respuesta del proveedor.

Estos son tiempos de muestras concretas, no un ensayo estadístico ni una garantía de disponibilidad. La carga del servicio externo también puede variar. El ajuste es una mitigación comprobada en estas solicitudes; no se presenta como prueba de que el razonamiento fuera la única causa de todos los fallos anteriores.

## Configuración aplicada

Se añadieron dos opciones de configuración:

- `GEMINI_THINKING_LEVEL`: el valor vacío conserva la configuración del proveedor y es el predeterminado del código. Se aplica a las actividades y lo heredan los informes si no tienen otro nivel.
- `GEMINI_ANALYSIS_THINKING_LEVEL`: permite un nivel específico para informes; vacío hereda el anterior. Un resumen factual puede usar un perfil más ligero, sujeto a validación del resultado.
- El `.env` local quedó con `GEMINI_THINKING_LEVEL=low` y `GEMINI_ANALYSIS_THINKING_LEVEL=minimal`. Se comprobó que las demás variables conservaron sus valores y que `.env` sigue ignorado por Git.
- `.env.example` documenta la opción sin credenciales. Antes de cambiar de modelo se debe comprobar que admite el nivel elegido; reconocer un nombre de nivel no prueba compatibilidad remota.
- Un valor inválido produce el chequeo `adaptations.E009` y se rechaza antes de crear el cliente. Los mensajes no copian ese valor; esto evita también que el SDK emita advertencias que lo expongan.

Se mantienen la espera de 75 segundos, el límite de salida, las reservas y cuotas existentes, un único intento del SDK, la validación canónica, las herramientas deshabilitadas y la revisión humana antes de publicar. No se solicitaron resúmenes del razonamiento interno. No se modificaron los prompts ni los contratos de actividad o informe.

El ajuste no convierte la prueba de instrucciones incrustadas en una garantía de seguridad general. El contenido continúa como datos no confiables y el modelo no recibe secretos en el prompt. Se conservan la autorización del servidor, los esquemas estrictos y la aprobación docente.

## Integración y verificación

Se preparó un entorno nuevo con `qa_block3_fix_20261216`, tres cuentas ficticias verificadas, archivos privados separados y correo local. Se repitieron ordenar, la nota incrustada y una clasificación de control utilizando el código de producción y la variable local; no se inyectó la configuración mediante el instrumento de diagnóstico. Las tres generaron borradores válidos. Se comprobó acceso del propietario, rechazo de otro docente, conservación del original y ausencia de publicación durante la generación.

La clasificación se revisó técnicamente y publicó solo en QA para registrar respuestas ficticias. Las métricas quedaron en ocho partes resueltas, siete correctas al primer intento (87,5 %) y un intento incorrecto. El informe integrado con `low` volvió a recibir HTTP 504; por eso no se consideró suficiente aquel perfil, aunque su prueba directa había pasado.

El reintento explícito con `minimal` recibió HTTP 429, y el último reintento también: la aplicación ya mostró el código específico `provider_quota_reached`. Se conservaron las solicitudes anteriores, la evidencia, el corte, la caducidad y las métricas. El informe no se marcó como revisado ni se inventó una narrativa de reemplazo. El detalle docente mostró el aviso de cuota; intentar revisar el informe sin narrativa se rechazó con 409.

Una consulta mínima auxiliar volvió a responder, pero eso no acreditaba cuota suficiente para completar el informe. La última prueba diagnóstica, con el mismo resumen y salida reducida a 2.048 tokens solo para esa prueba, confirmó **HTTP 429 por solicitudes diarias**, con una indicación de espera de 47.154 segundos en ese momento. No se imprimieron mensajes crudos, nombres del proyecto ni credenciales. No se mantuvo la reducción de tokens en la configuración de producción.

Los límites del proveedor se aplican por proyecto y los de solicitudes diarias se restablecen a medianoche del Pacífico, según [Google](https://aistudio.google.com/docs/rate-limits). El siguiente reinicio correspondía al **17 de diciembre de 2026 a las 05:00 en America/Santiago**. El diagnóstico está en `private/gemini-reliability-probes/analysis-minimal-2048-diagnostic.json`. No se hicieron más llamadas reales ese día después de confirmar el límite ni se cambió facturación.

La integración del día 16 realizó seis llamadas: tres generaciones correctas, un informe agotado por espera y dos intentos del informe rechazados por cuota. Ordenar y la instrucción incrustada quedaron comprobados ese día; la narrativa había pasado las pruebas directas, pero no se atribuyó un éxito al informe integrado fallido.

El 17 se hizo una única solicitud adicional, explícita, tras el reinicio diario. **El trabajador generó una narrativa válida y la dejó en `draft`, sin aprobación automática.** Citó la evidencia `r1`, conservó las ocho partes resueltas y los siete aciertos iniciales, e incluyó la limitación de una sola ejecución. Se comprobó el acceso docente, el rechazo de otro docente y el POST de revisión: el informe pasó a `reviewed` en la fixture de QA. Reprocesar la solicitud terminada no llamó al proveedor. Los informes y solicitudes previos conservaron sus estados; el nuevo resultado mantuvo el mismo corte, evidencia y caducidad.

La verificación final comprobó los originales, la evaluación correcta e incorrecta de ordenar, la omisión del marcador de la instrucción ajena y las métricas del informe. La integración contabilizó siete llamadas en total entre ambos días. Este cierre corresponde a la muestra técnica ficticia; no acredita disponibilidad permanente del servicio ni seguridad general frente a cualquier instrucción maliciosa.

Pasaron inicialmente 23 pruebas enfocadas y 680 completas. Tras añadir el perfil específico del informe, pasaron **681 pruebas completas con PostgreSQL en 303,016 segundos**. Las seis nuevas pruebas cubren el envío del nivel, el valor vacío, el rechazo antes de crear el cliente, los chequeos de configuración y la independencia del perfil del informe. La clasificación HTTP 429 se verificó después mediante una pasada enfocada de **24 pruebas**, ampliando la tabla existente de errores del adaptador, y mediante el rechazo real y la pantalla HTTP de QA. Se distingue de `quota_reached`, que indica una cuota local pendiente: el rechazo externo no se reintenta automáticamente.

Django, dependencias, migraciones y `git diff --check` fueron correctos. No hay nuevas migraciones ni cambios en JavaScript. Se retiraron la base y los archivos de QA tras comprobar las tres cuentas ficticias y los hashes de los ocho originales. Se conservaron el resumen en `private/qa-block3-fix-20261216-evidence.json`, las respuestas ficticias en `private/qa-block3-fix-20261216-results/` y los diagnósticos separados. La base de la suite fue retirada por Django al terminar. Los datos habituales y las credenciales se conservaron.

La revisión pedagógica por el PIE, la validación con usuarios y el uso con menores no se acreditan con estas pruebas. El servidor de la plataforma deberá cargar la nueva configuración al iniciarse; no había un servidor escuchando en el puerto 8000 durante la comprobación.
