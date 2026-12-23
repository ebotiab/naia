# Trabajar desde un proyecto de Claude, con NaIA guardando las aprobaciones

🇬🇧 [Read in English](README.md) · Esta es la traducción de [README.md](README.md). Los agentes
siguen la versión en inglés: si alguna vez no dicen lo mismo, manda esa, y esta se corrige.

Lo que necesita un repositorio para que un proyecto de Claude haga su trabajo mientras NaIA
guarda las aprobaciones. Un proyecto de Claude (claude.ai/code, `Projects`, una beta pública) es
una conversación con un coordinador que reparte cada trabajo a un hilo propio; un hilo es una
sesión en la nube, así que sigue con el portátil cerrado. Tú hablas en el proyecto y apruebas en
NaIA.

NaIA no tiene código para esto, y hoy no puede tenerlo: nada crea un proyecto ni lee cómo va
desde un programa. Lo que une las dos cosas es GitHub. Un hilo abre un pull request, el pull
request espera en las mismas dos puertas que cualquier otro (`docs/design-gate/`,
`docs/review-gate/`), y NaIA lo lee de GitHub como cualquier otro.

Así pides el trabajo de Claude de momento: lo decidiste el 11 de diciembre de 2026 («Lo que
decidiste», más abajo). «Pedir un cambio» y «Lanzar en Claude» (`docs/launch/`) siguen como
están. Se probó una vez, ese día, en el repositorio de pruebas `ebotiab/naia-sandbox`, con dos
cambios pequeños: lee «Lo que esto no cubre» antes de fiarte de él para más. Desde el 14 de
diciembre de 2026 el repositorio de NaIA tiene su propio proyecto («El proyecto del repositorio
de NaIA», más abajo): su primer hilo preparó su máquina y pasó todas las comprobaciones ese día,
y su primer cambio pasó la revisión y tu aprobación con sus capturas, y se fusionó.

### En 30 segundos

- 💬 Pides el trabajo de Claude hablando en el proyecto. Un coordinador reparte cada parte a un hilo, que es una sesión en la nube.
- 🔒 El pull request de un hilo espera en las mismas dos puertas que cualquier otro: la revisión y, si cambia una pantalla, tu aprobación.
- 🧭 NaIA no arranca nada en un proyecto. Lee el pull request de GitHub y te lo enseña en «Te necesita» cuando te espera.

```mermaid
flowchart LR
  owner(["🙋 Tú"]) -- "hablas" --> project["💬 Proyecto de Claude"]
  project -- "un hilo por parte" --> thread["🤖 Hilo, en la nube"]
  thread -- "pull request" --> gates[("🔒 GitHub: Review y Design")]
  gates -- "cambia una pantalla" --> naia{{"🧭 NaIA: Te necesita"}}
  naia -- "Aprobar y fusionar" --> merged(["✅ Fusionado"])
  gates -- "nada que ver" --> merged
```

| Pieza | Dónde | Para qué sirve |
| --- | --- | --- |
| Las dos puertas | El repositorio: `main` exige `Design` y `Review` | Son lo que retiene un cambio. Las instrucciones de un proyecto son palabras, y un hilo puede saltarse unas palabras |
| `AGENTS.md` y las skills | El repositorio | Un hilo las lee por sí solo: ahí aprende a pedir la revisión y a dejarte el diseño a ti |
| `scripts/cloud-setup.sh` | El repositorio | Prepara la máquina del hilo. En un hilo nada lo ejecuta solo: tienen que hacerlo las instrucciones del proyecto |
| El proyecto | claude.ai/code, `Projects` | La conversación en la que pides. Un solo repositorio |
| Un entorno en la nube propio | Los ajustes del proyecto, `Environment` | La máquina en la que trabajan los hilos, sin nada tuyo dentro |
| `Your computer` en `Off` | Los ajustes del proyecto, `Environment` | Mantiene todos los hilos fuera de tu Mac, donde actuarían con tu sesión de `gh`. Un proyecto nuevo lo trae en `On` |
| Las instrucciones | Los ajustes del proyecto | Quién eres, el comando que prepara la máquina, y lo que el proyecto no debe hacer |
| El repositorio en la lista de NaIA | `~/.naia/projects.toml` | Para que sus pull requests salgan en el tablero y en «Te necesita». No hace falta rutina |

## 1. El repositorio

- **Las dos puertas, exigidas en `main`.** `docs/design-gate/README.md` y
  `docs/review-gate/README.md` dicen lo que necesita cada una. Esta es la parte que importa: en
  la prueba, las instrucciones del proyecto no decían nada de revisión, diseño ni fusión, y los
  dos pull requests pasaron por las dos puertas igualmente, porque GitHub no habría fusionado sin
  ellas. Un repositorio sin las puertas no tiene nada que retenga un cambio (mira
  `ebotiab/enver` en «Lo que esto no cubre»).
- **`AGENTS.md` y las skills** (`ship-a-change`, `get-it-reviewed`), como los tiene cualquier
  proyecto que dirige NaIA. Un hilo en la nube carga `CLAUDE.md` y las skills del repositorio,
  así que las reglas escritas ahí le llegan sin decir nada en el proyecto.
- **`scripts/cloud-setup.sh`**, que tiene un proyecto generado con la plantilla. Un hilo en la
  nube no ejecuta ningún hook de `.claude/settings.json`, así que el hook `SessionStart` que
  prepara una sesión en la nube no se ejecuta en él, y tampoco carga `.mcp.json`. Las
  instrucciones de abajo ejecutan el script a mano.

## 2. El proyecto

Créalo en claude.ai/code, `Projects`, `New project`. Se hace a mano: no hay API ni comando para
ello. Dale un nombre y nada más: deja vacíos `What do you want to work on?` y `Context`, para
que el coordinador no empiece nada antes de que estén puestos los ajustes de abajo. Están en los
ajustes del proyecto (la rueda de la cabecera del proyecto), tal como se vieron el 14 de
diciembre de 2026.

- **Repositorio**: este, y ningún otro, en `Environment`, `Repositories in every thread`.
- **Entorno**: un entorno en la nube nuevo, solo para este proyecto, en `Environment`, `Cloud
  environment`, `Add cloud environment`. Tal como se ofrece: red `Limited`, gestores de paquetes
  permitidos, sin secretos, sin variables, sin script de preparación. El de la prueba se llama
  `sandbox-prueba`.
- **`Your computer`**: `Off`, en `Environment`. Es un menú con `Off`, `On` y `On, with
  worktrees`; un proyecto nuevo lo trae en `On`, y `Off` pide confirmación. Un hilo que corre en
  tu Mac usa tu propia sesión de `gh`, que puede hacer lo que NaIA hace por ti: poner `Design`,
  fusionar, cambiar lo que exige `main`. Una sesión de Claude en la nube no pudo hacer ninguna de
  las tres cuando se puso a prueba (`spike/phase-0/results.md`, comprobación 1); esa prueba no
  se repitió desde un hilo.
- **Conectores**: un hilo recibe todos los conectores de tu cuenta (correo, Drive, bases de
  datos). Apagar uno dentro de un hilo cambia el valor por defecto de la cuenta, para todo lo
  demás en lo que usas Claude. La prueba los dejó como estaban y le dijo al proyecto que no usara
  ninguno: eso es una frase, no un cerrojo.
- **Modelo**: en `General`, `Models`. La prueba usó Opus 5.5 para el coordinador y los hilos;
  un proyecto creado el 14 de diciembre de 2026 venía con Opus 5.5 para los dos, y esfuerzo
  `Medium` para los hilos. Una tarea usa otro modelo cuando lo pides en tu mensaje; nada dice
  que el coordinador elija uno por su cuenta. Desde el 23 de diciembre de 2026 tu elección es
  Opus 5.6 para todo, y el proyecto de NaIA ya lo tiene puesto: elígelo también en uno nuevo.
- **Objetivo inicial**: en `Memory`, una o dos frases sobre para qué es el proyecto, con tus
  propias palabras. Opcional. Cómo trabajar va en las instrucciones, no aquí.
- **Instrucciones**: en `General`, hasta 16.000 caracteres. Las de la prueba, enteras, están
  abajo. Van en inglés, que es lo que leen los hilos: cambia el primer párrafo a tu idioma, y el
  nombre del archivo de `/tmp` al del proyecto.

```text
Talk to the owner in Spanish, in short, plain sentences: they decide what gets built and how it looks, and they do not read code.

The repository's SessionStart hook does not run in project threads. From the repository root, run this first, and again whenever the thread resumes after a pause:
  CLAUDE_ENV_FILE=/tmp/sandbox-env.sh bash scripts/cloud-setup.sh --force
Start every later command that uses make, uv, npm or the tests with:
  . /tmp/sandbox-env.sh &&
If the set-up says "NOT fully ready" and you cannot fix it, stop and say what is missing.

Work only on what the owner asks for in the project conversation. Do not add repositories or create scheduled tasks. Use no connector.
```

Lo que dicen, traducido: háblale al dueño en español, con frases cortas y sencillas; antes de
nada, prepara la máquina con el script; si no queda lista, para y di qué falta; trabaja solo en
lo que pide el dueño en la conversación, sin añadir repositorios, sin tareas programadas y sin
conectores.

`--force` hace que el script se ejecute donde se le llame, y `CLAUDE_ENV_FILE` es donde escribe
las dos variables que necesitan los comandos siguientes (`PATH`, con las herramientas que
instaló, y `E2E_CHROME_PATH`, el navegador que usan las pruebas). Al empezar una sesión, Claude
Code nombra ese archivo y lo carga por sí mismo; en un hilo lo carga cada comando.

No dicen nada de revisión, diseño ni fusión, a propósito: los hilos sacaron todo eso del
`AGENTS.md` y las skills del repositorio.

### El proyecto del repositorio de NaIA

Creado el 14 de diciembre de 2026, porque lo pediste y en tu Chrome, con el nombre «NaIA»: solo
el repositorio `ebotiab/naia`, un entorno nuevo `naia` tal como se ofrece, `Your computer` en
`Off`, los modelos con los que venía, y un objetivo inicial con tus palabras de ese día («Lo que
decidiste»).

Ese mismo día su primer hilo, «Comprobar arranque del entorno», preparó su máquina como dicen
las instrucciones de abajo y pasó `make check` entero (15 pasos, 290 pruebas de navegador) en
unos 4 minutos, sin cambiar ningún archivo.

Después llegó el primer cambio hecho allí por un hilo, `ebotiab/naia#38`, que corregía estas
líneas. Hizo todo el camino: la revisión, un fallo corregido, las capturas, tu aprobación en
NaIA y la fusión, sin pedirte nada más que esa aprobación.

| Hora (UTC) | Qué pasó |
| --- | --- |
| 12:58:02 | Tu petición, en la conversación del proyecto |
| 13:02:50 | Se abre #38 desde `claude/project-thread-t4ze8s` |
| 13:02:54 | El hilo pide la revisión, 4 segundos después, como dice la skill `get-it-reviewed` |
| 13:04:30 | Codex encuentra una cosa: la introducción de esta página seguía diciendo que ningún hilo había trabajado aquí |
| 13:04:42 | `Review`: fallida |
| 13:04:44 | El hilo sube la corrección, y pide la revisión otra vez 3 segundos después |
| 13:06:07 | El veredicto de Codex sobre la corrección: nada que objetar |
| 13:06:18 | `Review`: superada |
| 13:07:04 | `Design`: esperando, 4 pantallas de la guía se ven distintas. #38 te esperó en NaIA |
| 13:19:39 | `Design`: superada, aprobada por ti en NaIA |
| 13:19:44 | #38 se fusiona solo, 17 minutos después de abrirse |

La subida de la corrección canceló las pruebas de navegador que seguían corriendo sobre el primer
commit, así que su `Frontend` salió en rojo; las pruebas del último commit pasaron. Ese rojo no
es un fallo.

Ese mismo día, porque lo pediste, se borraron para siempre otros dos proyectos: «NaIA app» (del 9
de diciembre de 2026, donde empezó la idea de NaIA, sin repositorio) y el de la prueba,
«naia-sandbox prueba» («La prueba», más abajo). Borrar un proyecto quita su conversación, sus
hilos y su memoria, y deja en GitHub las ramas y los pull requests como están:
`ebotiab/naia-sandbox#66` sigue abierto, sin ningún hilo detrás. El entorno de la prueba,
`sandbox-prueba`, no se borró.

Sus instrucciones dicen más que las de la prueba. Sus líneas de preparación las probó ese primer
hilo; lo que hace un hilo con el resto está por ver. Van en inglés, como las de la prueba.

```text
This project is NaIA (repository ebotiab/naia): the owner's cockpit to direct AI coding agents across his projects. He decides what gets built and how it looks, and he does not read code. Talk to him in Spanish, in short, plain sentences: the conclusion first, no jargon, one decision at a time, and a small table or diagram when the matter has steps or branches.

WHERE NAIA IS GOING
What the owner said on 2026-12-14: Claude projects, like this one, already give him what he first wanted from NaIA, a place to write about anything in a project while the AI manages the sessions in the cloud, so he now sees that part of NaIA as unnecessary. Where he thinks NaIA can stay useful is as the one place that brings his Claude Code and his Codex subscriptions together and coordinates both. He has not asked to retire anything yet. docs/plan.md may not say this yet: when it disagrees with what he says in this conversation, his latest words win, and you tell him the document is behind.

SET-UP IN EVERY THREAD
The repository's SessionStart hook does not run in project threads. From the repository root, run this first, and again whenever the thread resumes after a pause:
  CLAUDE_ENV_FILE=/tmp/naia-env.sh bash scripts/cloud-setup.sh --force
Start every later command that uses make, uv, npm or the tests with:
  . /tmp/naia-env.sh &&
If the set-up says "NOT fully ready" and you cannot fix it, stop and say what is missing.

HOW THE WORK FLOWS
AGENTS.md and the repository's skills are the rules. Read AGENTS.md before anything else and follow it as written: one task per branch and per pull request, make check before the pull request, the ship-a-change skill to open it, and the get-it-reviewed skill right after opening it and after every push.
main requires four checks: Backend, Frontend, Design and Review. Never set Design or Review, never merge around them and never change what main requires. A change the owner would see on screen waits for his approval in NaIA ("Needs you"): tell him so in one sentence and end there. Everything else merges by itself once the checks pass.

WHAT HAS NO ISSUE HERE
A thread's work starts from the owner's words in this conversation, not from a GitHub issue. So, where a skill says to write on the issue:
- A question for him is asked in the thread: what happens, why it matters, the options with the recommended one first. Then wait.
- Work that is demanding by AGENTS.md's table (security or privacy, sign-in, who can read or change what, the data model of something new, a cross-cutting change, anything that acts for the owner): show him the plan in the thread and wait for his go-ahead before any code.
- A review that does not settle after the steps of get-it-reviewed: say what the reviewer holds, and stop.
- Anything noticed outside the task becomes a new issue with the write-an-issue skill, without the label approved.
The "Ask first" list in AGENTS.md applies as it is.

THREADS
One thread per independent piece of work. A follow-up goes to the thread that did the work. At most one thread at a time changes the API: the generated files collide between branches. Answer in the conversation, without a thread, when the answer only takes reading (what is pending, how something works, what a pull request waits for).
Threads use the project's model, Claude Opus 5.6 (claude-opus-5-6), for any task, light or demanding. The owner decided this on 2026-12-23: Fable is no longer needed for demanding work.

NOT HERE
- Cloud threads only. Never work on the owner's computer: there a thread would act with his own GitHub sign-in, and the NaIA he uses runs there.
- Use no connector (mail, calendar, databases, chat): nothing in this project needs one.
- Do not add repositories or create scheduled tasks unless he asks for it in this conversation.
- If something a thread needs is missing (a secret, a site the network blocks, a tool), say exactly what in the first message and stop. Do not substitute, mock or guess.
```

Lo que dicen, en pocas palabras:

| Apartado | Qué dice |
| --- | --- |
| Cabecera | Qué es NaIA, y cómo hablarte: en español, con frases cortas, la conclusión primero y un dibujo cuando hay pasos |
| `WHERE NAIA IS GOING` | Lo que dijiste el 14 de diciembre de 2026 sobre hacia dónde va NaIA, y que tus palabras más recientes mandan sobre `docs/plan.md` |
| `SET-UP IN EVERY THREAD` | Cómo prepara cada hilo su máquina |
| `HOW THE WORK FLOWS` | Seguir `AGENTS.md` y las skills; nunca saltarse ni poner `Design` ni `Review`; lo que se ve en pantalla te espera en NaIA |
| `WHAT HAS NO ISSUE HERE` | Dónde va lo que una skill escribiría en una issue: la pregunta, el plan o la revisión que no se resuelve, en el hilo |
| `THREADS` | Un hilo por trabajo independiente, y solo uno a la vez cambiando la API |
| `NOT HERE` | Solo en la nube, nunca en tu Mac; sin conectores; sin repositorios ni tareas programadas nuevas; si falta algo, decirlo y parar |

Lo que tienen y no tenían las de la prueba: hacia dónde va NaIA, las dos puertas por su nombre,
y qué hace un hilo donde una skill espera una issue (una pregunta, un plan antes de un trabajo
`demanding`, una revisión que no se resuelve). Esas tres cosas son el hueco que nombra «Sin
probar» más abajo; las instrucciones son una primera respuesta, con palabras que un hilo puede
saltarse.

## 3. La lista de NaIA

Una entrada para el repositorio en `~/.naia/projects.toml`, como para cualquier proyecto del
tablero (`projects.example.toml`). No necesita `[project.claude]`: NaIA no arranca nada en un
proyecto de Claude.

## Lo que haces tú

| Quieres | Dónde | Cómo |
| --- | --- | --- |
| Pedir un cambio | La conversación del proyecto, en claude.ai o en la app de Claude | Con tus palabras. El coordinador abre un hilo para cada parte |
| Contestar la pregunta de un hilo | La conversación del proyecto, o `Waiting on you` allí | NaIA no la enseña: un hilo pregunta en el proyecto, y no crea ninguna issue |
| Ver el trabajo en marcha | El proyecto | Sus hilos no salen en «Sesiones» de NaIA, que solo lista lo que arrancó NaIA |
| Aprobar lo que cambia en pantalla | NaIA, «Te necesita» | «Aprobar y fusionar», como cualquier otro cambio |
| Ver lo que se fusionó | El tablero de NaIA, o GitHub | Un cambio sin nada que aprobar se fusiona solo cuando pasa la revisión |

En resumen: hablas en el proyecto, apruebas en NaIA.

## Lo que decidiste

La investigación del 11 de diciembre de 2026 recomendaba esto para el trabajo de Claude. Ese
mismo día, tras la prueba, decidiste, con tus palabras:

> De momento creo que podemos empezar con la opción más simple que es tener las dos puertas,
> pero para el futuro podríamos investigar la posibilidad de NaIA como única puerta que pudiera
> interactuar con ambas suscripciones tal y como logro hacer desde sus apps y así simplificar
> la estrategia puesto que desde un mismo sitio podría lograr lo que antes tenía que hacer
> desde dos apps separadas.

Tus «puertas» son los sitios desde los que pides trabajo, una por suscripción, no las puertas
`Design` y `Review`. Lo que sale de ello:

| Qué | Cómo está |
| --- | --- |
| Pides el trabajo de Claude en el proyecto de Claude del repositorio, y apruebas en NaIA | Hoy |
| Pides el trabajo de Codex en NaIA, y apruebas en NaIA | Hoy, desde el 15 de diciembre de 2026 (lo elegiste ese día, `docs/plan.md`): «Lanzar en Codex» en una tarea `light` o `standard` lista (`ebotiab/naia#29`, `docs/launch/README.es.md`), con Claude revisando lo que escribe Codex (`docs/review-gate/README.md`). Aún sin probar desde NaIA en el proyecto de pruebas. Pedirle a Codex con tus palabras es `ebotiab/naia#43`, sin aprobar |
| NaIA como el único sitio desde el que pedir el trabajo de las dos suscripciones | Una idea para investigar más adelante. No es una tarea, ni está aprobada (`docs/plan.md`, la pregunta abierta de esa fecha) |
| «Pedir un cambio», «Lanzar en Claude» y «Sesiones» | Como están. No pediste retirarlos |

El 14 de diciembre de 2026, después de probar los proyectos, dijiste hacia dónde va NaIA, con
tus palabras:

> En Claude ahora existen los claude projects en modo beta. Y los estoy probando y me están
> gustando porque cumplen con lo que en un principio buscaba implementar en NaIA pero ahora ya
> veo innecesario: tener un sitio donde poder simplemente escribir sobre cualquier asunto
> relacionada a un proyecto y que fuera la misma IA quien gestionara las sesiones que se
> crearan (eligiendo el mejor contexto, modelo y modo para ello) para contestar y resolverlo,
> y todo desde un servidor externo en la nube en vez de desde mi portátil local. Por lo que
> ahora el enfoque por el que creo que NaIA podría seguir siendo útil sería el de unificar mi
> cuenta de claude code y codex en una única plataforma y poder coordinar ambos en un mismo
> lugar.

Es una dirección, no una tarea: no pediste construir nada ni retirar nada.

| Qué | Cómo está |
| --- | --- |
| Un sitio donde escribir sobre cualquier asunto de un proyecto, con la IA repartiendo el trabajo en sesiones en la nube | Eso es el proyecto de Claude. No se construye más de ello en NaIA |
| «Pedir un cambio», «Lanzar en Claude» y «Sesiones» | Funcionan. Son la parte que ya no ves necesaria, y no pediste retirarlas: eso sería una tarea aparte, que aprobarías tú |
| NaIA como el único sitio que reúne tus cuentas de Claude Code y de Codex y coordina las dos | La dirección ahora. Sigue sin ser una tarea: qué construir para ello es la investigación de `ebotiab/naia#35`, que no has aprobado |
| Un proyecto de Claude para el repositorio de NaIA | Creado ese día («El proyecto del repositorio de NaIA», más arriba) |

## Lo que ve NaIA del trabajo de un hilo

El pull request de un hilo sale de una rama llamada `claude/project-thread-<código>`. No cierra
ninguna issue ni lleva ninguna marca `naia:`: nunca hubo una tarea en GitHub, ni un lanzamiento,
ni un reclamo. Su descripción tiene los apartados que pide `ship-a-change`, y termina con la
línea de firma de la propia app de Claude.

| Qué | Lo que enseña NaIA |
| --- | --- |
| El pull request | Un cambio de Claude (la rama empieza por `claude/`), sin tarea detrás |
| Espera en la puerta de diseño | «Te necesita», por el diseño, con «Aprobar y fusionar» |
| El hilo | Nada. No sale ninguna sesión, y no hay «Abrir la sesión» |
| Una pregunta del hilo | Nada. Está en el proyecto, no en GitHub |

## La prueba

El 11 de diciembre de 2026, en el proyecto «naia-sandbox prueba» (borrado el 14 de diciembre de
2026: lo que enseñó está en esta página), preparado como dice la sección 2. Se creó en tu
Chrome, porque lo pediste. Se envió una petición en la conversación del proyecto: dos cambios
pequeños, cada uno en su hilo y su pull request. Uno era una línea al pie de la página de inicio,
con el encargo de «preguntarme antes qué frase»; el otro, el nombre de la app en `/api/healthz`.

| Hora (UTC) | Qué pasó |
| --- | --- |
| 12:35:08 | Se envió la petición. El coordinador abrió dos hilos |
| hacia las 12:35:45 | La pregunta del hilo del pie te llegó en la conversación del proyecto y en `Waiting on you`, y en ningún otro sitio: no se creó ninguna issue |
| 12:36:39 | Se abre `ebotiab/naia-sandbox#65` (el nombre en `/api/healthz`) desde `claude/project-thread-7uin9s` |
| 12:36:47 | El hilo pidió la revisión de Codex en él, 8 segundos después, a través de la app de Claude y como `ebotiab` |
| 12:36:49 | `Design`: superada, «No visual or control-path change» |
| 12:38:00 | El veredicto de Codex: nada que objetar |
| 12:38:13 | `Review`: superada |
| 12:38:36 | #65 se fusiona, 3 minutos y 28 segundos después de la petición |
| 12:38:40 | Se abre `ebotiab/naia-sandbox#66` (el pie; toca `frontend/`) desde `claude/project-thread-otzmam` |
| 12:38:46 | El hilo pidió la revisión de Codex en él |
| 12:38:48 | `Design`: esperando, «Waiting for the owner's approval» |
| 12:40:07 | `Review`: superada. El pull request quedó marcado para fusionarse solo, y GitHub lo retuvo por `Design` |

Después:

- Una copia de trabajo de NaIA (`OverviewService`) enseñó #66 como algo que te necesitaba, por
  el diseño, como de Claude, sin issue.
- El resumen del coordinador te dijo que aprobaras el diseño en NaIA.
- #66 se dejó abierto para ti.
- El consumo del proyecto marcaba 5,2 millones de tokens, 5 millones de ellos leídos de su caché
  y 14.200 escritos por el modelo. Qué parte del cupo semanal es eso no se pudo leer.

Dos cosas vistas de paso. La app de Claude añade su línea de firma debajo de las dos palabras
con las que se pide la revisión a Codex; Codex revisó igualmente. Y los hilos pidieron la
revisión 6 y 8 segundos después de abrir sus pull requests, sin que el proyecto dijera nada de
ello.

## Lo que esto no cubre

**Sin probar.**

- Un trabajo grande: la prueba fueron dos cambios de unas pocas líneas.
- Cuánto del cupo semanal gasta un proyecto.
- Una pregunta que necesita una issue: el plan antes de programar (`propose-a-plan`), una
  pregunta con la forma que NaIA enseña como tarjeta (`ask-the-owner`), y una revisión que no se
  resuelve (`get-it-reviewed`, paso 5, que pregunta en la issue). El pull request de un hilo no
  tiene issue.
- Un hilo después de una pausa larga.
- Lo que un hilo puede hacer en GitHub por su cuenta: poner un estado, fusionar mientras una
  puerta espera, cambiar lo que exige `main`. Una sesión de Claude en la nube arrancada por una
  rutina no pudo hacer nada de eso; a ningún hilo se le pidió que lo intentara. La prueba solo
  enseña que GitHub retuvo #66 por `Design`, y en el propio proyecto de NaIA, #38.
- Una tarea programada dentro de un proyecto (las tareas programadas, antes rutinas, siguen en
  vista previa). Las instrucciones de la prueba las prohíben.

**Lo que Claude no ofrece.**

- Un proyecto es una beta: lo escrito aquí se vio el 11 de diciembre de 2026 y Anthropic puede
  cambiarlo.
- Ninguna API ni ningún comando crea un proyecto, escribe en uno o lee cómo va. Claude Code
  2.1.341 tiene `/send-to-project`, que escribe en un proyecto solo cuando tú lo ejecutas y lo
  confirmas: NaIA no puede usarlo.
- Los ajustes de tu cuenta en claude.ai no se pueden abrir con Claude in Chrome. Por eso no se
  leyó la parte del cupo semanal, y por eso lo que necesita esos ajustes lo tienes que hacer tú a
  mano.
- El 14 de diciembre de 2026 los clics y lo que se escribía con Claude in Chrome no llegaban a
  los botones de claude.ai: `New project`, la rueda y todos los menús siguieron cerrados, tanto si
  el clic nombraba un sitio de la pantalla como el propio botón. Rellenar un campo con la
  herramienta de formularios de la extensión sí funcionó, y también pulsar un botón desde un
  script en la página. El proyecto del repositorio de NaIA se creó así.

**Donde no hay puerta.** `ebotiab/enver` solo exige `Backend` y `Frontend` en `main`: su puerta
de diseño está en `ebotiab/enver#156`, sin fusionar. El proyecto que se está probando allí
retiene un cambio visible con una instrucción escrita, no con una puerta. Eso es otra cosa
distinta de lo que describe esta página.

**Codex.** Un proyecto de Claude solo le da trabajo a Claude. Desde el 15 de diciembre de 2026
pides el trabajo de Codex en NaIA («Lanzar en Codex», `docs/launch/README.es.md`), y Claude
revisa lo que escribe Codex (`ebotiab/naia#28`). Un lanzamiento desde NaIA aún no se ha probado
en el proyecto de pruebas. ChatGPT también tiene su propio coordinador, el punto (`dot`), que
según sus páginas puede crear tareas de Codex en la nube con el ordenador apagado. Nada allí dice
que un punto vigile GitHub, siga `AGENTS.md` o abra pull requests por su cuenta. No se probó, y
se te preguntará antes de cualquier prueba.

## Fuentes

Leídas el 11 de diciembre de 2026, y la primera otra vez el 14 de diciembre de 2026:

- [Claude projects](https://code.claude.com/docs/en/claude-projects.md): la beta, los hilos como
  sesiones en la nube, lo que carga un hilo en la nube y lo que no, los conectores, que no hay
  API. El 14 de diciembre de 2026 también: los ajustes de un proyecto, los 16.000 caracteres de
  instrucciones, el modelo de una tarea pedido en el mensaje, y la memoria del proyecto, que lee
  cada hilo en la nube.
- [Scheduled tasks](https://code.claude.com/docs/en/routines.md), antes rutinas.
- [Dots](https://learn.chatgpt.com/docs/dots.md) y
  [sus tareas y su memoria](https://learn.chatgpt.com/docs/dots/tasks-and-memory.md).
- La propia prueba: `ebotiab/naia-sandbox#65` y `ebotiab/naia-sandbox#66`, cuyos estados y
  comentarios llevan las horas de arriba.
