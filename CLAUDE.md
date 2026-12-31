# LR Coaching — notas para Claude

Plataforma de entrenamiento y nutrición (coach + atletas). Datos en Supabase.

⚠ **Este archivo es la ÚNICA excepción a la regla de `*.md` del `.gitignore`.** Esa regla
existe porque el repo es público y Pages sirve el repo entero: `Bitacora.md` llegó a estar
descargable con los emails de los atletas dentro. Aquí van solo mecánicas de git, despliegue
y arquitectura. **Nunca escribas aquí datos de atletas, emails, claves ni URLs privadas.**
La documentación interna sigue viviendo fuera del repo, en `C:\dev\lr-coaching-docs\`.

## Estructura

Es una app de un solo archivo: `index.html` (más de 1.5 MB) lleva el HTML, el CSS y **todo** el JS
en un único `<script>` inline. No hay build, ni `package.json`, ni bundler. Se edita el
archivo y ya. `sw.js` es el service worker de la PWA; `recetario-base.json` son los datos de
recetas.

Comprobar la sintaxis del JS después de editar (no hay linter ni tests):

```bash
node -e '
const s = require("fs").readFileSync("index.html", "utf8");
const js = [...s.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)]
  .map(m => m[1]).sort((a, b) => b.length - a.length)[0];
new (require("vm").Script)(js, {filename: "index.html"});
console.log("sintaxis OK");
'
```

`grep` trata `index.html` como binario; usa `grep -a`.

## Despliegue — LEE ESTO ANTES DE DECIR QUÉ ESTÁ PUBLICADO

GitHub Pages publica **`main`** desde la raíz (hay `.nojekyll`, no hay workflow de Actions).

⚠ **Cada deploy que toque `index.html` sube la marca `<meta name="lr-build" content="AAAA-MM-DD.N">`**
(en el `<head>`). Con ella la app sabe qué versión es ella misma y se recarga sola cuando el servidor
tiene otra (`checkAppVersion`, que lee solo los primeros 2 KB con `Range`). Si no se sube, el
cambio sigue llegando, pero puede tardar varias aperturas en verse.
Push a `main` = publicar de inmediato. **Se trabaja directo contra `main`, sin rama `claude/*`
intermedia ni autorización previa** (cambió el 2026-09-22): Luis prefiere publicar de una vez y
revertir con `git revert` si algo se rompe.

⚠ **Editar `index.html` con `git` real, nunca con las tools de escritura de la API de GitHub
(`create_or_update_file`/`push_files` de un MCP, o equivalentes).** Esas tools mandan el
archivo COMPLETO inline como parámetro de texto (no hay diff), así que un archivo de más de 1.5 MB
se tiene que leer y reescribir en fragmentos — carísimo y, peor, riesgoso: el 2026-09-22 un
push por esa vía dejó en una rama un commit con el mensaje correcto pero el contenido de
`index.html` reemplazado por un string placeholder roto, y se coló porque nadie lo verificó
con un diff antes de fusionar. Clona con `git clone`, edita el archivo local, corre la
comprobación de sintaxis de arriba, y `git push` — así el archivo viaja tal cual, sin pasar
por texto reconstruido a mano. Verifica siempre el resultado clonando de nuevo (`git clone
--depth 1` a otra carpeta) y comparando con `diff` contra el archivo que editaste, antes de
darlo por publicado.

⚠ **El `main` local de una sesión remota puede venir desatrasado respecto a `origin/main`.**
Pasó el 2026-09-17: el clon traía `main` en un commit viejo, y por leerlo sin actualizar se
reportó que 22 commits ya publicados seguían sin publicar. Antes de afirmar nada sobre qué
está en producción:

```bash
git fetch origin --prune
git log --oneline origin/main..<rama>     # contra origin/main, NUNCA contra main local
```

Y ojo: `git log` compara por SHA. Si algo se mergeó con squash, el contenido puede estar
publicado bajo otro SHA y aparecer igual como "pendiente". Confirma por contenido:

```bash
git show origin/main:index.html | grep -ac "<nombre de una función nueva>"
```

En las sesiones en la nube **no se puede abrir el sitio en vivo**: el proxy de salida rechaza
`mightywicho.github.io` con 403 en el CONNECT. Verifica siempre contra `origin/main` y, al
reportar, di con claridad si además viste el sitio en vivo o no.

Publicar no es verlo al instante: el service worker sirve el HTML de su caché y revalida por
detrás, así que la versión nueva entra en la **siguiente** apertura de la app (o cuando salte
el aviso de `checkAppVersion`). `.pages-kick` existe para forzar un redespliegue cuando Pages
se atasca: se le añade una línea y se sube.

## Convenios

- Código, comentarios, commits y UI **en español, con acentos**.
- Los comentarios del repo explican el *porqué* de cada decisión, a menudo en varios
  párrafos, y citan las sesiones donde se tomó (`s42`, `s61`, `s62`). Sigue ese tono: al
  cambiar una decisión, actualiza el comentario que la justificaba.
- Una "semana" tiene dos definiciones vivas y deliberadas: la de **calendario** (lunes a
  domingo, `weekStartISO`) para el contador del atleta y los promedios, y la del **bloque**
  (7 días desde `routine.startDate`) para Progreso, «Semana a semana» y el Historial.
  Antes de introducir una tercera, revisa cuál de las dos ya sirve.
- ⚠ `todayNutriEntry` **crea** la entrada de nutrición de hoy si no existe: úsala solo en acciones
  del atleta, nunca al pintar. Para leer, `logs.nutrition.find(...)`. «Registrada» = `nutriHasData(n)`, no
  que exista la entrada. Antes, pintar «Hoy» dejaba una vacía que escondía el pendiente y la
  migración del arranque la subía con upsert (155 de 158 filas de `nutrition_logs` vacías, 2026-10-13).
- ⚠ `blockInfoForDate` y `weekOfDate` mienten cuando el dato no es ideal: si
  `routine.startDate` está vacío toman como inicio la fecha que se les consulta, y su
  `Math.max(1,…)` aplasta contra la semana 1 todo lo anterior al inicio declarado. Con un
  bloque cuya fecha se puso tarde, una vista que agrupe por ellas mete el historial entero
  en «Semana 1». El Historial dejó de usarlas por eso: ancla cada bloque en la más temprana
  entre su inicio declarado y su primera sesión (`blockGroupsOf`). Si añades otra vista por
  semanas, decide qué haces con esos dos casos antes de apoyarte en ellas.
- ⚠ **Dos bloques pueden llevar el mismo número.** Cerrar un bloque lo archiva en
  `routine.history` con el `profile.block` de ese momento, pero no incrementa `profile.block`
  solo: lo elige el coach en el diálogo, y dejarlo como estaba deja un bloque 1 archivado
  conviviendo con un bloque 1 en curso (pasa hoy con dos atletas reales). Nunca uses el número
  de bloque como clave de agrupado ni de id; usa la posición en `history` (o `'cur'`). Y el
  `endDate` del archivado puede ser el mismo día que el `startDate` del nuevo: en ese día manda
  el bloque archivado, que es el que estaba corriendo cuando se registró la sesión.
- **Fase y bloque son cosas distintas.** Un bloque puede llevar varias fases, así que la fase
  se cambia sin cerrar nada: todo cambio de fase pasa por `setPhase(aid,fase)`, que además lo
  apunta con su fecha en `routine.phases` (el recorrido del bloque en curso). Nunca escribas
  `profile.phase` a mano: te saltarías ese registro y el bloque perdería el tramo anterior.
  Al cerrar un bloque, `phases` se archiva en la entrada del historial y se reinicia.
  ⚠ El botón «Cerrar bloque» quedaba visualmente pegado al selector «Fase del bloque» y su
  propio modal también trae un selector de fase, así que varios coaches (Luis incluido, visto
  en datos reales el 2026-09-22) lo usaban por error para solo cambiar de fase, archivando el
  bloque entero sin querer. Se separó visualmente (caja de aviso aparte) y el modal de
  confirmación lleva una advertencia explícita antes de archivar. Si vuelves a tocar ese panel,
  no los juntes de nuevo.
- ⚠ **El número de semana no identifica un check-in de fatiga**: cada bloque vuelve a la 1. Busca con
  `fqEntry(aid,w)` (semana Y fecha dentro del bloque en curso), nunca con `logs.fatigue.find(e=>e.week===w)`.
  La columna `week` de `fatigue_logs` es solo la llave de la fila (`fqSlot`); la semana real es `data.week`.
- **Recordatorio semanal de fatiga**: `profile.fatRem` (compartido; que exista = encendido). `fqAviso` decide qué
  se avisa y qué semana se contesta; la Edge Function `form-reminders` copia esa cuenta: si cambia una, cambia la otra.
- **Revisión del coach**: los grupos del Panel salen de `revGrupos`; nota y frecuencia viven en
  `revCard` del Historial. La última revisión del coach por atleta vive en
  `profile.revision` {cada, ult, vistos}, clave **privada** en `splitProfile` (como `notes`/`datosOk`).
  «Qué es nuevo» lo decide `revNuevoFn(aid)`; úsala en vez de comparar fechas a mano. El Historial
  es el archivo de registros; todo lo que compara vive en la pestaña Progreso, salvo la semana contra
  semana de «Decisión semanal».
- **Progreso e Historial** (2026-12-26): Progreso responde «¿cómo va cada ejercicio?» (`pgFilas`, `pgEstado`, `pgSeries`);
  lo demás está plegado en «Más datos». Historial es una línea por sesión (`hsFila`) y solo avisa de lo que se salió del
  plan. **«Sube / igual / baja» tiene una sola vara en toda la app: `decTr`**; no compares 1RM a mano. Un récord exige una
  marca ANTERIOR de peso, o de 1RM estimado por 1 % o más; la primera vez no cuenta y el tonelaje tampoco.
- **Decisión semanal** (antes «Ajustes semanales», `decVista`): qué toca → dónde → semana contra semana → toda la
  rutina. La app solo sugiere; aplica el coach. Lo que toca sale de `decPlan(total,fase)`, no de `fqDecision` a
  secas: la fase manda sobre el puntaje (en mantenimiento no se suben series, se acerca al fallo; en regeneración
  se baja). +1 es por CADA músculo prioritario. El volumen de partida se guarda en `profile.revision.sem`, ligado al
  cuestionario que motivó la decisión (privado): si lo recalculas por semana, el lunes vuelve a pedir la misma subida.
- **«Hoy» del atleta** (2026-12-27): una tarjeta con lo que sigue y el resto en lista. Qué toca y en qué orden lo decide
  solo `hyTareas(aid)`; una tarea nueva entra ahí. No guarda registros: cada botón usa la acción de siempre (`fqGuardar`,
  `fmGuardar`, `dxStSet`…). «Más tarde» y «Hoy descanso» son preferencias del teléfono, no datos. Las comidas van sin hora
  (decisión de Luis) y las medidas corporales se capturan en Progreso.
- **Después de la pelea** (2026-12-31, funciones `pp*`): el atleta contesta en «Hoy» (`ppToca`, dos partes) y el coach ve
  plan contra realidad en `ppCard`. Va a `form_logs` (`pos-pelea-1`/`-2`, periodo = fecha del pesaje). El atleta solo recibe
  `profile.pelea` [{fecha,tipo}], derivado de `comp` en `splitProfile`; nunca las palancas. Al poner la siguiente pelea, la que
  acaba de pasar queda en `comp.ant` (`ppGuardaAnt`). El plan se recalcula con los pesajes hasta el D-7 (`ppPlan`), no con los de hoy.
- **Combate** (2026-12-31): todo vive en su pestaña (`coachTabCombate`, se ve con `compSeVe`); en Resumen solo `compCard(aid,'mini')`.
  Las dosis de `comp.fw` se guardan como DÍAS antes del pesaje (`{g,d}`), nunca como fecha. La proyección (`compProy`) no guarda nada:
  usa el mapa vigente del coach o lo reparte desde hoy. Los kg por estrategia salen solo de `compFwCalc`; no escribas porcentajes en otro sitio.
  Quien juzgue una semana por el peso pregunta antes si es de corte (`compCorteEn`). Los campos se leen solo con `compAplicarCampos`.
- **Disponibilidad energética** (2026-12-31, funciones `ed*` y `ms*`, tarjeta `edCard` en Nutrición): (kcal − gasto de entreno) ÷ MLG. La
  tarjeta contesta «¿es pasajera o ya le afecta?» (`edLectura`) cruzando cuánto lleva (`edHist`, `edEpisodio`: 12 semanas, por la
  tendencia del peso) con cómo responde (`edSenales`: check-in de fatiga, fuerza con `decTr` y preguntas del mes, contra su propia base).
  Las 4 semanas (`ED_SEM`) y las 2 señales son propuesta, no evidencia. Sin datos dice «No se sabe»: no lo rellenes con el plan.
  El entreno sale de `profile.semana` {d:[{p,s:[{t,m}]}×7], lunes a domingo}, compartida, la pone el coach; el atleta confirma o corrige en
  «Hoy» (`form_logs`, `semana-entreno`) y eso nunca cambia la semana típica. Léela con `edSemana` y lo entrenado con `edReal`.
  Las preguntas privadas (`msToca`, `form_logs` `senales-mes`, cada 28 días) solo salen si hay semana típica; deseo sexual solo a hombres con
  18 años o más anotados, y saltárselas todas cuenta como contestar. Todo es solo del coach: no pintes ni el número ni la lectura al
  atleta. El límite por atleta es `profile.edMin` (privado).
- **% de grasa**: `profile.bodyFat` va con `profile.bfInfo` {m,f} (método y fecha); se escribe solo con `bfGuardar`.
- **Arranque al instante** (2026-12-27): `arranquePrevio` pinta la copia de `localStorage` (`LS_KEY` + su marca de dueño
  `LS_VISTA`) y el servidor la confirma por detrás. Mientras `_previa` es true se navega pero **no se escribe** (los toques
  esperan a `previaFin`). Toda consulta que se haga al arrancar va en `LECTURAS` y se lee con `leer(tabla)`, para que
  `adelantar` la pida junto con las demás: un `await supa.from()` suelto antes del `render()` vuelve a poner un viaje en fila.
  La copia se guarda solo con `guardaCopia()`; un dato que haga falta para pintar y viva fuera de `S` va en `LS_VISTA`.
- **Cuántas series se hacen lo decide el coach** (2026-12-27): el atleta no puede añadir ni quitar casillas al registrar; la que no
  hizo la marca con ○. No hay botón para arreglar un borrador corto, así que todo camino que arme filas deja al menos `e.sets`.
- **Modo entreno** (2026-12-28, `enVista`): el atleta registra una serie a la vez, con descanso y reloj. Es otra cara del MISMO
  borrador (`WDRAFT`) y guarda con `saveWorkoutDraft`; la lista de siempre sigue para corregir una sesión guardada, para días de
  solo cardio y para quien la prefiera (`LS_WLISTA`). Una serie cuenta como hecha con `s.ok` o `s.sk==='none'` (`enOk`), no por
  tener números. Qué sigue lo decide solo `enSigue`; el tiempo se mide contra la hora, nunca contando segundos. Al guardar
  una sesión nueva se abre `ath-resumen`, que usa `pgSeries` y `decTr`: no calcules ahí otra vara.
  Desde 2026-12-29: el reloj lo arranca el atleta (`WDRAFT.ini` nace en `en-empieza`; `sinR` = solo anota, sin reloj ni descansos). En myo reps y
  cluster la serie va por pasos (`enTecHTML`, `q.f`) y su descanso corto es el mismo `WDRAFT.rest` con `mini`. Ese descanso es UN número de
  segundos: léelo con `techSeg`, que de un rango antiguo («15-20 s») toma el alto. Todo campo de peso o RIR es de texto con `inputmode="decimal"`
  y pasa por `decLimpio`; con `type="number"` el navegador se traga la coma y 22,5 queda en 225.
- **«Tu progreso» del atleta** (2026-12-28, `VIEWS['ath-prog']`, funciones `pa*`): recorrido de A (primer registro) a B (último) y C (meta),
  en cuerpo y fuerza. Mover el círculo no llama a `render()`: `paPinta` cambia la tarjeta en sitio. «Todos mis registros» se quitó
  (Luis, 2026-12-28): sus datos viven en el recorrido (`paDias`, `paSeries`, `paMarcas`, `paHabitos`). Un dato nuevo entra ahí, no en una sección aparte.
  Las metas las pone **solo el coach** en `metasCard`: `profile.goalWeight` y `profile.metas` {waist, fz:{idEjercicio:{n,kg,r}}}, compartido;
  el peso meta ya no está en «Perfil y notas». Sin meta no hay C: no la inventes. Los discos dibujan el peso total, sin suponer una barra.
- **Visor 3D** (`3d/`, ver `3d/LEEME.txt`): se importa solo al tocar «Ver en 3D». `EX3D` (index.html) es copia de
  `3d/nombres.json`; solo parejas seguras. El service worker guarda esa carpeta sin revalidar: si cambia un archivo ya
  publicado, sube `CACHE_3D` en `sw.js`.
- El panel del coach va **siempre en kg**, aunque el atleta capture en libras.
- **Un atleta nuevo nace igual sin importar por dónde llegue.** Todo el estado se normaliza con
  `ensureAll(S)` (única cadena de `ensure*`; no la copies) y cualquier sitio que cree o reponga un
  atleta en caliente debe correr `ensureAthletesShape(S)`. Si añades un `ensure*` nuevo, entra ahí.
  Un atleta nuevo lleva la nutrición **en 0** a propósito (el coach la define): cualquier vista de
  metas debe aguantar 0 sin dividir (`macroBars`, `planSinObjetivos`).
- **Lo que el atleta edita de sí mismo** (nombre, altura, edad, sexo) vive en `athlete_settings.perfil`
  (+ `perfil_at`), no en `athlete_profiles`: esa tabla es coach-write y el coach la reescribe entera desde
  su copia. Manda quien escribió después (`applySelfPerfil` compara `perfil_at` con el `updated_at` de la
  fila `shared`); no hay estado local, así que da igual desde qué dispositivo abra el coach. Si añades otro
  campo editable por el atleta, entra en `cleanSelfPerfil` (se sanea al LEER, no solo al guardar).
- **El correo NO está en el blob ni en ninguna tabla que lea la app**: solo en `auth.users`. El coach lo lee
  con la RPC `coach_athlete_email` y lo cambia con la Edge Function `coach-set-athlete-email` (necesita la
  clave de servicio, que jamás debe aparecer en este archivo). Un correo = una cuenta lo impone `auth.users`;
  el alta debe pasar por `signUpCorreoRepetido` antes de canjear un código de invitación.
- **El blob `app_state` es legible por TODOS los atletas del coach** (política
  `athlete_access_coach_state`). `stateForCloud` vacía por eso todo arreglo de `logs` y nulifica
  perfil, rutina, nutrición y chat: no metas ahí nada por atleta. Lo del atleta va a tablas con RLS.
