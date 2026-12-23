# NaIA — investigación y plan

Fecha: 2026-12-09. Estado: plan aprobado el 2026-12-09. A 11 de diciembre de 2026 se han ejecutado las doce comprobaciones de la fase 0 (`spike/phase-0/results.md`; la 5 a medias, la 11 con resultado negativo) y se han construido partes de las fases 1 y 2; la guía «Cómo funciona» de NaIA dice qué existe hoy y qué sigue planeado.

## En 30 segundos

- 🧭 **Qué es NaIA.** Una cabina en tu Mac, sobre GitHub: te enseña lo que espera por ti en todos tus proyectos y actúa solo cuando pulsas.
- 🤖 **Quién trabaja.** Claude Code y Codex, en la nube, con tus suscripciones. Cada uno revisa lo que escribió el otro.
- 🙋 **Qué haces tú.** Decides qué se hace y cómo se ve: pides, contestas y apruebas lo que cambia en pantalla.
- 📍 **Hacia dónde va** (15 de diciembre de 2026). El trabajo de Claude lo pides en su proyecto de Claude; el de Codex, en NaIA. NaIA es el sitio que reúne las dos cuentas (sección 4, «Tu decisión»).

```mermaid
flowchart LR
  f0["0 · Pruebas con tus cuentas<br/>✅ hechas"]
  f1["1 · La cabina<br/>✅ casi toda"]
  f2["2 · Más robusta<br/>🟡 en parte"]
  f3["3 · Varios proyectos<br/>🟡 en parte"]
  f4["4 · Siempre encendida<br/>⬜ sin empezar"]
  f0 --> f1 --> f2 --> f3 --> f4
```

La guía «Cómo funciona» de NaIA, capítulo 10, dice qué falta de cada fase. Lo que sigue es la investigación completa.

## Contexto

Quieres una app personal para dirigir varios proyectos de vibe coding: tú decides qué se hace y el diseño; los agentes programan todo y te interrumpen lo mínimo. El trabajo debe seguir con el portátil suspendido, así que los agentes corren en sesiones cloud de Claude Code y de Codex. Desde NaIA ves proyectos y sesiones, mandas tareas, las paras y revisas resultados.

Decisiones que ya has tomado (9 dic 2026):

| Tema | Decisión |
|---|---|
| Facturación | Solo suscripciones (Claude Max + ChatGPT Pro). Sin APIs de pago por uso. |
| Acceso | Solo en el Mac en la primera versión. |
| Tu revisión | Apruebas solo los cambios visuales; el resto se fusiona en verde tras revisión automática. |
| Primer proyecto | El propio repo de NaIA, junto a enver: NaIA se desarrolla desde NaIA en cuanto exista la cabina mínima. enver se conecta tal como está. |
| Motores | Los dos implementan. Codex tiene más cupo semanal y hace el volumen; Claude hace lo exigente y la revisión. |
| Tareas | Escribes lo que quieres en una frase; un agente redacta el issue (objetivo, restricciones, "hecho cuando") y tú lo apruebas. |
| Aprobación de diseño | Con una GitHub App personal, para que un agente no pueda falsificarla. |
| Idioma | Interfaz y documentación de usuario en inglés por defecto, con opción en español. Código y comentarios en inglés. |
| GitHub Agent HQ | Descartado: exige otra suscripción y no usa tus cupos de Claude y ChatGPT. |
| Proyectos a dirigir | NaIA, enver, Oniel y el artículo y biografía de tu abuelo (`abuelo-enrique`). |
| Repos públicos | Aceptados por ahora: no se tratan como riesgo mientras tengan poco interés para terceros. |
| Cómo te habla NaIA | Además de interrumpirte poco, lo que tengas que saber o decidir se presenta claro, breve, ameno y visual: nada de texto denso y técnico. Si el asunto es complejo, con un diagrama o una imagen. Decidir debe ser rápido y sencillo. |
| Qué se aprueba y se actualiza solo (15 dic 2026) | Decidiste que un cambio que solo cambia la guía «Cómo funciona» (y documentación) pase la puerta de diseño solo, después de la revisión del agente que no lo escribió; cualquier otra pantalla te sigue esperando. Y que tu NaIA del Mac traiga sola lo nuevo de `main`, en unos diez minutos, en vez de esperar a que pulses: «Actualizar ya» lo trae al momento. Detalle: `docs/design-gate/README.md` y el capítulo 7 de la guía. |
| Qué modelo de Claude se usa (23 dic 2026) | Opus 5.6 para cualquier tarea, también las exigentes: ya no hace falta Fable. Las rutinas de claude.ai están en «Default», que hoy es ese modelo y cambiará cuando Claude cambie el suyo. El nivel de una tarea sigue diciendo con cuánto esfuerzo se hace y si antes lees su plan. Los modelos de Codex no cambian. |
| Dónde pides el trabajo (11 dic 2026) | De momento, lo más simple: pides el trabajo de cada motor en su propia app y apruebas en NaIA. Hoy eso es el trabajo de Claude, en el proyecto de Claude del repositorio. El 15 de diciembre cambiaste esto para Codex: su trabajo lo pides en NaIA (sección 4, «Tu decisión»). "Pedir un cambio", "Lanzar en Claude" y la lista de sesiones siguen como están. Que NaIA sea la única entrada para las dos suscripciones queda como idea para investigar más adelante (sección 4 y "Preguntas que quedan para ti"). |

**Conclusión de la investigación.** Ninguno de los dos proveedores ofrece una API para listar, leer o parar sesiones cloud de suscripción, pero sí vías oficiales para crearlas y enviarles mensajes. Por eso NaIA no debe ser un "cliente de sesiones", sino una **cabina sobre GitHub**: GitHub es la fuente de verdad (issues, etiquetas, PRs, checks, despliegues) y los proveedores son motores que se lanzan y se dirigen con adaptadores finos.

**Lo que dice tu propio historial.** En enver lanzar ya funciona (fusión 6–15 minutos tras abrir el PR, 36 despliegues sin fallo). El dolor está en el **retrabajo visual** (hasta 5 PRs de arreglo por función) y en la **visibilidad** entre repos. El MVP ataca eso primero.

---

## 1. Tu blueprint y enver: qué reutilizar y qué falta

Analizado: `~/Documents/full-stack-blueprint` (v0.16.1, igual que GitHub) y `~/Documents/enver` (leído de `origin/main`; anclado a la plantilla v0.11.0, issue #85 abierto para actualizar).

**Reutilizable tal cual** (rutas en `full-stack-blueprint/template/`):

- **Contrato de autonomía** en `AGENTS.md.jinja`: cola con etiqueta `approved` (l. 130–133), "Decide; do not ask" y la lista cerrada de "Ask first" (l. 143–151), test antes que código (l. 152–155), "When to stop" tras tres intentos → `parked` (l. 158–162), niveles light/standard/demanding (l. 216–220), "Merge on green / Merging is deploying" (l. 244–251).
- **Skills** en `.agents/skills/` (con `.claude/skills` como enlace): `take-the-next-issue` (pensada como prompt completo de una sesión desatendida), `ship-a-change` (secciones del PR y alternativa REST cuando `gh` no funciona en cloud), `write-an-issue`, `look-at-production`, `change-the-api`.
- **Arranque cloud**: `.claude/settings.json` (hook `SessionStart`) + `scripts/cloud-setup.sh.jinja`. La versión de enver, que hace lo lento en segundo plano, es mejor.
- **GitHub**: `scripts/github-setup.sh` (etiquetas y cola), `.github/ISSUE_TEMPLATE/task.yml` (Level / Why / What to do / Rules to keep / Done when / Out of scope).
- **CI**: `.github/workflows/ci.yml.jinja` con los checks agregados `Backend` y `Frontend`, acciones fijadas por SHA y zizmor; `dependabot.yml.jinja` con espera de 7 días.
- **De enver**: `.github/workflows/blocked.yml` y el job `notify` de `deploy.yml` (resuelven que GitHub no te avisa porque los agentes actúan con tu cuenta), `.codex/environments/environment.toml`, `docs/design.md`.

**Lo que falta para "yo solo decido qué y el diseño"**:

1. **Orquestador**: el blueprint lo excluye a propósito ("ships no orchestrator"). Es la razón de ser de NaIA.
2. **Revisión automática obligatoria**: el "segundo par de ojos" es hoy una sesión manual. En enver hay cero reviews de GitHub.
3. **Puerta de diseño**: no hay capturas en los PR ni forma de que apruebes lo visual antes de fusionar.
4. **Reclamo de tareas fiable**: en cloud no se asigna el issue (`ship-a-change` l. 117) y el PR aparece mucho después; dos sesiones pueden coger la misma tarea.
5. **Rutas de control sin vigilancia**: `what-changed.sh.jinja` (l. 36, 39) excluye `.claude/*` de ambos checks, así que un PR que cambie los hooks pasa sin comprobación.
6. **Protección de `main` y auto-merge** son pasos manuales; los PR de Dependabot se quedan sin atender (enver #142, #143).
7. **Estado legible por máquina**: las etiquetas difieren entre proyectos en significado, no solo en idioma (enver tiene `bloqueada` y `en curso`; el blueprint lo carga todo en `parked`).
8. **Entorno Codex Cloud** en la plantilla, **avisos** en la plantilla (solo enver los tiene) y control de concurrencia global.

**Lo que encaja mal para construir NaIA con el blueprint**: no hay opción "local, sin despliegue" (`api_deploy`), la base de datos es PostgreSQL o nada, no sirve el frontend compilado desde el mismo proceso, y la espera de 7 días en dependencias bloquea herramientas que cambian cada semana (las CLIs de los proveedores deben quedar fuera de los lockfiles).

---

## 2. Mejores prácticas a finales de 2026

Las páginas de documentación de Claude Code y Codex no muestran fecha: se citan como "consultado 9 dic 2026".

| Tema | Recomendación actual | Fuente |
|---|---|---|
| Instrucciones | Archivo corto (< 200 líneas): solo lo que el agente no puede descubrir del repo. `CLAUDE.md` con `@AGENTS.md`. Codex corta en `project_doc_max_bytes` (32 KiB por defecto). | [Claude Code best practices](https://code.claude.com/docs/en/best-practices) y [memory](https://code.claude.com/docs/en/memory) (consultado 9 dic 2026); [Codex AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md.md) (ídem); [OpenAI, Harness engineering](https://openai.com/index/harness-engineering/) (11 feb 2026) |
| Skills | Todo procedimiento repetido va a una skill; las de efectos (deploy, release) solo las invoca la persona. En cloud solo cargan las del repo. | [Claude Code skills](https://code.claude.com/docs/en/skills) (consultado 9 dic 2026) |
| Hooks | Lo que debe cumplirse siempre va en hooks y reglas de denegación, no en prosa. | [Hooks](https://code.claude.com/docs/en/hooks) (consultado 9 dic 2026); [Codex hooks](https://learn.chatgpt.com/docs/hooks.md) (ídem) |
| Subagentes | Útiles para lectura en paralelo y para un revisor independiente; cuestan más tokens. | [Subagents in Claude Code](https://claude.com/blog/subagents-in-claude-code); [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents.md) (consultado 9 dic 2026) |
| Specs y planes | Tarea = Objetivo / Restricciones / **Hecho cuando**. Spec ligera; no hay evidencia de que el spec pesado ayude (Thoughtworks lo mantiene en "Assess" y avisa de la "documentation sprawl"). | Claude Code y Codex best practices (consultado 9 dic 2026); [Thoughtworks Radar](https://www.thoughtworks.com/en-us/radar/techniques) vol. 35 (nov 2026) |
| TDD y verificación | Dar al agente una comprobación pasa/falla y pedir evidencia (salida de comandos, capturas). Prohibir debilitar tests. Quien escribe no es quien juzga. | [Anthropic, Harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps) (24 mar 2026); [Simon Willison, Red/green TDD](https://simonwillison.net/guides/agentic-engineering-patterns/red-green-tdd/) (feb 2026) |
| CI como red | `main` protegida sin excepciones y checks obligatorios. Anthropic pide aprobación humana final; OpenAI deja fusionar a los agentes con puertas mínimas. | Claude Code best practices; OpenAI Harness engineering (11 feb 2026) |
| Revisión automática | Revisor que no escribió el código, idealmente de otro proveedor. La revisión humana es el cuello de botella: reservarla para lo de riesgo. | [Claude Code Review](https://claude.com/blog/code-review) (9 mar 2026); [Codex en GitHub](https://learn.chatgpt.com/docs/third-party/github.md) (consultado 9 dic 2026); Thoughtworks vol. 35 ("Risk-tiered human oversight") |
| Paralelismo | Un checkout por sesión; 2–5 tareas independientes que no toquen los mismos ficheros. | Claude Code y Codex best practices |
| Seguridad | Inyección por issues y comentarios (caso "Clinejection", 17 feb 2026): no dar herramientas de escritura a disparadores no fiables. Secretos como "network secrets", no variables de entorno. | [Post-mortem de Cline](https://cline.bot/blog/post-mortem-unauthorized-cline-cli-npm); [Simon Willison](https://simonwillison.net/2026/Mar/6/clinejection/) (6 mar 2026); [Cloud environments](https://code.claude.com/docs/en/cloud-environments) |

Tu blueprint ya cumple la mayoría. Los huecos respecto a estas prácticas: revisor independiente obligatorio, evidencia visual y reglas críticas en hooks.

---

## 3. Control externo de las sesiones cloud

Leyenda: **V** = verificado en documentación oficial o en la CLI instalada · **I** = inferido · **No** = no existe o no está documentado.

### Claude Code cloud (claude.ai/code, suscripción)

| Operación | Cómo | Estado |
|---|---|---|
| Crear | `POST https://api.anthropic.com/v1/claude_code/routines/{id}/fire` con token por rutina; devuelve `claude_code_session_id` y `claude_code_session_url`. La rutina (repo + entorno + prompt) se crea solo en la web. | **V** ([routines-fire](https://platform.claude.com/docs/en/api/claude-code/routines-fire), comprobado por mí) |
| Crear sin NaIA | Rutina con disparador de GitHub (eventos de PR, issue, release) o de horario (mínimo 1 hora). | **V** ([routines](https://code.claude.com/docs/en/routines)) |
| Crear (alternativa) | `claude --cloud "tarea"` desde la CLI con sesión iniciada | **V** (ayuda de tu CLI 2.1.332); salida JSON: **No** documentada |
| Enviar mensaje | `claude -p "msg" --cloud <session-id> --output-format json` → `{ok, session_id, url}` | **V** ([claude-code-on-the-web](https://code.claude.com/docs/en/claude-code-on-the-web), comprobado por mí) |
| Listar | Solo interactivo. `claude agents --json` lista solo sesiones **locales**. | **No** hay API |
| Parar | Solo en la interfaz web (Stop / Archive) | **No** hay API |
| Leer estado | Sin API. Los hooks del repo (`Notification`, `SessionEnd`, `Stop`; también de tipo `http`) sí se ejecutan en sesiones cloud de un solo repo. | Hooks: **V**. Que puedan escribir en GitHub o alcanzar una URL propia: **I** |
| Leer resultado | Rama `claude/*`, PR y checks por la API de GitHub. Transcripción: sin API. | **I** / **No** |
| Autenticación | Token por rutina para `/fire`; login de claude.ai en la CLI para mensajes (caduca a los 30 días). No acepta API keys. | **V** |
| Límites | 30 disparos/hora por rutina, 100/hora por cuenta, sin clave de idempotencia. Rutinas en "research preview". Tope de concurrencia: existe, número no documentado. | **V** |
| Portátil dormido | Sigue ejecutándose; cuenta contra tu plan, sin cargo por la VM. | **V** |

Otras superficies: **Remote Control** no sirve (necesita tu equipo encendido, **V**). **Agent SDK / `claude -p`** dan control total pero corren en tu máquina. **Claude Managed Agents** tiene API completa pero se factura por API: descartado. **Auto-fix** hace que una sesión cloud vigile su PR y reaccione a fallos de CI y comentarios de revisión (**V**). **Claude Code Review** gestionado es solo Team/Enterprise (**V**).

### Codex Cloud (ChatGPT, suscripción)

| Operación | Cómo | Estado |
|---|---|---|
| Crear | `codex exec --cloud --json "prompt"`, ejecutado en una carpeta cuyo `origin` sea el repositorio (CLI 0.175.0 o posterior). La primera línea de salida trae el identificador del hilo. No hace falta `--env` ni un entorno. | **V** ([notas de la versión](https://github.com/openai/codex/releases/tag/rust-v0.175.0); comprobado el 11 dic 2026 con la 0.177.1) |
| Enviar mensaje | `codex exec --cloud resume <THREAD_UUID> "msg"`. Solo cuando el hilo no está trabajando: si lo está, la CLI lo rechaza. | **V** (comprobado el 11 dic 2026) |
| Listar | Solo interactivo (`codex agents`). | **No** en la CLI nueva |
| Parar | SIGINT mientras el proceso está conectado. Cortar el proceso de otra forma (SIGTERM, SIGKILL, suspensión) no para la tarea. | **V** (comprobado el 11 dic 2026) |
| Leer estado | Eventos JSONL solo mientras se está conectado; el proceso muere al suspenderse el Mac. Sale con error si la tarea pide aprobación o respuesta. | **V** |
| Leer resultado | Mensaje final si se sigue conectado; rama `codex/*`, PR y checks por GitHub. El agente abre el PR por sí mismo, pide su revisión y lo fusiona en verde, como dice `AGENTS.md`. | **V** (comprobado el 11 dic 2026) |
| Modelo y esfuerzo | El modelo, al crear el hilo (`-m <modelo>`); un mensaje posterior no lo cambia. El esfuerzo no se puede elegir desde `codex exec --cloud`. | **V** (comprobado el 11 dic 2026) |
| Revisar PRs | `@codex review` en GitHub, incluida en el plan. La revisión automática sin pedirla no se ha visto funcionar. | **V** ([Codex en GitHub](https://learn.chatgpt.com/docs/third-party/github.md); comprobado el 10 dic 2026) |
| Encargar una tarea por comentario | `@codex <tarea>` en un issue o un PR. Codex contesta en segundos y no arranca nada: pide un entorno del Codex Cloud "Legacy", que ya no se puede crear. | **No** (comprobado el 11 dic 2026) |
| Autenticación | Login de ChatGPT en `~/.codex/auth.json` (se renueva solo); una máquina por fichero. No hay API pública ni webhooks. | **V** |
| Portátil dormido | Sigue ejecutándose; cuenta contra tu plan. Lo que gasta no se puede leer por programa. | **V** (comprobado el 11 dic 2026) |

**Aviso importante**: tu Mac tiene `codex-cli 0.165.0`, donde aún existen `codex cloud exec | list --json | status | diff`. La 0.175.0 (9 dic 2026) **eliminó** esos comandos y añadió `codex exec --cloud`, que es lo que se probó el 11 dic 2026 con una copia de la 0.177.1 instalada aparte (`~/.naia-spike/`), sin tocar la tuya. `codex exec --cloud` solo aparece en las notas de versión, no en la referencia de la CLI, y hubo cuatro versiones en tres días: el adaptador de Codex sigue siendo la pieza más inestable del plan.

### Lo que hoy no se puede hacer por vías oficiales

1. Listar sesiones cloud o leer su estado o transcripción por API (ninguno de los dos).
2. Parar una sesión cloud por programa (Claude: nunca; Codex: solo si sigues conectado).
3. Recibir webhooks de "terminó" o "necesita respuesta".
4. Crear rutinas de Claude o entornos de Codex por API (alta manual por proyecto).
5. Un token duradero para dirigir sesiones de Claude (re-login cada 30 días).
6. Lanzar Codex Cloud sin una máquina con la CLI abierta (no tiene disparadores propios, y el comentario `@codex` en GitHub no arranca tareas: comprobado el 11 dic 2026).

Las vías no oficiales (endpoints internos de claude.ai o chatgpt.com, automatizar el navegador) chocan con los términos de uso y cambian sin aviso: **no se usan**.

---

## 4. Herramientas existentes

| Herramienta | Qué hace | Por qué no basta |
|---|---|---|
| App de escritorio de Claude y app de Codex | Ya gestionan bien sus propias sesiones cloud (lista, transcripción, parar, PRs). | Cada una solo ve las suyas; no hay vista por proyecto entre proveedores. **NaIA enlaza a ellas, no las rehace.** |
| [GitHub Agent HQ](https://github.blog/changelog/2026-02-04-claude-and-codex-are-now-available-in-public-preview-on-github/) (4 feb 2026) | Asignar issues a Claude, Codex o Copilot y seguirlos desde GitHub. | Requiere Copilot Pro+ y factura por Copilot, no usa tus suscripciones. Es lo más parecido a tu visión. |
| [Linear + Codex](https://learn.chatgpt.com/docs/third-party/linear) y Linear coding sessions | Asignar un issue a Codex lanza una tarea cloud con tu plan. | Claude en Linear se factura por créditos de Linear; añade otra herramienta de tareas. |
| Conductor, Vibe Kanban, Nimbalyst, Happy, Claude-Code-Agent-Monitor | Orquestan o controlan CLIs **locales**. | Necesitan tu equipo encendido. (Fuentes secundarias; el estado de Conductor y Vibe Kanban es confuso a nov 2026.) |
| OpenHands, background-agents (OpenInspect), ProPR | Agentes en segundo plano autoalojados. | Infraestructura propia y pago por API. |
| [Claude Projects](https://code.claude.com/docs/en/claude-projects.md) (beta pública; visto el 11 dic 2026) | Una conversación con un coordinador que reparte el trabajo en hilos. Cada hilo es una sesión cloud, que sigue con el portátil cerrado. Tiene su propia lista "Waiting on you" y entra en tu plan de Claude. | Solo Claude. No trae puerta de diseño ni revisión cruzada: las pone el repositorio. No hay API ni CLI para crear un proyecto o leer su estado, así que NaIA no puede arrancarlo ni ver sus hilos ni sus preguntas. Los hilos cloud no ejecutan los hooks de `.claude/settings.json` ni cargan `.mcp.json`, y reciben los conectores de tu cuenta. **Probado una vez** (nota de abajo). |
| [Dots de ChatGPT](https://learn.chatgpt.com/docs/dots.md) (visto el 11 dic 2026) | Un agente permanente que reparte trabajo y puede crear tareas de Codex Cloud con el ordenador apagado ([tareas y memoria](https://learn.chatgpt.com/docs/dots/tasks-and-memory.md)). | Sin probar. Su documentación no dice que un dot vigile GitHub, siga `AGENTS.md` ni abra pull requests por sí mismo. Antes de probarlo se te pregunta. |
| [Cloudroom](https://cloudroom.dev) (visto el 11 dic 2026) | Claude Code y Codex en la nube de Cloudroom, con tus suscripciones. | 50 $ al mes el plan Pro, y guarda tus logins, cifrados, en su servicio. Sin puerta de diseño ni revisión cruzada obligatoria. |

No he encontrado ninguna herramienta que dirija a la vez las sesiones cloud de **suscripción** de ambos proveedores. El hueco es real pero estrecho: vista entre repos y proveedores, puerta de diseño y bandeja de "necesita tu atención".

A 11 de diciembre de 2026 eso sigue siendo cierto con dos matices. Cloudroom sí lleva los dos motores con tus suscripciones, pero en su propia nube y a cambio de guardar tus logins. Claude Projects coordina bien el trabajo de Claude, y solo el de Claude. Ninguna de las herramientas de la tabla tiene puerta de diseño con antes y después ni revisión cruzada obligatoria: eso sigue siendo lo propio de NaIA.

**Prueba del 11 de diciembre de 2026: un proyecto de Claude con las puertas de NaIA.** Aprobaste la prueba, no un cambio de forma de trabajar. Se hizo una sola petición en un proyecto de Claude sobre `ebotiab/naia-sandbox`: dos cambios pequeños, cada uno en su hilo.

| Qué | Resultado |
|---|---|
| Un cambio que no se ve (`naia-sandbox#65`) | El hilo pidió la revisión a los 8 segundos de abrir el pull request, sin que el proyecto dijera nada de revisar. `Review` pasó y se fusionó solo, 3 minutos y medio después de tu petición. |
| Un cambio visible (`naia-sandbox#66`) | Pasó `Review` y quedó retenido por `Design`. NaIA lo enseñó en "Te necesita", por diseño, y el coordinador te dijo que lo aprobaras en NaIA. Quedó abierto para ti. |
| La pregunta de un hilo | Te llegó en la conversación del proyecto y en "Waiting on you". No se creó ningún issue, así que NaIA no la ve. |
| Gasto | 5,2 M de tokens, 5 M de ellos lecturas de caché. Qué parte de tu cupo semanal es eso no se pudo leer. |

Lo que no se probó: un trabajo grande, las capturas de antes y después con un hilo (la puerta de `naia-sandbox` decide solo por rutas y no hace capturas: `naia-sandbox#26` sigue abierto), cuánto cupo semanal gasta un proyecto, una pregunta que necesite un issue (un plan, una revisión que no se resuelve) y un hilo retomado tras una pausa larga. En enver la prueba de Projects no tiene cerrojo: su `main` solo exige `Backend` y `Frontend` (la puerta sigue en `enver#156`, sin fusionar), así que ahí lo visual se retiene con una instrucción escrita.

La investigación recomendó que un proyecto de Claude coordine el trabajo de Claude y que NaIA se quede con las dos puertas (`Design` y `Review`), el tablero y la bandeja "Te necesita"; el dot, fuera hasta probarlo.

**Tu decisión, el mismo 11 de diciembre de 2026**, con tus palabras:

> De momento creo que podemos empezar con la opción más simple que es tener las dos puertas, pero para el futuro podríamos investigar la posibilidad de NaIA como única puerta que pudiera interactuar con ambas suscripciones tal y como logro hacer desde sus apps y así simplificar la estrategia puesto que desde un mismo sitio podría lograr lo que antes tenía que hacer desde dos apps separadas.

Aquí "puerta" es el sitio desde el que pides el trabajo, no las puertas `Design` y `Review`, que no cambian. Lo que se entiende de tus palabras:

| Qué | Estado |
|---|---|
| El trabajo de Claude lo pides en el proyecto de Claude del repositorio, y apruebas en NaIA. | Hoy. Probado una vez, en `naia-sandbox`. |
| El trabajo de Codex lo pides en NaIA, y apruebas en NaIA. | Hoy, desde el 15 de diciembre de 2026 (tu decisión de ese día, abajo): «Lanzar en Codex» en una tarea `light` o `standard` lista (`ebotiab/naia#29`, `docs/launch/README.md`), y Claude revisa lo que escribe Codex (`docs/review-gate/README.md`). Falta tu prueba desde NaIA en `naia-sandbox`. Pedir a Codex con tus palabras es `ebotiab/naia#43`, sin aprobar. |
| NaIA como única entrada para las dos suscripciones. | Una idea para investigar más adelante. El 14 de diciembre dijiste más y el 15 se investigó (abajo). |
| "Pedir un cambio", "Lanzar en Claude" y la lista de sesiones. | Siguen como están: no has pedido retirarlos. |

**Tu enfoque, el 14 de diciembre de 2026**, después de probar los proyectos de Claude, con tus palabras:

> En Claude ahora existen los claude projects en modo beta. Y los estoy probando y me están gustando porque cumplen con lo que en un principio buscaba implementar en NaIA pero ahora ya veo innecesario: tener un sitio donde poder simplemente escribir sobre cualquier asunto relacionada a un proyecto y que fuera la misma IA quien gestionara las sesiones que se crearan (eligiendo el mejor contexto, modelo y modo para ello) para contestar y resolverlo, y todo desde un servidor externo en la nube en vez de desde mi portátil local. Por lo que ahora el enfoque por el que creo que NaIA podría seguir siendo útil sería el de unificar mi cuenta de claude code y codex en una única plataforma y poder coordinar ambos en un mismo lugar.

Lo que se entiende de tus palabras. Es una dirección, no un encargo: no pediste construir ni retirar nada.

| Qué | Estado |
|---|---|
| Escribir sobre cualquier asunto de un proyecto y que la IA reparta el trabajo en sesiones en la nube. | Lo hace el proyecto de Claude. En NaIA ya no lo ves necesario, así que no se construye más de eso. |
| "Pedir un cambio", "Lanzar en Claude" y la lista de sesiones. | Siguen funcionando. Son esa parte que ya no ves necesaria, pero no has pedido retirarlas: retirarlas sería una tarea, y aprobarla es tuyo. |
| NaIA como el sitio que une tu cuenta de Claude Code y la de Codex y coordina las dos. | Pasa de "idea para más adelante" a ser el enfoque. Se investigó el 15 de diciembre (abajo) y elegiste «NaIA para Codex». Construirlo sigue sin estar aprobado. |
| Lo que NaIA ya reúne hoy de los dos. | El tablero y "Te necesita" con los cambios de ambos, tu aprobación de lo visual, y la revisión cruzada: Codex revisa lo que escribe Claude y Claude lo que escribe Codex. |
| Un proyecto de Claude para el propio repositorio de NaIA. | Creado ese día, a petición tuya, con el nombre "NaIA". Ese mismo día su primer hilo preparó su máquina como dicen las instrucciones y pasó `make check` entero (15 pasos, 290 pruebas de navegador) en unos 4 minutos, sin cambiar nada. Después, el primer cambio de un hilo ahí (`ebotiab/naia#38`) hizo el camino entero: pidió la revisión 4 segundos después de abrirse, Codex encontró una frase vieja, el hilo la corrigió y la segunda revisión salió limpia a los 3 minutos y medio de abrirse. Luego esperó tu aprobación con las capturas de 4 pantallas, la diste en NaIA y se fusionó solo, 17 minutos después de abrirse. |

`docs/projects/README.md` tiene qué necesita un repositorio, la prueba con sus tiempos y cómo quedó el proyecto de NaIA.

### NaIA como el sitio que une Claude Code y Codex (investigación del 15 de diciembre de 2026, `ebotiab/naia#35`)

Pediste la investigación de `ebotiab/naia#35` con un cambio: NaIA ya no tiene que ser el sitio donde escribes las peticiones y se reparten las sesiones, porque eso te lo da el proyecto de Claude. Lo que falta es unir a los dos motores: pedirle trabajo a Codex, ver en un sitio lo que hacen ambos, y que sus preguntas y tus respuestas pasen por ahí. No se escribió código ni se lanzó ninguna sesión.

Leyenda: **Probado** (con qué y qué salió) · **Deducido** · **No se sabe**.

| # | Punto | Lo que se sabe |
|---|---|---|
| 1 | Pedir | Ya no hay una caja que elija motor. A Claude le pides en su proyecto; en NaIA, «Pedir un cambio» pasaría a pedir solo a Codex. La regla del 9 de diciembre (Codex hace `light` y `standard`; Claude, `demanding` y lo que toca el diseño) se cumple por dónde escribes: si la sesión de Codex ve que lo pedido es `demanding`, se para y te lo dice como pregunta, y lo pides en el proyecto. **Deducido.** Darle a Codex una petición necesita que pueda recibir tus respuestas (`ebotiab/naia#31`): `take-a-request` puede tener que preguntarte. |
| 2 | Lanzar Codex | `codex exec --cloud --json` desde el Mac: la tarea sigue sola, con el Mac dormido, y abre su PR (**Probado** el 11 dic, comprobación 9). La versión publicada el 15 dic, 0.177.4, sigue teniendo `exec --cloud` y trae una orden nueva, `codex queue --thread <id> --message <texto>`, para dejar un mensaje a una sesión (**Probado**: su ayuda, leída instalada aparte en una máquina de prueba, sin iniciar sesión). Si `queue` llega a un hilo en la nube que está trabajando, lo que hoy `resume` rechaza: **No se sabe**. Las páginas oficiales de OpenAI no se pudieron leer ese día: la red del hilo no las abre. |
| 3 | Lanzar Claude | Con el cambio, NaIA no lanza a Claude: lo pides en el proyecto. Probar si una tarea programada dentro de un proyecto acepta el disparador por API ya no hace falta, y no se probó. |
| 4 | Con el Mac apagado | Claude: pides, contestas y ves todo en el proyecto, también desde el móvil (**Probado** en los hilos de este proyecto). Codex: pedir y contestar desde NaIA necesita el Mac encendido unos segundos; con el Mac apagado usas la app de Codex, y eso no pasa por NaIA (**Deducido**). Un dot de ChatGPT que lance a Codex sin el Mac: sin probar, y es una pregunta aparte. |
| 5 | Preguntas y respuestas | Codex: la tarea escribe la pregunta en su issue (`ask-the-owner`), NaIA te la enseña como tarjeta y tu respuesta le llega con `resume` cuando el hilo no trabaja (`ebotiab/naia#31`). Que una tarea de Codex pregunte, espere y siga tras tu respuesta: **No se sabe**, nunca se ha probado. Claude: las preguntas de los hilos te llegan solo en el proyecto; NaIA no las ve porque no hay forma oficial de leerlas (**Probado** el 11 dic en `naia-sandbox`). |
| 6 | Lo que cuesta mantenerlo | Ver la tabla de abajo. |

| Pieza | Sobre qué se apoya | Cómo está esa base | Qué se rompe primero | Cómo se entera NaIA |
|---|---|---|---|---|
| Lanzar Codex | `codex exec --cloud` | Solo en las notas de versión; cinco versiones del 9 al 15 de diciembre | Que cambie o desaparezca la orden o su salida JSON | Comprueba la versión antes de lanzar; un lanzamiento sin `thread.started` queda como «no se sabe» |
| Responder a Codex | `codex exec --cloud resume` (o `codex queue`) | Igual | Que un hilo ocupado rechace el mensaje | La orden sale con error; NaIA te dice que lo intentes en un momento |
| Ver lo de los dos | La API de GitHub y quién abrió cada PR (`performed_via_github_app`) | Estable y documentada | Poco probable | Las pruebas con respuestas grabadas |
| Aprobar diseño y revisión cruzada | Estados de GitHub, `@codex review`, la rutina revisora de Claude | Estados: estables. Revisión de Codex: documentada. Rutinas: «research preview» | La rutina revisora | `Review` se queda pendiente y el PR sale en «Te necesita» |
| Lanzar Claude y avisarle («Pedir un cambio», «Lanzar en Claude») | `/fire` de una rutina y `claude --cloud` | «Research preview»; el acceso de la CLI caduca cada 30 días | El acceso caducado | Hoy, el aviso del envío. Con la recomendación esta pieza se deja de usar |

**Recomendación: NaIA para Codex, el proyecto para Claude.** NaIA es donde pides a Codex, donde ves el trabajo de los dos y donde apruebas; a Claude le pides en su proyecto. No es la puerta única de la tarea 35: con lo oficial de hoy no lo puede ser, porque los hilos de Claude no se pueden leer desde fuera.

| Qué haces | NaIA para Codex (recomendada) | Dos puertas (la otra opción) |
|---|---|---|
| Pedir a Claude | En el proyecto | En el proyecto |
| Pedir a Codex | En NaIA, Mac encendido; si está apagado, en la app de Codex | En la app de Codex |
| Ver lo de los dos | En NaIA | En NaIA |
| Preguntas de Codex | Tarjeta en NaIA, Mac encendido | En la app de Codex; NaIA no las ve |
| Preguntas de Claude | En el proyecto | En el proyecto |
| Lo que hay que construir | `ebotiab/naia#29`, `#30` (más pequeña), `#31`, `#32` y la caja «Pedir a Codex» (`ebotiab/naia#43`) | Nada |
| Lo que hay que mantener | El adaptador de Codex, que es la pieza más inestable | Nada nuevo |

Lo que tendrías que hacer a mano: una vez, iniciar sesión con tu cuenta de ChatGPT en una copia aparte de Codex en el Mac, como en la comprobación 9; tu Codex no se toca.

**Qué sobra y qué perderías.** No pediste retirar nada; esto es lo que se perdería si lo pides:

| Parte | Con la recomendación | Qué perderías |
|---|---|---|
| «Pedir un cambio» | Pasa a ser «Pedir a Codex» | Que lo que pides a Claude quede en un issue y su plan te llegue como tarjeta en NaIA |
| «Lanzar en Claude» | Sobra | Mandar a Claude un issue aprobado con un toque; en el proyecto escribes «haz el issue N» |
| «Sesiones» | Se queda para las de Codex | Nada importante: hace falta para contestar a Codex |

Retirar la parte de Claude también quita el acceso de la CLI de Claude que caduca cada 30 días y el token de la rutina en el Llavero.

**La prueba más pequeña que podría tumbar la recomendación**, en `naia-sandbox` y con tu permiso, porque gasta cupo de Codex: una tarea de Codex que te pregunte, aparque su issue, reciba tu respuesta con `resume` (o `queue`) y siga hasta su PR. Si no sigue, Codex solo puede hacer tareas que no preguntan, y «Pedir a Codex» no tiene sentido.

**Tu decisión, el 15 de diciembre de 2026**: elegiste «NaIA para Codex». Qué pasa con cada tarea:

| Tarea | Queda |
|---|---|
| `ebotiab/naia#29` Lanzar en Codex | Sigue, y es la primera. Cambia: el botón ya no va junto a «Lanzar en Claude» como su pareja. Construida el 15 de diciembre (pull requests #45 y #46): mientras «Lanzar en Claude» exista, los dos botones salen juntos en un proyecto que tiene los dos. La prueba desde NaIA en `naia-sandbox` queda para ti, desde tu Mac. |
| `ebotiab/naia#30` Motor, modelo y esfuerzo por nivel | Cambia: queda solo el modelo de Codex según el nivel; el motor lo decide dónde pides y la parte de Claude sobra. |
| `ebotiab/naia#31` Contar a Codex tu respuesta | Sigue, y es la que prueba la recomendación. |
| `ebotiab/naia#32` Lanzar varias antes de dormir el Mac | Sigue, solo para Codex, después de #29 y #30. |
| `ebotiab/naia#43` Pedir a Codex | Nueva, sin aprobar. |

Nada de esto está aprobado para construir: cada tarea es tuya de aprobar.

---

## Arquitectura recomendada

**App web local en tu Mac, con GitHub como fuente de verdad, la cola avanzando en la nube y adaptadores finos por proveedor.**

```
┌─ Tu Mac ───────────────────────────────────────────────┐
│ NaIA (FastAPI + React, solo 127.0.0.1)                 │
│  ├─ Lector de GitHub (gh) → tablero y bandeja          │
│  ├─ Revisión de diseño: capturas antes / después       │
│  ├─ Adaptador Claude: /fire · claude -p --cloud        │
│  └─ SQLite (sesiones y registro de acciones) · Keychain│
└──────────────┬──────────────────────┬──────────────────┘
               │ lanzar / mensaje     │ leer / aprobar / fusionar
        ┌──────▼──────┐        ┌──────▼──────────────────┐
        │ Claude cloud│◀───────│ GitHub (por proyecto)   │
        │ (rutinas)   │ evento │ issues · PRs · checks   │
        │ Codex revisa│───────▶│ capturas · despliegues  │
        └─────────────┘  PRs   └─────────────────────────┘
```

1. **GitHub es la fuente de verdad.** Tarea = issue con el formulario del blueprint. NaIA deriva el tablero solo de GitHub (una consulta por repo cada 30 s), así que al abrir el portátil se pone al día sin haber perdido nada. La base local guarda únicamente lo que no se puede reconstruir: sesiones lanzadas y registro de acciones.
2. **La cola avanza sin tu Mac, con los dos motores.** Una tarea ya lanzada sigue en la nube en ambos proveedores. Lo que un portátil dormido no puede hacer es *lanzar la siguiente*. Claude lo resuelve con rutinas (disparador de GitHub o de horario, prompt = skill `take-the-next-issue`). Codex no tiene disparadores propios, así que hay tres vías, por este orden:
   - **Lote**: lanzar varias tareas de Codex desde NaIA antes de cerrar el portátil. Comprobado el 11 dic 2026: cada tarea necesita el Mac unos diez segundos y después sigue sola, también con el Mac dormido.
   - **Despachador**: la rutina de Claude asigna tareas a Codex con un comentario `@codex` en el issue. Comprobado el 11 dic 2026 que **no funciona hoy**: el comentario de una sesión de Claude llega a Codex con el Mac dormido, pero Codex no arranca la tarea (depende del Codex Cloud "Legacy", que ya no admite entornos nuevos).
   - **Host siempre encendido**, si el lote no basta: es lo único que hoy permitiría a Codex coger la *siguiente* tarea sin tu Mac.

   **Reparto por nivel**: Codex hace el volumen (`light`, `standard`); Claude hace lo `demanding`, lo sensible al diseño y la revisión. NaIA propone motor, modelo y esfuerzo según el nivel y tú puedes cambiarlo. NaIA es la cabina, no el despachador.
3. **Estados unificados**, derivados de GitHub:

   | Estado | Se deriva de |
   |---|---|
   | Idea | Issue abierto sin `approved` |
   | Lista | `approved`, sin reclamo ni PR |
   | En curso | Reclamo o rama, sin PR. Marca "parada" si no hay actividad en un tiempo según el nivel |
   | Comprobando | PR abierto con CI o revisión pendientes |
   | **Te necesita** | Etiqueta de bloqueo, diseño pendiente con lo demás en verde, sesión parada o despliegue fallido |
   | Publicando | PR fusionado, despliegue aún sin confirmar |
   | Hecha | Issue cerrado y despliegue correcto |

4. **Puerta de diseño en dos pasos.** Un filtro de rutas decide si se generan capturas; la **diferencia de píxeles** decide si te necesita (así un PR de Dependabot o una refactorización no te interrumpen). El check `Design` es un estado sobre el commit exacto, evaluado por un workflow que usa la definición de `main` y no la del PR. Comprobado el 9 dic 2026 en `naia-sandbox`: funciona con el disparador `workflow_run` (cuando arranca la CI); el previsto inicialmente, `pull_request_target`, está bloqueado por GitHub en repos públicos desde el 2 dic 2026. Tú apruebas en NaIA viendo antes / después; NaIA marca el estado y fusiona. Si el agente empuja otro commit, la aprobación caduca.
5. **Capturas deterministas.** Sobre los tests e2e con API simulada que ya tiene el blueprint (`e2e/api.ts.jinja`), con reloj congelado y sin animaciones. CI renderiza `main` y el PR en la misma máquina (sin imágenes guardadas en el repo), en escritorio, móvil, WebKit iPhone y modo oscuro: varias rondas de enver fueron defectos solo de iOS.
6. **Las sesiones con puerta terminan antes.** Un PR visual acaba la sesión en "CI verde, esperando diseño" en vez de quedarse sondeando horas. `write-an-issue` separa la parte de API (se fusiona en verde) de la parte visual (espera tu OK), para que un PR en espera no bloquee la cola.
7. **Revisión cruzada obligatoria.** Cada PR lo revisa el motor contrario: Codex revisa los de Claude (revisión automática incluida en tu plan) y una rutina revisora de Claude revisa los de Codex. Esto último está sin construir, y hace falta: el 11 dic 2026 una tarea de Codex pidió la revisión de su propio PR y Codex se la pasó. `Review` es un check obligatorio ligado al commit: máximo dos rondas con auto-fix y después pasa a "Te necesita". Las rutas de control (`.claude/`, `.github/`, `AGENTS.md`, `.agents/`) exigen tu aprobación igual que lo visual.
8. **Lanzar una sola vez.** `/fire` no es idempotente: NaIA anota la intención con un código único antes de disparar, nunca reintenta un resultado dudoso, y la sesión reclama el issue con un comentario que lleva ese código y su identificador. Si hay un reclamo anterior, cede. Así también se adoptan las sesiones lanzadas desde las apps oficiales (por prefijo de rama `claude/` o `codex/` y `Closes #N`).
9. **Cada cosa que te llega es una tarjeta de decisión.** Todo lo que aparece en "Te necesita" tiene la misma forma: qué pasa en una frase, por qué importa, las opciones con la recomendada marcada, y un botón por opción. Lleva una imagen cuando ayuda: el antes y el después en un cambio visual, un diagrama en algo complejo. Los agentes no te escriben en bruto: una skill (`ask-the-owner`) les obliga a preguntar en ese formato, y NaIA reescribe en lenguaje llano lo que llegue técnico. El detalle técnico queda a un clic, nunca delante.
10. **Adaptadores mínimos**: capacidades, salud (versión, sesión iniciada, caducidad), lanzar, enviar, parar y URL. "Parar" es mejor esfuerzo: mensaje de parada y enlace a la app oficial. Transcripción y diff en vivo se ven en claude.ai o ChatGPT.
11. **NaIA se construye con tu blueprint** (FastAPI + React), con tres desviaciones: SQLite, sin destino de despliegue y sin cuentas. La desarrollan agentes cloud en Linux: los adaptadores se prueban en CI contra CLIs simuladas con respuestas grabadas; `make smoke` real solo en tu Mac. Como ejecuta código escrito por agentes con tus credenciales, escucha solo en 127.0.0.1 y valida origen y token. Actualizarla fue una acción tuya explícita hasta el 15 de diciembre de 2026; desde entonces se actualiza sola, porque todo lo que llega a `main` ya ha pasado las comprobaciones, el revisor y, si cambia lo que ves, tu aprobación.

**Alternativas descartadas**

| Alternativa | Por qué no |
|---|---|
| App nativa (SwiftUI) | Los agentes cloud corren en Linux: no pueden compilarla ni probarla. Se puede envolver la web más adelante (barra de menús). |
| Web desplegada desde el inicio | Enviar mensajes a Claude y lanzar Codex exige CLIs con tu login: habría que guardar credenciales de suscripción en un servidor. Fase posterior. |
| APIs de pago (Managed Agents, Agents API) | Control completo, pero fuera de tu decisión. Quedan como salida si las vías de suscripción se cierran. |
| Base de datos propia como fuente de verdad | Duplicaría GitHub y se desincronizaría con cada sesión lanzada desde las apps oficiales. |
| Puerta de diseño en el despliegue (GitHub Environments) | Un cambio visual pendiente bloquearía todos los despliegues posteriores, y rechazarlo exigiría revertir. |
| Revisor Claude en GitHub Actions con token de suscripción | Pone una credencial tuya como secreto del repo, expuesta a workflows editados en un PR. Mejor una rutina revisora. |

---

## Riesgos principales

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Sin API de estado ni de parada | NaIA no sabe con certeza si una sesión sigue viva; "parar" no es garantizable. | Marca "parada" por inactividad; hooks `Notification` y `SessionEnd` que etiquetan el issue; enlace a la app oficial. |
| Los agentes actúan con tu identidad de GitHub | El propio agente podría marcar `Design` como aprobado. | Comprobado el 9 dic 2026: una sesión cloud de Claude **no puede** marcar `Design`, ni fusionar con la puerta pendiente, ni quitar la protección (se lo impide el proxy de GitHub de la sesión y la protección de rama). Sí puede poner etiquetas, así que la puerta nunca debe basarse en etiquetas. Comprobado el 11 dic 2026 con una tarea de Codex Cloud: tampoco puede (GitHub le niega los estados y la protección de rama, porque la app de Codex no tiene ese permiso). La GitHub App de la fase 2 se mantiene porque ambas barreras dependen de políticas de Anthropic y de OpenAI. |
| Rutinas de Claude en "research preview" | `/fire` y los disparadores pueden cambiar o limitarse. | Alternativa `claude --cloud`; adaptador aislado con pruebas de contrato. |
| CLI de Codex en plena reescritura | El adaptador puede romperse con cada versión. Cerrar la tapa no cancela las tareas (comprobado el 11 dic 2026). | Validado en la fase 0 con la 0.177.1. El adaptador usa una versión fijada en instalación aparte, comprueba la versión antes de lanzar y tiene pruebas de contrato con las respuestas grabadas (`backend/tests/fixtures/codex/`). Si una versión nueva lo rompe, Codex vuelve a ser solo revisor hasta arreglarlo. |
| Codex no puede *iniciar* tareas con el Mac dormido (confirmado el 11 dic 2026: el despachador por `@codex` no funciona) | Su cupo, mayor que el de Claude, se desaprovecha por la noche. | Lanzar en lote antes de cerrar; si no basta, adelantar el host siempre encendido. Repetir la comprobación 11 si OpenAI une el comentario `@codex` a los entornos nuevos. |
| La revisión llega después de la fusión | Hoy enver fusiona en 6–15 minutos; un comentario tardío no frena nada. | `Review` como check obligatorio ligado al commit. |
| Inyección de instrucciones por issues, comentarios o el payload de `/fire` | Un texto malicioso podría dirigir al agente. | Payload mínimo (`issue=N launch=código`), repos privados, rutas de control con aprobación tuya. |
| Los repos `naia` y `enver` son públicos (comprobado el 9 dic 2026) | Cualquiera puede comentar en un issue o PR, y esos comentarios llegan a los agentes (auto-fix, `@codex`, rutinas con disparador de GitHub). | Aceptado por ti el 9 dic 2026 mientras los repos tengan poco interés para terceros. Se revisa si eso cambia. |
| Tu plan de GitHub no protege ramas en repos privados (comprobado el 9 dic 2026: HTTP 403 en `naia-sandbox`) | Sin protección de rama no hay puerta de diseño ni checks obligatorios. | Los proyectos se mantienen públicos, que ya aceptaste. Queda abierto `abuelo-enrique`: hoy no tiene repo en GitHub y, si debe ser privado, no tendría protección de rama sin GitHub Pro. |
| NaIA ejecuta código de agentes con tus credenciales | Una fusión automática maliciosa llegaría a tu máquina. | Nada llega a `main` sin comprobaciones, revisor y, si cambia lo que ves, tu aprobación; desde el 15 dic 2026 la copia se actualiza sola con eso (antes, a mano), no reintenta una versión que falló y vuelve atrás si un paso falla; solo 127.0.0.1; token por instalación. |
| Re-login de Claude cada 30 días; alta manual de rutinas | Fricción periódica. | Aviso de caducidad en NaIA; asistente de alta por proyecto. |
| Deriva de plantilla (enver va 5 versiones por detrás) | Cada proyecto se comporta distinto. | `.naia.yml` por repo (mapa de etiquetas, rutas visuales, comando de capturas) y un "doctor" que degrada funciones en vez de exigir actualizar. |
| Las capturas no ven defectos de comportamiento | Parte del retrabajo de enver era funcional (#146, #151). | Lo cubre la revisión cruzada; previews con datos de demo en una fase posterior. |

---

## MVP y hoja de ruta

**MVP (sobre el propio repo de NaIA y sobre enver)**: tu bandeja "Te necesita" con revisión antes / después, un tablero de lectura y un botón para lanzar una tarea en Claude o en Codex. Desde ese momento, NaIA se sigue construyendo desde NaIA.

Hasta que exista esa cabina mínima, las sesiones que la construyen se lanzan a mano desde las apps oficiales; el repo de NaIA nace ya con su cola de issues para que el cambio sea inmediato.

| Fase | Entrega | Hecho cuando |
|---|---|---|
| **0. Comprobación** (scripts desechables, sin app) | Verificar cada primitiva con tus cuentas reales y grabar las respuestas. | Hay un sí/no por primitiva y respuestas grabadas para las pruebas. |
| **1. Cabina mínima** | Repo de NaIA generado del blueprint, con su cola de issues, dado de alta como primer proyecto junto a enver. Job de capturas y check `Design` en ambos. En NaIA: bandeja "Te necesita" con antes / después (aprobar = estado + fusión), tablero de lectura y botón de lanzar en Claude o en Codex con motor, modelo y esfuerzo propuestos según el nivel. Revisión cruzada automática. Interfaz en inglés con opción en español. | La siguiente tarea de NaIA la lanzas desde NaIA; cierras el portátil y al abrirlo la ves fusionada. Un PR visual no se fusiona hasta tu OK. |
| **2. Robustez** | "Frase → issue" redactado por un agente; GitHub App para un `Design` infalsificable; `Review` obligatorio; reclamo con código; hooks de bloqueo; enviar mensaje y parar; rutina que hace avanzar la cola y despacha a Codex con el Mac dormido. | Dos lanzamientos del mismo issue no producen dos PRs; una sesión muerta aparece en "Te necesita". |
| **3. Varios proyectos** | Versión del blueprint "lista para NaIA"; `.naia.yml`; doctor y alta de proyectos; rutina para Dependabot. Alta de Oniel (repo `Oniel`, ya con `AGENTS.md` y CI) y de `abuelo-enrique`. Este último no es una app y hoy solo existe en tu Mac: NaIA debe admitir proyectos sin frontend ni CI de la plantilla, donde lo que revisas es texto y no capturas, y necesita un repo en GitHub para que las sesiones cloud puedan trabajar en él. | Un proyecto nuevo queda operativo desde NaIA en menos de 15 minutos. |
| **4. Siempre encendido** | El mismo proceso en un host siempre activo; estado en vivo; acceso desde el móvil. | Respondes a un bloqueo desde el móvil sin abrir el portátil. |

### Primeros pasos concretos (fase 0, en este orden)

Cada paso: qué se ejecuta → qué cuenta como éxito → alternativa si falla.

1. **Poderes del token de sesión.** Desde una sesión cloud de Claude: etiquetar, publicar un estado, fusionar con un check pendiente. → Etiqueta y estado funcionan; la fusión se rechaza. → Ir directamente a la GitHub App.
2. **`/fire`.** Disparar dos veces `issue=1 launch=abc`. → Dos sesiones, y el código aparece en un comentario de reclamo en 3 minutos. → `claude --cloud`.
3. **Mecánica de la puerta.** Workflow de estado + protección de rama + auto-merge. → Solo se fusiona tras el estado de NaIA. → Check de la GitHub App.
4. **Capturas.** Ejecutar dos veces sobre el mismo commit de enver. → Cero diferencias, menos de 6 minutos, descargables por API. → Menos dispositivos; corregir el no determinismo.
5. **Mensaje tras una espera larga.** `claude -p --cloud <id>` a las 12 h, a las 48 h y sobre una sesión terminada. → Actúa o devuelve un error claro. → Sesión nueva "continúa el PR #n".
6. **Hooks.** `Notification` y `SessionEnd` etiquetando el issue. → La marca aparece. → Solo temporizador de inactividad.
7. **Disparador de GitHub con el Mac apagado.** → Arranca una sesión al cerrarse un PR. → Disparador por horario.
8. **Auto-fix.** Comentarios en el PR desde un bot y desde tu cuenta. → Corrección empujada en 10 minutos. → Mensaje por CLI.
9. **Codex 0.175 en instalación aparte.** Capturar el JSONL; probar desconexión, suspensión y SIGINT; pedirle que abra un PR. → La tarea sobrevive y aparece un PR desde `codex/*`. → Codex solo como revisor.
10. **Revisión de Codex.** Latencia e identidad del bot. → Menos de 10 minutos y detectable por programa. → Rutina revisora de Claude.

11. **Despachar a Codex con el Mac dormido.** Una sesión cloud de Claude comenta `@codex haz el issue #N` con tu cuenta. → Arranca una tarea de Codex y aparece un PR desde `codex/*`. → Lanzar en lote desde NaIA; si no basta, host siempre encendido.
12. **Motor, modelo y esfuerzo por lanzamiento.** Probar si `/fire`, `claude --cloud` y `codex exec --cloud` aceptan elegir modelo y esfuerzo en cada lanzamiento. → Se respetan. → Una rutina o entorno por nivel.

Las comprobaciones 9, 11 y 12 se ejecutaron el 11 de diciembre de 2026 (`spike/phase-0/results.md`):

| # | Resultado | Consecuencia |
|---|---|---|
| 9 | Sí. La tarea sobrevive a la desconexión y a la suspensión, abre un PR desde `codex/*` y lo fusiona en verde. | Codex puede implementar, lanzado desde NaIA en el Mac. |
| 11 | No. Codex contesta al comentario y no arranca nada. | Codex no coge tareas con el Mac dormido; queda el lote, y más adelante el host siempre encendido. |
| 12 | El modelo, sí en los dos. El esfuerzo, solo en Claude (`/model` y `/effort` como mensajes justo después de lanzar). | NaIA puede proponer motor y modelo por lanzamiento; en Codex el esfuerzo queda fuera. |

Lo que añadieron: Codex revisa sus propios PR si nadie lo impide, así que la revisión de Claude va antes de dejarle escribir en un proyecto con la puerta `Review`.

---

## Verificación

- **Fase 0**: cada primitiva queda registrada con el comando, la salida real y el veredicto.
- **Adaptadores**: pruebas de contrato en CI contra CLIs simuladas con las respuestas grabadas; `make smoke` en tu Mac contra las cuentas reales.
- **Tablero y bandeja**: pruebas con respuestas grabadas de la API de GitHub de enver; Playwright sobre la interfaz.
- **Puerta de diseño**: un PR de prueba que cambia un color debe quedar en "Te necesita"; uno que solo toca el backend debe fusionarse solo.
- **Extremo a extremo**: la condición "Hecho cuando" de cada fase, ejecutada sobre enver.

---

## Preguntas que quedan para ti

Respondidas el 2026-12-09; las respuestas están en la tabla de decisiones del principio. Se conservan aquí como registro.

1. **¿Empezamos por enver tal como está** (plantilla v0.11.0, etiquetas en español, con `.naia.yml`), o lo actualizas antes a la plantilla actual (issue #85)? Recomiendo lo primero.
2. **¿Quién redacta los issues?** Propongo que escribas una frase y un agente la convierta en issue con el formulario, que tú apruebas. La alternativa es que rellenes el formulario.
3. **¿Aceptas que al principio Claude implemente y Codex solo revise?** Es lo que permiten hoy las vías oficiales con el Mac dormido.
4. **¿Te parece bien crear una GitHub App personal** (unos 10 minutos, fase 2) para que tu aprobación de diseño no la pueda falsificar un agente?
5. **¿Pruebas GitHub Agent HQ antes de construir?** Exige Copilot Pro+ durante la prueba.
6. **¿Idioma de la interfaz de NaIA?** Supongo español.

### Pregunta abierta desde el 11 de diciembre de 2026

**¿Puede NaIA ser la única entrada para las dos suscripciones?** La idea es tuya: pedir desde NaIA el trabajo de Claude y el de Codex, como hoy lo haces desde sus dos apps, y así tener un solo sitio en vez de dos. Es algo que investigar más adelante: no es una tarea y no está aprobada. Lo que se sabe ese día: NaIA ya arranca sesiones de Claude con una rutina ("Pedir un cambio", "Lanzar en Claude"), pero no puede crear un proyecto de Claude, escribir en uno ni leer su estado, porque Claude no ofrece forma de hacerlo por programa (sección 4). Investigada el 15 de diciembre de 2026 (sección 4, "NaIA como el sitio que une Claude Code y Codex"): elegiste que NaIA sea el sitio de Codex y el proyecto, el de Claude.
