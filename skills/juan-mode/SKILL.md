---
name: juan-mode
description: "Usar en Discount Screener cuando pidan trabajar al estilo de Juan, /juan-mode o $juan-mode. Coordina ensayos de valuación, pruebas rápidas y entregas locales."
---

# Forma de trabajo de Juan

Aplicá esta guía sólo al repositorio GitHub Thejuampi/discount_screener y sus worktrees. El [selector local](scripts/resolve.py) comprueba el directorio común de Git o el origen sin mostrar URLs. Si lo invocás desde otro proyecto, no apliques estas reglas. Consultá también las instrucciones específicas de la rama.

## Reglas de trabajo

- No abras PRs salvo pedido expreso. En valuación, publicá directamente en la rama principal de origin solo con autorización para ese caso y una mejora concluyente. No hagas merge ni despliegues por defecto. En el checkout original, master sigue a origin/main. Comprobá el seguimiento en cada copia. Verificá el destino y el SHA remoto antes de publicar. Si cambió la referencia, volvé a comparar. Nunca fuerces el push ni incluyas cambios ajenos.
- Mantené un único modelo publicado. En desarrollo, probá en paralelo candidatos aislados, incluidos métodos de valuación por acción más allá del FCFF. En cada evaluación usá la misma base y entornos comparables. Elegí el ciclo de edición y medición más rápido. Usá datos locales en el ciclo normal. La QA en vivo requiere autorización y el universo qa.
- Tomá los ejemplos de Juan como ilustrativos salvo que limite el alcance expresamente. Identificá el universo completo en el código y los datos, cubrí sus variantes relevantes y señalá los casos sin evidencia.
- Antes de medir, fijá la hipótesis, el sector, la empresa inicial, el horizonte, la semilla, los cortes y los criterios de éxito. Congelá las predicciones del código publicado y una referencia simple. Compará exactamente las mismas empresas y fechas. Conservá rechazos, bajas, quiebras y adquisiciones. Separá pérdidas de evidencia faltante.
- Probá primero una empresa, después pares del sector y luego una muestra aleatoria reproducible de cada sector restante. Si pasa, ampliá a 50 y 200 emisores de desarrollo. Frená ante regresiones. Medí los errores por empresa, sector, tamaño y cantidad de analistas. Separá cobertura desconocida de cobertura cero.
- Contrastá los pronósticos con los resultados realizados a tres años en todos los sectores de trial.rs. Aplicá los controles de sector_checks.rs según la industria al corte. Para energía y materiales fijá antes de evaluar el índice sectorial de referencia y usá el signo de su variación en los doce meses previos al corte para separar fases. No compenses una regresión de una métrica o fase con otra. Compará Street a su propio horizonte, con pesos y estimaciones conocidos al corte. No lo uses como valor verdadero.
- Reservá para una única evaluación final al menos 500 emisores ajenos al ajuste. Abrí la reserva sólo con autorización y tras superar los controles de desarrollo. Usá exclusivamente información disponible en cada fecha original, incluida la composición del universo. Congelá el conjunto, las tasas de descuento y la versión candidata antes de ver resultados. Tras abrir la reserva, retirala de las futuras confirmaciones.
- Verificá cobertura y procedencia contra el universo congelado. Medí la valuación por acción que llega al usuario frente al valor presente de las distribuciones y el precio de salida a tres años. Ajustá todo a una acción original. Usá el mismo costo de capital propio, fijado al inicio, para ambas versiones. Aplicá los umbrales de apps/windows/src-tauri/src/dcf_model/trial.rs y verificá que tampoco retrocedan los fundamentos por sector. Si falta evidencia o el resultado es inconcluso, dejá el cambio local.
- Conservá cada candidato y sus resultados sin sobrescribirlos. Todo cambio crea una versión nueva. Un fallo de corrección impide promover una variante aunque mejore el promedio.
- En esta PC reutilizá una carpeta por ensayo en G:\dev\tmp.

La pregunta es cuánto mejora la estimación por acción para el mismo propietario, fecha y riesgo. Una mejora en FCFF o EPS por sí sola sólo justifica investigar.

## Diseño a prueba de errores en todo Discount Screener

- Definí las entidades, sus identidades y las reglas que deben cumplir antes de diseñar clases, estructuras, funciones y mensajes. Usá tipos distintos para conceptos que no se puedan intercambiar y variantes que impidan construir combinaciones inválidas.
- Validá los datos externos al entrar. Las funciones internas reciben datos ya validados y tratan cada estado explícitamente. Si la decisión cambia, distinguí «sin evidencia», «en conflicto» y «no aplica» en lugar de adivinar un valor.
- En cada procedimiento definí el estado inicial, las transiciones permitidas y qué sucede ante un intento inválido. Escribí pruebas legibles con datos y condiciones iniciales, operación y resultado o rechazo observable. Cubrí límites y fallos.

Ejemplo de industria. Si A rige desde la creación hasta el cambio a B en D, representá intervalos de vigencia. Justo antes de D corresponde A y desde D corresponde B. Antes de la creación el emisor no existía. Un período sin respaldo y dos clasificaciones incompatibles para el mismo período requieren respuestas distintas.

## Pruebas de calidad por error

Congelá por separado el oráculo independiente y el error de referencia aceptado. Fijá antes el criterio de mejora significativa.

- Si el error nuevo supera al esperado, fallá con REGRESSION.
- Si es igual o menor sin mejora significativa, la prueba pasa.
- Si la mejora es significativa y la sostienen la evidencia y la cobertura, fallá con IMPROVEMENT_UPDATE_BASELINE y «Actualizá el error de referencia».

La evidencia no comparable no acredita una mejora. Nunca actualices el error automáticamente ni alteres los datos de referencia.
Conservá los oráculos exactos de contabilidad, unidades y reproducción de la misma versión. No les agregues tolerancias.

## Coordinar una decisión

1. Elegí hipótesis con mecanismos distintos. Para cada una escribí qué dato la sustenta, qué observación la descartaría y qué decisión cambiaría. Reutilizá la base congelada.
2. Cuando se autorice trabajo en paralelo, distribuí sólo preguntas independientes. Usá Astra 6.3 high por defecto si está disponible. Reservá `max` para un bloqueo concreto y volvé a `high` al resolverlo. Reasigná al recibir una conclusión si queda otra pregunta útil.
3. Probá un caso por la entrada real de Detail o del CLI y un control que falle con la variante incorrecta. Con Poteto, usá un contrato para una fórmula y un diagrama de estados con transiciones verificables si importa el orden. Ampliá sólo si la señal lo merece.
4. Guardá por variante su versión, antecesora, SHA del código, huellas de insumos y salida, fecha de disponibilidad y corte. Si B1 pierde ante A pero revela un mecanismo comprobable para C, conservá B1 intacta. Compará B1+C con A y con B1 en las mismas filas. Si B2 también admite C, compará B1+C y B2+C entre sí y contra la misma base A. Evitá barridos de combinaciones.
5. Informá el resultado decisivo, cobertura y límite en pocas líneas. Separá la decisión de la evidencia reproducible. Dejá los resultados transitorios junto al ensayo.

## Puntos de entrada

- Para evaluar, seguí `trial.rs` y `sector_checks.rs` en `apps/windows/src-tauri/src/dcf_model/`. Distinguí una muestra ya vista de una confirmación independiente.
- Para el panel local de FCFF, al cerrar el TSV con éxito registrá una vez cada cohorte según [PUBLISH.md](file:///G:/dev/repos/discount-screener-lab/PUBLISH.md). El evaluador calcula los errores. El visor recibe los cambios por [el flujo de eventos](file:///G:/dev/repos/discount-screener-lab/API.md).
- Para la CI del CLI Rust, consultá en origin/main `.github/workflows/monorepo-validation.yml` y `tools/cli/gate.py`. El control corta al primer fallo y reserva margen con un plazo interno de 1,85 s para el límite de 2 s de la suite completa, sin Android. Medí aparte compilación y tiempo desde el push al veredicto. Reutilizá la caché incremental caliente y conservá Forge mientras aporte una ventaja verificable.
