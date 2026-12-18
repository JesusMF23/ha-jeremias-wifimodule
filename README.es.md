# Jeremias / WifiModule para Home Assistant

Integración comunitaria con entidades nativas y un panel **Jeremias** para controlar el recuperador y editar la programación de wifimodule.eu. **No requiere hardware adicional, pero sí Internet y la nube del fabricante.**

La **1.0.0 es la primera versión comunitaria**. Incluye control nativo, regulación por sensores y programación dentro de la integración existente. Las pruebas reales de una instalación están documentadas en [Validación](docs/VALIDATION.md), y el propietario ha autorizado la publicación. El historial opcional de la nube no está confirmado para todos los equipos/cuentas: su falta de disponibilidad se muestra aparte del control de ventilación. No es una integración oficial de Jeremias. La inclusión en el catálogo predeterminado de HACS requiere una solicitud y revisión independientes.

## Aviso de vibe coding

Este proyecto se ha desarrollado **mayoritariamente mediante vibe coding**, utilizando agentes de IA para generar y revisar gran parte de la implementación. Cuenta con dirección humana, pruebas automatizadas y las comprobaciones reales documentadas en [Validación](docs/VALIDATION.md), que no equivalen a una cobertura completa de equipos ni garantizan la ausencia de errores. Es un proyecto comunitario, no una integración oficial de Jeremias. Revisa los cambios y úsalo teniendo presente este enfoque de desarrollo.

## Qué incluye

- Alta desde la interfaz de Home Assistant, con usuario/contraseña y selección de instalación.
- Apagado, siete velocidades, automático/manual, bypass, boost temporizado y vuelta al horario.
- Selector de perfil activo y duración predeterminada de las órdenes manuales.
- Sensores por recuperador: velocidad real, encendido, boost, bypass, errores, horas del filtro, última comunicación y AQS válidos.
- Perfiles: crear, renombrar, activar y borrar perfiles inactivos.
- Modos: nombre, color, velocidad, automático/manual y bypass; eliminación si no se usan en un horario.
- Editor semanal, copia de días, detección de cambios realizados desde otro cliente y exportación JSON de la programación cargada.
- Gráficas de calidad del aire de Home Assistant y un historial opcional de la nube, si el equipo/cuenta lo ofrece; su indisponibilidad no afecta al control.

Las órdenes afectan a **todos los equipos de la instalación seleccionada**, igual que en la web. El modo «Automático (sondas del equipo)» corresponde al recuperador. La nueva «Regulación por sensores» es independiente y usa las entidades seleccionadas de Home Assistant.

## Regulación automática por sensores

Desde el panel **Jeremias → Regulación por sensores → Sensores y umbrales**, selecciona las entidades reales, guarda los ajustes y activa **Automático**. También puedes configurar los sensores desde las opciones de la integración y ajustar modo/umbrales mediante las nuevas entidades nativas. La primera instalación queda en **Manual**, sin sensores preseleccionados. No cambian los identificadores ni las llamadas del widget existente.

Se combinan todas las zonas por su mayor demanda normalizada: CO₂ en ppm, TVOC en ppb, humedad opcional en % y CAI opcional. El CAI no sustituye mediciones CO₂/TVOC; úsalo únicamente si conoces la escala y un valor mayor significa peor calidad. La conexión opcional e independiente de Airzone Cloud permite publicar las mediciones AirQ de CO₂, TVOC y humedad. También puedes seleccionar sensores compatibles de cualquier integración.

Incluye velocidades 0–7, límites mínimo/máximo, filtrado, histéresis, confirmación de subida y bajada, intervalo entre órdenes y diagnóstico de variable/zona. **Manual** toma la velocidad reportada y la mantiene sin caducidad, guardándola para restaurarla tras reiniciar. Los controles directos pausan la regulación antes de ejecutar su orden. **Horario Jeremias** devuelve explícitamente el control a la programación.

[Funcionamiento, valores iniciales y fallos](docs/AUTOMATIC_CONTROL.md). La instalación mediante HACS, las lecturas AirQ y la persistencia tras un reinicio real están verificadas en una instalación. La nube ha confirmado cambios de velocidad y retorno temporizado a Automático. Las comprobaciones físicas y de funcionamiento continuado están en la [lista de aceptación 1.0.0](docs/RELEASE_1_0_CHECKLIST.md).

## Conexión opcional a Airzone Cloud

Esta conexión está desactivada hasta que la configures.

1. En **Ajustes → Dispositivos y servicios → Jeremias / WifiModule → Configurar**, elige **Conectar o cambiar Airzone Cloud**.
2. Introduce el correo y la contraseña de tu cuenta Airzone y elige la instalación con tus sensores AirQ.
3. Tras recargar la integración, espera a que aparezcan los sensores y selecciónalos en **Sensores y umbrales** o en el panel Jeremias.
4. Para actualizar las credenciales o cambiar de instalación, vuelve al mismo flujo. **Desconectar Airzone Cloud** elimina las credenciales guardadas y deja de recibir las mediciones.

Jeremias utiliza su propio cliente HTTP y su propia sesión, con credenciales explícitas. Puede coexistir con la integración oficial de Airzone Cloud. Añade consultas a `https://m.airzonecloud.com`: una petición de estado por AirQ en cada ciclo (al menos 60 segundos entre ciclos), descubrimiento de dispositivos cada 15 minutos, autenticación y renovación de tokens. Las peticiones se realizan en serie, con al menos dos segundos entre ellas por conexión. Si Airzone limita las consultas (HTTP 429), se respetan al menos cinco minutos de pausa o el valor numérico de Retry-After. Las credenciales rechazadas tienen una pausa de 15 minutos. La conexión es de solo lectura y sus fallos afectan a la disponibilidad de los AirQ de forma independiente al control de ventilación. Si tienes varias entradas Jeremias, conecta cada instalación Airzone una sola vez y selecciona sus entidades de HA desde las demás.

**Actualización desde 1.0.x:** después de actualizar, configura explícitamente Airzone. Jeremias busca coincidencias únicas por identificador físico en los dispositivos que ya tenía registrados y conserva las entidades, nombres, historial y selecciones guardadas cuando es posible. Comprueba las lecturas antes de usar Automático. Si no se puede identificar de forma inequívoca un dispositivo, selecciona las nuevas entidades.

En Home Assistant 2026.11 o posterior instala o actualiza el repositorio personalizado desde **Ajustes → Marketplace**.

## Instalación manual

1. Necesitas Home Assistant **2026.9.0 o posterior**; las pruebas locales usan 2026.9.3.
2. Descomprime el paquete de instalación en `/config`. Debe quedar `/config/custom_components/wifimodule/manifest.json`.
3. Reinicia Home Assistant. Si actualizas una instalación existente, conserva la entrada de integración y haz antes una copia de su carpeta; no elimines la integración ni vuelvas a introducir las credenciales.
4. Ve a **Ajustes → Dispositivos y servicios → Añadir integración → Jeremias / WifiModule**.
5. Introduce las credenciales de wifimodule.eu en el formulario de HA y elige la instalación. No necesitas YAML ni copiar cookies.
6. Abre **Jeremias** en la barra lateral con un usuario administrador. Los controles y sensores nativos también aparecen en Dispositivos y servicios.

Para HACS: añade `https://github.com/JesusMF23/ha-jeremias-wifimodule` en **HACS → Repositorios personalizados**, categoría **Integración**, descarga la última versión normal y reinicia. Ser instalable desde un repositorio personalizado no significa estar aprobado en el catálogo predeterminado de HACS.

## Primer uso y programación

Al arrancar se espera a que avance la última comunicación del equipo. Si la nube devuelve datos antiguos, los controles seguirán indisponibles. Diez minutos sin avance vuelven a bloquearlos.

Las velocidades manuales **0–7 se mantienen sin caducidad** y se guardan para restaurarlas tras reiniciar, esperando comunicación reciente. **0 es apagado**. Al migrar un Manual antiguo sin velocidad guardada se usa 0. Manual también permite volver tras X minutos u horas al Automático de HA o al Horario Jeremias. La fecha de retorno se conserva al reiniciar. Boost y el automático propio del equipo mantienen sus temporizadores. Boost dura cinco minutos desde su botón y permite de uno a sesenta en el panel.

Para programar:

1. Crea o selecciona un **Perfil**. En **Horario semanal**, consulta los siete días y selecciona uno para añadir tramos.
2. Elige la hora de inicio, la velocidad fija (apagado o 1–7) y el bypass de cada tramo. También puedes elegir un modo guardado, por ejemplo para usar el automático del equipo. Cambiar un modo guardado afecta a todos los horarios que lo usan.
3. Revisa la línea temporal y pulsa **Guardar día**. El primer tramo empieza a las 00:00, las horas no pueden repetirse y cada perfil admite hasta 150 tramos por semana.
4. Marca uno o varios días de destino y pulsa **Copiar y guardar** para reemplazar su programación con los tramos que tienes en pantalla. Si la copia se interrumpe, el panel indica qué días se confirmaron.
5. Activa el perfil. Si hay una orden manual vigente, pulsa **Volver al horario** para que deje de tener prioridad.

En **Controles**, toca un punto de la gráfica de calidad del aire o usa **Explorar lecturas** para ver su fecha, hora y valores por zona. Los huecos indican que no hay lecturas disponibles.

La exportación contiene la semana del perfil cargado y las listas de modos/perfiles. No incluye todas las semanas ni permite restaurarlas automáticamente. Guarda una copia antes de reorganizar la programación.

El historial usa la hora local de la instalación. Los temporizadores rechazan vencimientos en una hora duplicada por el cambio de horario de otoño: la API no permite especificar el desfase UTC. Su precisión es de minutos, por lo que una orden puede durar hasta 59 segundos menos.

## Límites y seguridad de funcionamiento

La calibración del instalador, equilibrado de ventiladores, emparejamiento, restablecimiento de fábrica y administración de cuenta permanecen en la web. Requieren documentación y pruebas específicas del modelo. Esta integración no modifica Airzone, sus salidas O1/O2 ni los circuitos de calefacción/refrigeración.

La detección de conflictos del horario comprueba la semana justo antes de guardarla. La API no ofrece una operación atómica de comprobación y escritura: evita editar el mismo perfil a la vez desde dos sitios. Un mensaje de éxito confirma la aceptación de la nube; los sensores solo cambian cuando el equipo comunica su estado real.

Si falla una escritura con resultado incierto, no se reenvía automáticamente. Recarga y revisa el estado antes de repetirla. Si cambia el conjunto de equipos de una instalación, usa **Reconfigurar** en HA para revisar sus miembros antes de volver a controlar.

Las credenciales se guardan en HA y no se envían al panel. Protege las copias de seguridad. Los diagnósticos excluyen credenciales, nombres, identificadores y telemetría. Una exportación de programación sí contiene tus nombres y horarios: revísala antes de compartirla.

[Documentación completa](README.md) · [Protocolo](docs/PROTOCOL.md) · [Pruebas y pendientes](docs/VALIDATION.md)

## Panel renovado y apagado opcional (0.5.0b1)

La misma integración incluye tarjetas por zona, gráficos reales del historial de
Home Assistant (6 h, 24 h y 7 días), deslizadores con valor exacto y casillas para
seleccionar sensores. Los ajustes avanzados quedan separados del uso diario.

El mínimo **0** permite apagar automáticamente cuando la demanda permanece a cero
y todas las lecturas son válidas. La actualización conserva el mínimo guardado
(por defecto 1), el modo Manual y el resto de ajustes. Mover un deslizador manual
no envía órdenes hasta pulsar Aplicar.

Las órdenes ya usan **wifimodule.eu** con las credenciales de la integración; no
se configura la IP local del recuperador. Un cambio de IP por DHCP no cambia esta
ruta. Sigue necesitando Internet: una segunda vía local requiere verificar el
protocolo del equipo y todavía no está implementada.

En cada tarjeta de sensor, **Editar nombre** permite guardar un nombre en Home Assistant. Se usa también en gráficas y diagnóstico, conservando entidades e historial. **Cancelar** descarta el cambio.

## Sensores de distintas marcas, retorno temporal y bypass (0.5.0b1)

Selecciona entidades de cualquier integración de HA en Sensores y umbrales: búsqueda por nombre y filtro por área/habitación. Se admiten CO₂ en ppm, TVOC en ppb o ppm (normalizado a ppb), humedad en % y CAI numérico de escala conocida. Los sensores sin clasificación muestran un aviso para comprobar qué miden. Las unidades incompatibles se explican; no se convierte TVOC en masa a concentración molar. Hasta 32 entidades por variable; gobierna la demanda máxima de la instalación, sin regular salidas individuales. La compatibilidad depende de las entidades expuestas, no de la marca.

En Control manual, elige Sin límite o retorno a Automático/Horario Jeremias y una duración de 1–10080 minutos, también expresable en horas. Aplicar guarda la fecha de vencimiento; reiniciar no alarga el plazo. Para cancelar, selecciona Manual o aplica Sin límite. El retorno a Automático necesita HA funcionando y sensores utilizables; si HA estuvo apagado se procesa al arrancar. El retorno a Horario se envía también a la nube con el vencimiento original (precisión de minutos). Boost mantiene su límite de 60 minutos.

El interruptor Bypass superior y la entidad nativa cambian el bypass sin desactivar Automático. Se conservan la selección y los temporizadores manuales vigentes. La interfaz distingue petición y estado reportado: el equipo puede limitar el bypass. Activarlo no comprueba que el aire exterior esté más fresco; no se añade un algoritmo de refrigeración por temperatura.


## Controles, filtro y versiones (0.6.0)

El panel superior integra modo, velocidad Manual, duración/destino de retorno y bypass independiente. Al seleccionar Manual aparecen sus controles antes de las tarjetas y gráficas. Equipo y mantenimiento queda después de las gráficas. El filtro muestra días restantes: registro del equipo dividido entre 24, redondeado hacia abajo, igual que en WifiModule. Se añade una entidad en días sin cambiar la entidad existente en horas ni su historial.

Desde 0.6.0 se publican releases normales con etiquetas `X.Y.Z`, coincidentes con la versión del código. HACS ofrece estas releases y oculta la rama de desarrollo. Si instalaste una beta o seguías `main`, descarga la release normal actual desde HACS, reinicia HA y actualiza la información de HACS. Comprueba las versiones instalada y disponible en la entidad de actualización. La [solicitud de inclusión en el catálogo predeterminado de HACS](https://github.com/hacs/default/pull/12282) está pendiente de revisión por sus mantenedores.

[Solicitud al catálogo HACS (pendiente de revisión)](https://github.com/hacs/default/pull/12282).
