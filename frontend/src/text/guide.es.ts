// The guide ("How it works"), in Spanish. Same chapters, blocks and sources as guide.en.ts, which
// has the rules for writing it. Here a button, a screen or a state of the visor goes between « »,
// exactly as es.ts says it, and nothing else does.
import type { Guide } from '../guide/types.ts'

export const guide: Guide = {
  asOf: 'Esta guía describe NaIA tal como era el 15 de diciembre de 2026.',
  chapters: [
    {
      id: 'overview',
      title: 'NaIA en un minuto',
      lead: 'Tú decides. Los agentes trabajan. NaIA te enseña lo que te espera.',
      summary: [
        '🧭 NaIA es una cabina para ti solo: corre en tu Mac y mira tus proyectos en GitHub. Los agentes trabajan en la nube, también con tu Mac dormido.',
        '🙋 Tú pides con tus palabras, contestas cuando un agente pregunta y apruebas lo que cambia en pantalla.',
        '🤖 Claude escribe el código, y Codex las tareas sencillas de un proyecto preparado para ello. Cada uno revisa lo que escribió el otro.',
      ],
      blocks: [
        { kind: 'heading', text: 'Quién hace qué' },
        {
          kind: 'roles',
          roles: [
            {
              actor: 'you',
              title: 'Tú decides',
              text: 'Dices lo que quieres con tus palabras, apruebas lo que cambia en pantalla, y respondes cuando un agente pregunta o te enseña su plan. NaIA se mantiene al día sola.',
            },
            {
              actor: 'naia',
              title: 'NaIA es la cabina',
              text: 'Lee GitHub y te enseña lo que te espera. Actúa por ti solo cuando pulsas: escribe la tarea, arranca la sesión, envía tu respuesta, aprueba y fusiona.',
            },
            {
              actor: 'github',
              title: 'GitHub lo guarda todo',
              text: 'Cada tarea, cada cambio y cada comprobación viven allí. NaIA no guarda nada que GitHub ya sepa, así que nunca se contradicen.',
            },
            {
              actor: 'claude',
              title: 'Claude hace el trabajo',
              text: 'Una sesión de Claude Code en la nube coge una tarea, escribe el código y sus pruebas, y propone el cambio. Una sesión, una tarea.',
            },
          ],
        },
        {
          kind: 'note',
          status: 'today',
          text: 'Codex también escribe código, para las tareas más sencillas: en un proyecto preparado para ello, una tarea `light` o `standard` se puede lanzar en Codex desde su tarjeta. Lo demás sigue con Claude, y cada agente revisa lo que escribió el otro. El capítulo 5 lo explica.',
        },
        { kind: 'heading', text: 'Lo que ves' },
        {
          kind: 'cards',
          cards: [
            {
              title: '«Te necesita»',
              text: 'La primera pantalla. Solo lo que te espera, proyecto a proyecto, y en cada uno primero lo que más lleva esperando. Si no hay nada, lo dice.',
              status: null,
            },
            {
              title: '«Tablero»',
              text: 'Todas las tareas de todos los proyectos, cada una en su estado: de la idea a hecha.',
              status: null,
            },
            {
              title: '«Sesiones»',
              text: 'Las sesiones de Claude que arrancó NaIA, la más reciente primero: la tarea de cada una, si sigue trabajando y un enlace para abrirla.',
              status: null,
            },
            {
              title: '«Pedir un cambio»',
              text: 'Un cuadro en todas las pantallas. Eliges el proyecto y escribes lo que quieres; Claude sigue desde ahí.',
              status: null,
            },
          ],
        },
        {
          kind: 'text',
          text: 'Arriba, en todas las pantallas, está lo mismo: las cuatro pantallas, de las que «Cómo funciona» es esta guía; «Pedir un cambio»; cuándo se leyó GitHub por última vez, con «Actualizar»; y el idioma, inglés o español.',
        },
        { kind: 'heading', text: 'Qué guarda NaIA, y dónde' },
        {
          kind: 'text',
          text: 'Muy poco. Lo que es solo tuyo se queda en tu Mac, fuera del código.',
        },
        {
          kind: 'table',
          head: ['Qué', 'Dónde', 'Conviene saber'],
          rows: [
            [
              'Tus tareas, cambios y comprobaciones',
              'GitHub',
              'Es la fuente de verdad. NaIA lo vuelve a leer cada medio minuto, y al momento cuando pulsas «Actualizar».',
            ],
            [
              'Tu lista de proyectos',
              '`~/.naia/projects.toml`',
              'Una entrada por proyecto. NaIA lee el archivo cada vez, así que un cambio no pide reiniciar nada.',
            ],
            [
              'Lo que NaIA hizo por ti',
              '`~/.naia/naia.db`',
              'Cada petición, lanzamiento, respuesta, aprobación y actualización, anotados antes de enviarse y después de volver.',
            ],
            [
              'Las capturas de un cambio',
              '`~/.naia/shots`',
              'Se traen de GitHub la primera vez que miras, y se guardan dos semanas desde la última vez que las miraste.',
            ],
            [
              'La llave de cada rutina que arranca sesiones de Claude',
              'El Llavero de tu Mac',
              'Se lee para una sola petición y se suelta. NaIA nunca la guarda ni la enseña.',
            ],
          ],
        },
        {
          kind: 'details',
          summary: 'Palabras que vas a encontrar',
          blocks: [
            {
              kind: 'table',
              head: ['Palabra', 'Qué significa'],
              rows: [
                ['Issue', 'Una tarea, escrita en GitHub. Tu petición se convierte en una.'],
                [
                  'Pull request',
                  'Un cambio que propone un agente: el código nuevo, a la espera de comprobarse y fusionarse.',
                ],
                ['Fusionar', 'Hacer que un cambio propuesto pase a formar parte del proyecto.'],
                [
                  'Comprobación',
                  'Una prueba que se ejecuta sola en cada pull request y tiene que pasar.',
                ],
                [
                  'Etiqueta',
                  'Una palabra pegada a una issue. `approved` significa que diste el visto bueno.',
                ],
                ['Sesión', 'Un agente trabajando en una tarea, en un ordenador en la nube.'],
                [
                  'Rutina',
                  'Unas instrucciones guardadas en claude.ai, con una dirección que arranca una sesión.',
                ],
                [
                  'Commit',
                  'Un paso guardado de un cambio. Tu aprobación se da a un commit exacto.',
                ],
                [
                  'Nivel',
                  'Cuánto modelo necesita una tarea: `light`, `standard` o `demanding`. El capítulo 5 lo explica.',
                ],
                [
                  '`main`',
                  'La versión oficial del proyecto: de lo que pasa a formar parte un cambio fusionado.',
                ],
              ],
            },
          ],
        },
      ],
      sources: [
        'README.md',
        'AGENTS.md',
        'docs/plan.md',
        'backend/src/naia/overview.py',
        'backend/src/naia/actions.py',
        'backend/src/naia/shots.py',
        'backend/src/naia/projects.py',
        'backend/src/naia/launch.py',
        'backend/src/naia/codex.py',
        'frontend/src/overview/useOverview.ts',
        'frontend/src/Frame.tsx',
        'backend/src/naia/sessions.py',
      ],
    },

    {
      id: 'request',
      title: 'El recorrido de una petición',
      lead: 'Lo pides con tus palabras. Solo vuelve a ti lo que cambia en pantalla.',
      summary: [
        '✍️ Pulsas «Pedir un cambio», eliges el proyecto y escribes lo que quieres.',
        '🤖 Una sesión de Claude lo convierte en tarea, escribe el código y sus pruebas, y propone el cambio.',
        '👀 Si alguna pantalla cambia, el cambio te espera en «Te necesita». Si no, se fusiona solo cuando pasan las comprobaciones.',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'Esto es lo que pasa desde que pides algo hasta que forma parte del proyecto. Siete pasos: el primero es tuyo, y después de ellos puede haber uno más.',
        },
        {
          kind: 'steps',
          steps: [
            {
              actor: 'you',
              title: 'Lo pides',
              text: 'Pulsa «Pedir un cambio», elige el proyecto y escribe lo que quieres, en una frase o en un párrafo. Marca «Enséñame el plan antes de programar» para ver antes qué piensa construir. Después, «Enviar a Claude».',
            },
            {
              actor: 'naia',
              title: 'NaIA lo escribe como tarea',
              text: 'Tus palabras se convierten en una issue del proyecto, enteras y sin tocar, con dos etiquetas: `approved`, porque pedirlo es aprobarlo, y `request`, que avisa de que son tus palabras y antes hay que convertirlas en una tarea bien definida.',
            },
            {
              actor: 'naia',
              title: 'NaIA arranca una sesión',
              text: 'Dispara la rutina del proyecto con una sola línea: el número de la tarea y un código de un solo uso. Tus palabras no viajan ahí: la sesión las lee en GitHub.',
            },
            {
              actor: 'claude',
              title: 'Una sesión reclama la tarea',
              text: 'Arranca una sesión de Claude en la nube y comenta en la issue con ese código. Desde ese momento la tarea aparece como «En curso», y ninguna otra sesión la coge.',
            },
            {
              actor: 'claude',
              title: 'Convierte tus palabras en trabajo',
              text: 'Lee tus palabras y el código que tocan, y decide: una tarea que hace ya, varias partes que se hacen de una en una, o una pregunta para ti cuando lo que quieres no está claro. Cuando equivocarse sale caro, o tú lo pediste, antes te enseña su plan y espera tu aprobación.',
            },
            {
              actor: 'claude',
              title: 'Escribe las pruebas y después el código',
              text: 'Abre un pull request que dice qué ha cambiado, qué decidió por ti y cómo verlo.',
            },
            {
              actor: 'github',
              title: 'GitHub comprueba el cambio',
              text: 'Se ejecutan las comprobaciones del proyecto. Donde el proyecto tiene la puerta de diseño, se hace una captura de cada pantalla antes y después del cambio.',
            },
          ],
        },
        {
          kind: 'fork',
          question:
            '¿Alguna pantalla se ve distinta, o el cambio toca los archivos que dirigen a los agentes?',
          paths: [
            {
              when: 'No',
              then: 'Se fusiona en cuanto pasan las comprobaciones. No se pregunta a nadie.',
              lit: false,
            },
            {
              when: 'Sí',
              then: 'Te espera en «Te necesita», con el antes y el después. Tú apruebas; NaIA lo fusiona.',
              lit: true,
            },
          ],
        },
        {
          kind: 'text',
          text: 'Mientras trabaja puedes seguirla: la tarea está en el tablero, y su sesión en «Sesiones», con «Abrir la sesión» para verla en claude.ai.',
        },
        {
          kind: 'text',
          text: 'Solo puedes pedir en los proyectos que tienen rutina. El capítulo 8 enseña los tuyos tal como están ahora mismo.',
        },
        { kind: 'heading', text: 'Fusionado no siempre es en marcha' },
        {
          kind: 'text',
          text: 'Cuándo empieza a funcionar un cambio fusionado depende del proyecto.',
        },
        {
          kind: 'table',
          head: ['Proyecto', 'Después de fusionar'],
          rows: [
            [
              'NaIA',
              'La copia que usas en tu Mac trae la versión nueva sola en unos diez minutos, o al momento si pulsas «Actualizar ya». El capítulo 7 lo explica.',
            ],
            ['enver', 'Fusionar despliega: el cambio se publica solo.'],
          ],
        },
        { kind: 'heading', text: 'Así pasó el 10 de diciembre de 2026' },
        {
          kind: 'facts',
          facts: [
            {
              value: '1 min',
              label: 'Una petición de prueba, de principio a fin',
              text: 'La tarea 28 de naia-sandbox: escrita a las 08:42:07, fusionada a las 08:43:07 (UTC). No cambiaba nada en pantalla, así que no se preguntó a nadie.',
            },
            {
              value: '7 min',
              label: 'Tu primera petición real para NaIA',
              text: 'La tarea 7, que los cambios visibles de NaIA esperen por ti: el pull request 8 abierto a los 5 minutos y entregado a ti en el minuto 7. Cambiaba las propias comprobaciones, así que la fusión era tuya.',
            },
            {
              value: '30 s',
              label: 'De tu clic a una sesión trabajando',
              text: 'En las dos, una sesión de Claude había arrancado y reclamado la tarea más o menos medio minuto después de escribirse la tarea.',
            },
          ],
        },
        {
          kind: 'details',
          summary: 'Lo que una sesión puede hacer con tus palabras',
          blocks: [
            {
              kind: 'table',
              head: ['Se convierte en', 'Cuándo', 'Qué pasa'],
              rows: [
                [
                  'Una tarea',
                  'Basta con un pull request.',
                  'La sesión reescribe la issue como una tarea bien definida, con tus palabras arriba, sin tocar, y la hace.',
                ],
                [
                  'Varias partes',
                  'Hace falta más de un pull request.',
                  'La sesión escribe una issue por parte y hace la primera. Las demás esperan en el tablero como «Lista», cada una con «Lanzar en Claude»: una sesión por parte. Tu petición sigue en el tablero como «En curso» y dice cuántas partes están hechas. Un proyecto puede tener además una segunda rutina que arranca la parte siguiente después de cada fusión.',
                ],
                [
                  'Una pregunta para ti',
                  'Necesita algo de la lista corta de cosas que los agentes preguntan antes (capítulo 6), o tus palabras dejan abierto qué quieres.',
                  'No se escribe código. La sesión te pregunta en la issue, con palabras llanas, con las opciones y la que elegiría. NaIA lo enseña en «Te necesita», como una tarjeta con las opciones. Respondes ahí, con una pulsación o una frase, y la sesión sigue.',
                ],
                [
                  'Un plan antes',
                  'Equivocarse en el trabajo, o en una de sus partes, sale caro, o marcaste «Enséñame el plan antes de programar».',
                  'No se escribe código. La sesión escribe qué piensa construir: los pasos, lo que verás, lo que decidió por ti y los riesgos. En su tarjeta de «Te necesita» eliges «Aprobar el plan» o «Cambiar algo». Tras tus cambios, escribe el plan otra vez.',
                ],
              ],
            },
          ],
        },
        {
          kind: 'details',
          summary: 'Qué hace NaIA cuando algo falla por el camino',
          blocks: [
            {
              kind: 'list',
              items: [
                'Envías las mismas palabras dos veces en dos minutos: es una sola petición. La segunda se rechaza.',
                'GitHub no responde: NaIA dice que no sabe si la tarea llegó a crearse, y nunca la vuelve a enviar sola. Antes miras el tablero.',
                'La tarea se crea y no arranca ninguna sesión: la tarea se queda en el tablero, y se te dice por qué.',
                'La respuesta de Claude a un lanzamiento queda en duda: NaIA dice que no sabe si existe una sesión. Una tarea que pudo lanzarse no se puede volver a lanzar durante 30 minutos.',
                'Arrancan dos sesiones para una tarea: la segunda encuentra el reclamo de la primera y se aparta sin cambiar nada.',
                'Una sesión se queda en silencio: una tarea reclamada, sin pull request y sin cambios durante seis horas, pasa a «Te necesita».',
              ],
            },
          ],
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'No puedes adjuntar una imagen a una petición, ni elegir el modelo para una petición. Ninguna de las dos cosas está construida.',
        },
      ],
      sources: [
        'backend/src/naia/ask.py',
        'backend/src/naia/launch.py',
        'backend/src/naia/codex.py',
        'backend/src/naia/board.py',
        'backend/src/naia/reply.py',
        'backend/src/naia/questions.py',
        'backend/src/naia/sessions.py',
        'docs/launch/README.md',
        '.agents/skills/take-a-request/SKILL.md',
        '.agents/skills/ask-the-owner/SKILL.md',
        '.agents/skills/propose-a-plan/SKILL.md',
        'docs/design-gate/README.md',
        'spike/phase-0/results.md',
        'docs/plan.md',
        'pull/6',
        'pull/8',
      ],
    },

    {
      id: 'needs-you',
      title: 'Lo que espera por ti',
      lead: 'Si algo está encendido, te espera a ti. Todo lo demás avanza solo.',
      summary: [
        '🟡 Una luz cálida significa que te toca a ti.',
        '🗂️ Cada tarea está en uno de seis estados, de «Idea» a «Hecha».',
        '🃏 Cada tarjeta dice por qué te espera y qué puedes hacer.',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'Una luz cálida significa que te toca a ti. La luz junto al nombre de NaIA se enciende cuando algo te necesita, y la pantalla «Te necesita» enseña exactamente esas cosas, proyecto a proyecto, y en cada uno primero la que más lleva esperando.',
        },
        { kind: 'heading', text: 'Los seis estados de una tarea' },
        {
          kind: 'text',
          text: 'Cada tarea de cada proyecto está en uno de seis estados. NaIA deduce cada uno de lo que muestra GitHub, cada vez, y no guarda ninguno.',
        },
        {
          kind: 'flow',
          nodes: [
            { title: 'Idea', text: 'Una issue que no has aprobado.', lit: false },
            { title: 'Lista', text: 'Aprobada. Nadie la ha cogido.', lit: false },
            {
              title: 'En curso',
              text: 'Una sesión la ha reclamado, o sus partes están en marcha.',
              lit: false,
            },
            { title: 'Comprobando', text: 'Su cambio se está comprobando.', lit: false },
            { title: 'Te necesita', text: 'Espera que la mires o que respondas.', lit: true },
            { title: 'Hecha', text: 'Cerrada en los últimos siete días.', lit: false },
          ],
        },
        {
          kind: 'text',
          text: 'Una tarea que no necesita nada de ti pasa de «Comprobando» a «Hecha». Se para en «Te necesita» por uno de seis motivos.',
        },
        { kind: 'heading', text: 'Seis motivos por los que una tarea te necesita' },
        {
          kind: 'table',
          head: ['Lo que dice la tarjeta', 'Cuándo', 'Qué puedes hacer'],
          rows: [
            [
              'Un cambio visible está listo y espera tu aprobación.',
              'Sus comprobaciones han pasado, y cambia cómo se ve una pantalla o toca los archivos que dirigen a los agentes.',
              'Compara el antes y el después, y después «Aprobar y fusionar».',
            ],
            [
              'El agente se ha parado y necesita una respuesta tuya.',
              'Una sesión puso a la issue la etiqueta `parked`: tiene una pregunta para ti, o lo intentó y no pudo terminar.',
              'Si te pregunta algo, la tarjeta enseña la pregunta y sus opciones: elige una o escribe, y después «Enviar respuesta». NaIA escribe tu respuesta en la tarea y avisa a la sesión. Si te propone un plan, la tarjeta lo enseña: «Aprobar el plan» o «Cambiar algo». Si la revisión de su cambio no se resolvió, la tarjeta enseña lo que escribió el revisor y lo que opina la sesión: «Fusiónalo así» o «Dile qué hacer». Si no, lee lo que escribió en la issue.',
            ],
            [
              'Respondiste, pero la sesión no ha seguido.',
              'NaIA escribió tu respuesta en la tarea, y no pudo avisar a la sesión, o la avisó y la tarea sigue parada.',
              'La tarjeta dice cuál de las dos. «Avisar a la sesión otra vez»; si dice que tu permiso ha caducado, ejecuta antes `claude auth login` en la Terminal.',
            ],
            [
              'Este cambio lleva un tiempo abierto y nadie lo mueve.',
              'Un pull request lleva más de dos horas fallando, o pasando sin fusionarse.',
              '«Abrir en GitHub» para ver qué lo retiene.',
            ],
            [
              'El trabajo en esta tarea empezó y después se quedó en silencio.',
              'Una sesión reclamó la tarea, y seis horas después no hay pull request ni ningún cambio.',
              '«Abrir en GitHub» y mira la sesión: puede que haya terminado.',
            ],
            [
              'Aprobaste este cambio, pero GitHub no lo fusionó.',
              'NaIA marcó tu aprobación, y la fusión no llegó a hacerse.',
              '«Intentar fusionarlo otra vez».',
            ],
          ],
        },
        { kind: 'heading', text: 'Qué te da una tarjeta' },
        {
          kind: 'list',
          items: [
            'Qué pasa, en una frase, y por qué importa, en otra. Cuando una sesión te pregunta algo, su pregunta ocupa ese lugar.',
            'Imágenes pequeñas de las pantallas que toca el cambio, cuando cambia cómo se ve algo.',
            'Una sola salida: un botón que aprueba, una respuesta que enviar, o un enlace a GitHub.',
            'La parte técnica, plegada en «Detalles»: qué agente, qué comprobaciones.',
          ],
        },
        {
          kind: 'text',
          text: 'Las actualizaciones automáticas que abre un robot para mantener un proyecto al día no tienen una tarjeta cada una: las que esperan en un proyecto se juntan en una sola.',
        },
        {
          kind: 'details',
          summary: 'Cuando NaIA no ha podido leerlo todo',
          blocks: [
            {
              kind: 'list',
              items: [
                'Un proyecto del que GitHub no respondió aparece en un aviso encima de la pantalla, y el resto se sigue viendo.',
                'Mientras quede algún proyecto sin leer, «Te necesita» nunca dice que nada te necesita: dice «No se ha podido comprobar todo.»',
                'Un proyecto con más de 50 tareas abiertas enseña las 50 que cambiaron más recientemente, y lo dice.',
                'Si tu lista de proyectos no se puede usar, también se dice, con lo que tiene mal.',
              ],
            },
          ],
        },
        { kind: 'heading', text: 'En el tablero' },
        {
          kind: 'list',
          items: [
            'Una columna por estado, y cada tarea en el suyo. Con más de un proyecto, elige uno encima de las columnas, o «Todos los proyectos».',
            'Una tarjeta dice el proyecto de la tarea, su nivel si lo tiene, cuándo cambió por última vez y, cuando su cambio ya está abierto, qué agente lo escribió. Su título la abre en GitHub.',
            'Una tarea que está «Lista», en un proyecto con rutina, tiene «Lanzar en Claude». Púlsalo una vez: la tarjeta dice entonces cuándo se lanzó, con «Abrir la sesión», y no ofrece un segundo botón durante 30 minutos. En un proyecto preparado para Codex, una tarea `light` o `standard` que no sea una petición tuya ni una cuyo plan pediste ver tiene además «Lanzar en Codex». La tarjeta dice entonces cuándo se lanzó en Codex, sin enlace a la tarea: síguela en GitHub.',
            'Una petición tuya que una sesión dividió en partes dice cuántas están hechas.',
            'En un proyecto donde se revisa cada cambio, una tarjeta con su cambio abierto dice «Esperando la revisión.» o «La revisión encontró fallos.» hasta que la revisión pasa.',
          ],
        },
        { kind: 'heading', text: 'Las sesiones que arrancó NaIA' },
        {
          kind: 'text',
          text: 'La pantalla «Sesiones» enseña las sesiones de Claude y las tareas de Codex que arrancó NaIA, desde «Pedir un cambio», «Lanzar en Claude» o «Lanzar en Codex»: la más reciente primero, 50 como mucho. Cada fila tiene la tarea, su proyecto, qué agente, cuándo se lanzó, un estado y, para una sesión de Claude, «Abrir la sesión», que la abre en claude.ai. Una tarea de Codex no tiene enlace: NaIA no conoce su página.',
        },
        {
          kind: 'text',
          text: 'El estado no se le pregunta a Claude, que no ofrece forma de preguntarlo. NaIA lo deduce de la tarea de la sesión en GitHub, cada medio minuto.',
        },
        {
          kind: 'table',
          head: ['Estado', 'Qué significa'],
          rows: [
            [
              '«Trabajando»',
              'Su tarea está en curso o su cambio se está comprobando. También una tarea lanzada hace menos de 30 minutos que ninguna sesión ha reclamado todavía, y una petición tuya que la sesión dividió en partes, mientras hace la primera.',
            ],
            [
              '«Terminada»',
              'Su tarea está hecha o ya no está en el tablero, o su cambio solo espera tu aprobación. También una petición dividida en partes cuando su primera parte está hecha: cada una de las demás tiene su propia sesión.',
            ],
            [
              '«Te necesita»',
              'Su tarea se paró: la sesión te pregunta algo, su cambio no avanza, se quedó en silencio, o nadie reclamó la tarea 30 minutos después del lanzamiento.',
            ],
            [
              '«No se sabe»',
              'NaIA no puede saberlo: el lanzamiento no tuvo una respuesta clara, o el proyecto no se pudo leer o ya no está en tu lista.',
            ],
          ],
        },
        {
          kind: 'text',
          text: 'Solo enseña lo que arrancó NaIA. Una sesión que una rutina arrancó sola, como la que hace avanzar la cola, o una que abriste tú en claude.ai, no está ahí. Un lanzamiento que Claude o Codex rechazó no arrancó nada, y tampoco aparece.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'NaIA no puede mirar dentro de una sesión. Ni Claude ni Codex ofrecen una forma de listar las sesiones en la nube de una suscripción o de leer qué están haciendo, y una sesión de Claude no se puede parar por programa. Por eso «En curso» significa que una sesión dijo que cogía la tarea, no que siga viva ahora mismo; y por eso un silencio largo te trae la tarea. Para ver una sesión o pararla, ábrela en claude.ai: «Sesiones» tiene el enlace a cada una de las que arrancó NaIA.',
        },
      ],
      sources: [
        'backend/src/naia/board.py',
        'backend/src/naia/sessions.py',
        'backend/src/naia/overview.py',
        'backend/src/naia/github.py',
        'backend/src/naia/launch.py',
        'backend/src/naia/codex.py',
        'frontend/src/overview/inbox.ts',
        'frontend/src/overview/DecisionCard.tsx',
        'frontend/src/overview/NeedsYou.tsx',
        'frontend/src/overview/Notices.tsx',
        'frontend/src/overview/Board.tsx',
        'frontend/src/overview/TaskCard.tsx',
        'frontend/src/overview/LaunchControl.tsx',
        'frontend/src/sessions/Sessions.tsx',
        'frontend/src/Frame.tsx',
        'frontend/src/index.css',
        'frontend/src/text/en.ts',
        'docs/plan.md',
        'AGENTS.md',
      ],
    },

    {
      id: 'design-gate',
      title: 'Antes y después',
      lead: 'Si una pantalla cambia, lo ves antes de que se fusione.',
      summary: [
        '📸 El proyecto hace una captura de cada pantalla, antes y después del cambio.',
        '🚪 Si alguna se ve distinta, la puerta de diseño retiene el cambio hasta que lo apruebas.',
        '📍 Solo donde la puerta está puesta: hoy en NaIA y, en su versión de prueba, en naia-sandbox.',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'Esta es la puerta de diseño. El proyecto hace una captura de cada pantalla con el cambio y sin él. Si nada difiere, el cambio pasa solo; si algo difiere, te espera.',
        },
        {
          kind: 'flow',
          nodes: [
            { title: 'Un pull request', text: 'Un agente propone un cambio.', lit: false },
            {
              title: 'Capturas',
              text: 'Cada pantalla, en `main` y con el cambio, en la misma tanda.',
              lit: false,
            },
            {
              title: 'Comparación',
              text: 'El antes contra el después, pantalla a pantalla.',
              lit: false,
            },
            {
              title: 'La puerta',
              text: 'Un estado llamado `Design`, en ese commit exacto.',
              lit: false,
            },
          ],
        },
        {
          kind: 'fork',
          question: '¿Qué encuentra la puerta?',
          paths: [
            {
              when: 'Todas las pantallas se ven como en `main`',
              then: 'Pasa. El cambio se fusiona cuando pasan sus comprobaciones. Nadie aprueba nada.',
              lit: false,
            },
            {
              when: 'Solo se ven distintas las pantallas de la guía, «Cómo funciona», y el cambio no toca más que documentación y la guía',
              then: 'También pasa, como elegiste el 15 de diciembre de 2026. El revisor lo lee igualmente antes de fusionarlo.',
              lit: false,
            },
            {
              when: 'Una pantalla se ve distinta, es nueva o ha desaparecido',
              then: 'Te espera en NaIA, con el antes y el después.',
              lit: true,
            },
            {
              when: 'El cambio toca los archivos que dirigen a los agentes, las comprobaciones o la toma de capturas',
              then: 'Te espera siempre, enseñen lo que enseñen las capturas.',
              lit: true,
            },
            {
              when: 'Las capturas no se pudieron hacer o leer, o no se comparó ninguna pantalla',
              then: 'Te espera, después de mirarlo en GitHub.',
              lit: true,
            },
          ],
        },
        {
          kind: 'details',
          summary: 'Los archivos que siempre esperan por ti',
          blocks: [
            {
              kind: 'list',
              items: [
                '`.claude/`, `.github/`, `.agents/`, `AGENTS.md` y `CLAUDE.md`: las instrucciones, las skills y los flujos con los que funcionan los agentes y las comprobaciones.',
                '`scripts/cloud-setup.sh`: lo que prepara una sesión en la nube.',
                '`frontend/e2e/shots.ts` y `frontend/playwright.config.ts`: lo que hace las capturas.',
              ],
            },
          ],
        },
        { kind: 'heading', text: 'Qué es tu aprobación' },
        {
          kind: 'steps',
          steps: [
            {
              actor: 'you',
              title: 'Miras',
              text: 'Pulsa una imagen de la tarjeta. El visor enseña la pantalla antes y después, «Una junto a otra» o «De una en una», y «Marcar lo que ha cambiado» recuadra las diferencias.',
            },
            {
              actor: 'you',
              title: 'Apruebas',
              text: '«Aprobar y fusionar», y después «Sí, fusionarlo».',
            },
            {
              actor: 'naia',
              title: 'NaIA vuelve a mirar GitHub',
              text: 'El cambio tiene que seguir en verde, seguir esperando y seguir siendo el commit que se te enseñó. Si un agente subió algo después de que miraras, NaIA se niega y te pide que mires otra vez.',
            },
            {
              actor: 'naia',
              title: 'NaIA aprueba ese commit',
              text: 'Anota la aprobación en su registro, pone `Design` como superado en ese commit exacto, y pide a GitHub que fusione ese commit y ningún otro.',
            },
            {
              actor: 'github',
              title: 'GitHub lo fusiona',
              text: 'Un commit subido después no lleva aprobación: sus capturas se hacen y se comparan de nuevo.',
            },
          ],
        },
        { kind: 'heading', text: 'Dónde está puesta la puerta, a 10 de diciembre de 2026' },
        {
          kind: 'table',
          head: ['Proyecto', 'La puerta'],
          rows: [
            [
              'NaIA',
              'Puesta, desde ese día. Su `main` solo admite un cambio por pull request con `Backend`, `Frontend`, `Design` y, desde esa noche, `Review` superados, sin excepción para administradores.',
            ],
            [
              'naia-sandbox',
              'Puesta, en su versión de prueba: su `main` exige los mismos tres, pero su puerta decide por los archivos que cambian y no hace capturas.',
            ],
            [
              'enver y Oniel',
              'Sin instalar. Su `main` exige `Backend` y `Frontend`, así que allí un cambio visible se fusiona sin esperarte.',
            ],
          ],
        },
        { kind: 'heading', text: 'Lo que la puerta no ve' },
        {
          kind: 'list',
          items: [
            'En las capturas solo están las pantallas que visita una prueba. Una pantalla nueva llega con una prueba que le hace su captura; sin ella puede cambiar sin que se vea.',
            'Las capturas las hace el propio código del cambio. Un agente que quisiera podría entregar capturas que escondan un cambio; por eso los archivos que las hacen siempre esperan por ti.',
            'Un fallo en cómo se comporta algo, con todas las pantallas iguales, pasa la puerta: son las pruebas las que tienen que cazarlo.',
            'Un pull request apoyado en otra rama que no es `main` también te espera.',
            'Los agentes actúan con tu cuenta de GitHub. El 9 de diciembre de 2026 se puso a prueba a una sesión de Claude en la nube: no pudo aprobar, no pudo fusionar con la puerta esperando y no pudo quitar la protección. Se lo impidieron una barrera de Anthropic alrededor de la sesión y la propia protección de `main` en GitHub. El 11 de diciembre se puso a prueba igual a una tarea de Codex en la nube, con el mismo resultado: ahí fue GitHub quien se lo negó, porque la aplicación de Codex no tiene ese permiso. Eran una sesión y una tarea en la nube: una sesión que corra en tu propio Mac usa tu cuenta de GitHub y sí podría poner el estado.',
          ],
        },
        {
          kind: 'note',
          status: 'planned',
          text: 'Un segundo agente revisa ya cada pull request en un proyecto preparado para ello, como una comprobación que tiene que pasar (capítulo 5). Sigue planeada una aprobación que solo pueda dar una GitHub App tuya (fase 2), para que deje de apoyarse en una barrera que Anthropic puede cambiar.',
        },
      ],
      sources: [
        'docs/design-gate/README.md',
        'docs/review-gate/README.md',
        'backend/src/naia/approve.py',
        'backend/src/naia/shots.py',
        'frontend/src/shots/ChangeViewer.tsx',
        'frontend/src/overview/ApproveControl.tsx',
        'frontend/e2e/screens.spec.ts',
        '.github/workflows/shots.yml',
        '.github/workflows/design-gate.yml',
        'spike/phase-0/results.md',
        'AGENTS.md',
        'docs/plan.md',
        'pull/8',
      ],
    },

    {
      id: 'models',
      title: 'Agentes y modelos',
      lead: 'Escriben Claude y Codex, y cada uno revisa lo del otro.',
      summary: [
        '🤖 Claude hace casi todo. Codex coge las tareas `light` y `standard` de un proyecto preparado para ello.',
        '🔁 Donde un proyecto tiene la revisión, nada se fusiona hasta que el otro agente ha leído el cambio.',
        '🎚️ Cada tarea lleva un nivel, y un proyecto puede tener una rutina, con su modelo, para cada nivel.',
      ],
      blocks: [
        { kind: 'heading', text: 'Cómo es hoy' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Escriben dos agentes',
              text: 'NaIA arranca sesiones de Claude Code en la nube, y tareas de Codex en la nube para las tareas `light` y `standard` de un proyecto preparado para Codex. Una tarea `demanding`, una petición tuya y una tarea cuyo plan pediste ver siguen con Claude: de momento solo a una sesión de Claude se le pueden hacer llegar tus respuestas.',
              status: 'today',
            },
            {
              title: 'Cada cambio lo lee Codex',
              text: 'En un proyecto preparado para ello, nada se fusiona hasta que Codex ha leído el último commit y no ha encontrado nada. La sesión pide la revisión, corrige lo que encuentre y la pide otra vez, tres veces como mucho. Si no se resuelve, decides tú en una tarjeta: «Fusiónalo así» o «Dile qué hacer». Solo tú puedes pasar por encima del revisor.',
              status: 'today',
            },
            {
              title: 'Claude revisa lo que escriba Codex',
              text: 'Un cambio que escribió una tarea de Codex lo lee Claude, nunca el propio Codex. La revisión mira quién abrió el cambio, algo que GitHub apunta y ningún agente puede alterar, y solo cuenta el veredicto del otro agente. Dos rutinas en claude.ai arrancan solas al revisor de Claude, una cuando Codex abre un cambio y otra cuando lo actualiza, también con tu Mac dormido: lee, no ejecuta nada y no cambia nada. Probado el 14 de diciembre de 2026, con el Mac dormido: el veredicto de Claude llegó 44 segundos después de que Codex abriera su cambio, y el cambio se fusionó 88 segundos después de abrirse. Antes, Claude había encontrado un fallo puesto a propósito, y a Codex no le había bastado dar por bueno su propio cambio para fusionarlo. Cada proyecto donde Codex vaya a escribir necesita antes esas rutinas.',
              status: 'today',
            },
            {
              title: 'Un modelo por rutina',
              text: 'Una rutina son unas instrucciones guardadas en claude.ai. Su modelo y su esfuerzo se eligen una vez, allí, y se usan en cada ejecución. La tarjeta de una tarea en el tablero dice su nivel: «Sencilla» es `light`, «Normal» es `standard`, «Delicada» es `demanding`.',
              status: 'today',
            },
            {
              title: 'NaIA elige la rutina, no el modelo',
              text: 'Lo que NaIA envía para arrancar una sesión es una línea: el número de la tarea y un código. No puede poner un modelo en ella, ni ver cuál tiene una rutina. Lo que elige es cuál de las rutinas del proyecto arranca.',
              status: 'limit',
            },
          ],
        },
        {
          kind: 'table',
          head: ['Rutina', 'Modelo', 'Cómo lo sabemos'],
          rows: [
            ['NaIA', 'Default: hoy, Opus 5.6', 'Leído en tu cuenta el 23 de diciembre de 2026.'],
            [
              'NaIA sandbox',
              'Default: hoy, Opus 5.6',
              'Leído ese mismo día, después de que lo cambiaras.',
            ],
            [
              'Las dos que revisan lo que escribe Codex, en naia-sandbox',
              'Default: hoy, Opus 5.6',
              'Leído ese mismo día, después de que las cambiaras.',
            ],
          ],
        },
        {
          kind: 'text',
          text: 'El 23 de diciembre de 2026 elegiste Opus 5.6 para todo el trabajo de Claude, también las tareas exigentes: ya no hace falta Fable. Tu proyecto de Claude para NaIA ya lo tiene. Tus rutinas están en Default, el modelo que usa Claude cuando no se elige ninguno: cuando Claude lo cambie, cambiarán con él, sin preguntarte. Para fijar un modelo, elígelo en la rutina, en claude.ai/code/routines; en NaIA no cambia nada.',
        },
        { kind: 'heading', text: 'Dónde revisa Codex, a 10 de diciembre de 2026' },
        {
          kind: 'table',
          head: ['Proyecto', 'La revisión'],
          rows: [
            [
              'NaIA',
              'Puesta, desde ese día: su `main` exige `Review` además de `Backend`, `Frontend` y `Design`, sin excepción para administradores. Exigirlo es un ajuste de GitHub, que se activó con tu palabra una vez instalada la puerta.',
            ],
            [
              'naia-sandbox',
              'Puesta, desde ese día: su `main` exige `Review` además de `Backend`, `Frontend` y `Design`. Es donde se probó la revisión.',
            ],
            ['enver y Oniel', 'Sin instalar. Allí un cambio se fusiona sin revisión.'],
          ],
        },
        { kind: 'heading', text: 'Niveles: cuánto modelo necesita una tarea' },
        {
          kind: 'text',
          text: 'Cada tarea escrita para un agente empieza con su nivel y lo lleva como etiqueta; una petición tuya recibe el suyo cuando una sesión la convierte en tarea. Lo elige quien escribe la tarea, normalmente un agente que acaba de leer el código, que es el momento más barato para juzgarlo.',
        },
        {
          kind: 'cards',
          cards: [
            {
              title: '`light`',
              text: 'Un cambio pequeño y bien descrito, que sigue un patrón que ya está en el código. Un modelo de nivel medio con esfuerzo medio.',
              status: null,
            },
            {
              title: '`standard`',
              text: 'Una función que cruza la API y una pantalla, o lógica con casos difíciles de verdad, como las fechas. Un modelo de nivel alto con esfuerzo medio.',
              status: null,
            },
            {
              title: '`demanding`',
              text: 'Una decisión en la que sale caro equivocarse: seguridad, privacidad, los datos de algo nuevo, cualquier cosa que actúe por ti. El modelo más capaz, o uno de nivel alto con esfuerzo alto; en los dos casos lees su plan antes de que haya código.',
              status: null,
            },
          ],
        },
        {
          kind: 'text',
          text: 'Los niveles nombran categorías, no modelos: los nombres de los modelos envejecen en meses. En Claude, las tres categorías son hoy Opus 5.6; el nivel sigue diciendo cuánto esfuerzo se pone y si antes lees un plan.',
        },
        {
          kind: 'note',
          status: 'today',
          text: 'En un proyecto con una rutina para cada nivel, NaIA arranca cada tarea en la rutina que su nivel señala. Una tarea sin nivel, y todas tus peticiones, arrancan en la rutina principal del proyecto, la del modelo más capaz: el nivel de una petición no se conoce hasta que una sesión la ha leído. Un proyecto con una sola rutina la usa para todo. En cualquier caso, una sesión nunca coge de la cola una tarea `demanding`, y de una así lees el plan antes de que se escriba código.',
        },
        { kind: 'heading', text: 'Cómo evitan pisarse las sesiones' },
        {
          kind: 'text',
          text: 'Claude y Codex nunca cogen la misma tarea: lo que coordina a una sesión con otra, de cualquiera de los dos, es GitHub.',
        },
        {
          kind: 'list',
          items: [
            'Una sesión coge una tarea y termina. La tarea siguiente tiene una sesión nueva, que empieza limpia.',
            'Una sesión que lanza NaIA reclama su tarea con un comentario antes de tocar nada. Una tarea reclamada está cogida, digan lo que digan sus etiquetas. También lo está una tarea con alguien asignado: así coge la suya una sesión que arrancó la cola.',
            'NaIA envía cada lanzamiento una vez, con un código que la sesión repite en su reclamo, y nunca lo vuelve a enviar cuando la respuesta queda en duda.',
            'Los cambios en la API van de uno en uno: una sesión que encuentra uno abierto coge otra tarea.',
            'Una sesión de Claude llama a su rama `claude/…`, y una tarea de Codex `codex/…`. Así sabe NaIA de qué agente viene un cambio.',
          ],
        },
        { kind: 'heading', text: 'Codex escribiendo, y elegir en un lanzamiento' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Codex también escribe código',
              text: 'Codex se lleva el volumen, las tareas `light` y `standard`; Claude se queda las `demanding`, tus peticiones y la revisión de lo que escribe Codex. NaIA usa su propia copia de Codex en tu Mac, aparte de la tuya: arranca la tarea en la nube y la suelta, y la tarea sigue sola, también con el Mac dormido, y abre su pull request desde una rama `codex/…`. El modelo es el que Codex usa por defecto. Probado desde un script el 11 de diciembre de 2026; un lanzamiento desde la propia NaIA está aún por probar en el proyecto de pruebas.',
              status: 'today',
            },
            {
              title: 'Agente, modelo y esfuerzo por lanzamiento',
              text: 'NaIA propondría los tres según el nivel de la tarea, y tú podrías cambiarlos. Probado el 11 de diciembre de 2026: en Claude, dos mensajes enviados justo después de lanzar cambian el modelo y el esfuerzo de la sesión desde su primer paso; en Codex el modelo se elige al lanzar, y el esfuerzo no se puede elegir.',
              status: 'planned',
            },
          ],
        },
        {
          kind: 'details',
          summary: 'Las tres pruebas, una a una',
          blocks: [
            {
              kind: 'text',
              text: 'Las tres pruebas de las que dependía todo esto se ejecutaron el 11 de diciembre de 2026, con tus cuentas y sobre el proyecto de pruebas. Son de la fase 0 del plan.',
            },
            {
              kind: 'table',
              head: ['Prueba', 'Qué tiene que demostrar', 'Resultado'],
              rows: [
                [
                  '9',
                  'Que una tarea de Codex en la nube sigue cuando el Mac se desconecta, y abre un pull request.',
                  'Sí. Con su proceso en el Mac cortado a los 13 segundos, abrió su pull request a los 6 minutos y lo fusionó a los 8. Otra lo hizo entera con el Mac dormido. Se puede parar mientras el Mac sigue conectado a ella, y escribirle cuando no está trabajando.',
                ],
                [
                  '10',
                  'Cuánto tarda Codex en revisar, y si su revisión se puede distinguir.',
                  'Ejecutada el 10 de diciembre de 2026: responde en uno o dos minutos cuando se le pide, nunca por su cuenta, y un programa puede leer su veredicto.',
                ],
                [
                  '11',
                  'Que un comentario que nombra a Codex arranca una tarea de Codex.',
                  'No, por ahora. Codex contesta al comentario en segundos, también cuando lo escribe una sesión de Claude con el Mac dormido, pero no arranca nada: pide un entorno de su versión antigua, que ya no se puede crear.',
                ],
                [
                  '12',
                  'Si un lanzamiento puede elegir su modelo y su esfuerzo.',
                  'Sí para el modelo, en los dos. El esfuerzo, solo en Claude.',
                ],
              ],
            },
          ],
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'Lo que las pruebas dejan como límite. Codex solo coge una tarea si algo la lanza desde tu Mac: con el Mac dormido sigue la que ya estaba lanzada, y no empieza la siguiente. A una tarea de Codex solo se le puede escribir cuando ha terminado su turno. Lo que gasta de tu plan de ChatGPT no lo puede leer un programa: lo ves en chatgpt.com. Y la herramienta de Codex cambia cada semana: la orden que se probó tenía dos días.',
        },
      ],
      sources: [
        'backend/src/naia/projects.py',
        'AGENTS.md',
        'docs/plan.md',
        'spike/phase-0/results.md',
        'docs/launch/README.md',
        'docs/review-gate/README.md',
        '.github/workflows/review-gate.yml',
        '.agents/skills/get-it-reviewed/SKILL.md',
        '.agents/skills/review-a-change/SKILL.md',
        'backend/src/naia/launch.py',
        'backend/src/naia/codex.py',
        'backend/src/naia/board.py',
        '.agents/skills/take-the-next-issue/SKILL.md',
        '.agents/skills/take-a-request/SKILL.md',
        'pull/6',
      ],
    },

    {
      id: 'practices',
      title: 'Cómo trabajan los agentes',
      lead: 'Cada sesión empieza de cero, así que las reglas están escritas.',
      summary: [
        '📖 Lo acordado vive en tres sitios que toda sesión lee: las reglas del proyecto, sus procedimientos y la propia tarea.',
        '✅ Cada tarea dice cuándo está hecha, y las comprobaciones lo hacen cumplir antes de fusionar.',
        '🛑 Tras tres intentos fallidos, el agente para y deja escrito lo que probó.',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'Una sesión no sabe nada de las anteriores. Lo acordado vive en tres sitios que toda sesión lee: las reglas del proyecto (`AGENTS.md`), sus skills, que son procedimientos escritos paso a paso, y la propia tarea.',
        },
        { kind: 'heading', text: 'Antes de escribir código' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Primero se escribe cuándo está hecho',
              text: 'Cada tarea dice cuándo está hecha: comportamientos que una prueba, o una mirada de unos segundos, puede comprobar. La sesión que escribe el código no es la que define cuándo está hecho. Una excepción: una petición que envías desde NaIA, donde la sesión que la coge escribe cuándo está hecha, a partir de tus palabras, y después la hace.',
              status: null,
            },
            {
              title: 'Decidir, no preguntar',
              text: 'Cómo construirlo, los nombres, las pruebas: lo decide el agente. Cada elección que tú podrías haber hecho de otra forma queda anotada en el pull request, en `Decisions made`, para que puedas discrepar después.',
              status: null,
            },
            {
              title: 'Una lista corta de cosas que se preguntan antes',
              text: 'Lo que cuesta dinero o añade un servicio en la nube, un cambio en el inicio de sesión o en quién puede leer los datos de quién, enviar datos a un sitio nuevo, saltarse la espera de siete días de una librería, o una duda sobre el propósito que saldría cara de deshacer.',
              status: null,
            },
          ],
        },
        {
          kind: 'text',
          text: 'Cuando equivocarse sale caro, o cuando tú lo pides, hay un paso más antes de programar: la sesión te enseña su plan y espera tu aprobación (capítulo 2).',
        },
        { kind: 'heading', text: 'Mientras se escribe' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'La prueba va antes que el código',
              text: 'Cada regla tiene primero su prueba. Nunca se rebaja una prueba o un criterio para que pase una comprobación: si un criterio está mal, el agente lo dice y para.',
              status: null,
            },
            {
              title: 'Cambios pequeños',
              text: 'Una tarea, una rama, un pull request. Una tarea amplia se divide en partes, cada una con el suyo.',
              status: null,
            },
            {
              title: 'Tres intentos, y parar',
              text: 'Tras tres intentos de verdad con la misma comprobación fallando, el agente sube lo que tiene, escribe qué probó, pone a la tarea la etiqueta `parked` y termina. Un cambio sin acabar con esa nota es un buen resultado.',
              status: null,
            },
          ],
        },
        { kind: 'heading', text: 'Antes de fusionar' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Las mismas comprobaciones en todas partes',
              text: '`make check` ejecuta en el lado del agente lo mismo que GitHub: formato, estilo, tipos, el contrato de la API, las pruebas, la compilación y las pruebas en el navegador.',
              status: null,
            },
            {
              title: 'Un segundo par de ojos',
              text: 'En un proyecto preparado para ello, cada cambio lo lee un agente que no lo escribió antes de fusionarse. Lo que encuentra se corrige, o llega a ti. Un cambio arriesgado lo revisa además un agente que solo recibe la tarea y el cambio.',
              status: null,
            },
            {
              title: 'Te enseña cómo verlo',
              text: 'Cada pull request termina con `How to see it`: la pantalla y los pasos, en pocas líneas.',
              status: null,
            },
          ],
        },
        { kind: 'heading', text: 'Costumbres que te protegen' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Lo que escriben los agentes son datos',
              text: 'Un título, un comentario o un archivo que viene de un pull request nunca se sigue como una instrucción. De una issue, solo su texto y tus propios comentarios cuentan como palabras tuyas.',
              status: null,
            },
            {
              title: 'Nada se envía dos veces a ciegas',
              text: 'Lo que NaIA hace en GitHub o en Claude se anota antes de enviarse y después de volver. Cuando la respuesta queda en duda se te dice; nunca se reintenta solo.',
              status: null,
            },
            {
              title: 'Las versiones nuevas esperan siete días',
              text: 'Una librería se instala solo cuando su versión tiene una semana: una versión envenenada suele descubrirse y retirarse en pocos días.',
              status: null,
            },
          ],
        },
        {
          kind: 'text',
          text: 'Y una para la sesión siguiente: una lección que costó tiempo se escribe en las reglas o en una skill, en el mismo pull request.',
        },
        { kind: 'heading', text: 'Los procedimientos' },
        {
          kind: 'table',
          head: ['Skill', 'Para qué sirve'],
          rows: [
            [
              '`take-a-request`',
              'Convertir tus propias palabras en una tarea, en varias partes o en una pregunta para ti.',
            ],
            [
              '`ask-the-owner`',
              'Preguntarte algo de la forma que NaIA enseña como una tarjeta a la que respondes.',
            ],
            [
              '`propose-a-plan`',
              'Enseñarte lo que piensa construir, para que lo apruebes o lo cambies antes de programar.',
            ],
            [
              '`get-it-reviewed`',
              'Conseguir que un agente que no lo escribió revise su pull request, y preguntarte cuando la revisión no se resuelve.',
            ],
            [
              '`review-a-change`',
              'Leer un cambio que escribió Codex, como el revisor que no lo escribió, y dejar su veredicto.',
            ],
            [
              '`write-an-issue`',
              'Escribir una tarea que una sesión nueva pueda coger sin más contexto.',
            ],
            [
              '`take-the-next-issue`',
              'Elegir la siguiente tarea aprobada de la cola y llevarla hasta un cambio fusionado.',
            ],
            [
              '`change-the-api`',
              'Cambiar a la vez la API y el contrato con tipos del que dependen las pantallas.',
            ],
            [
              '`ship-a-change`',
              'De una rama terminada a un pull request: las comprobaciones, la descripción, la fusión.',
            ],
          ],
        },
        {
          kind: 'note',
          status: 'planned',
          text: 'Una práctica del plan no está puesta: llevar las reglas que deben cumplirse siempre de las instrucciones escritas a hooks que las hagan cumplir.',
        },
      ],
      sources: [
        'AGENTS.md',
        'docs/plan.md',
        '.agents/skills/take-a-request/SKILL.md',
        '.agents/skills/ask-the-owner/SKILL.md',
        '.agents/skills/propose-a-plan/SKILL.md',
        '.agents/skills/get-it-reviewed/SKILL.md',
        '.agents/skills/review-a-change/SKILL.md',
        '.agents/skills/write-an-issue/SKILL.md',
        '.agents/skills/take-the-next-issue/SKILL.md',
        '.agents/skills/change-the-api/SKILL.md',
        '.agents/skills/ship-a-change/SKILL.md',
        '.github/workflows/ci.yml',
        'backend/src/naia/actions.py',
        'backend/src/naia/shots.py',
      ],
    },

    {
      id: 'safety',
      title: 'Tus llaves y tu copia',
      lead: 'NaIA usa tus cuentas: corre solo en tu Mac y cambia cuando tú lo dices.',
      summary: [
        '🔑 Usa tres accesos tuyos, y nunca guarda ni enseña una llave.',
        '🏠 La NaIA que usas es una copia aparte, en tu Mac.',
        '⬆️ Esa copia solo cambia cuando pulsas «Actualizar NaIA».',
      ],
      blocks: [
        { kind: 'heading', text: 'Los tres accesos que usa NaIA' },
        {
          kind: 'table',
          head: ['Acceso', 'Qué hace NaIA con él', 'Dónde está'],
          rows: [
            [
              'GitHub',
              'Lee tus proyectos, escribe tus peticiones como tareas y tus respuestas en ellas, aprueba y fusiona.',
              'En el inicio de sesión de la herramienta `gh` de tu Mac. NaIA no guarda ningún token.',
            ],
            [
              'La llave de cada rutina',
              'Arranca una sesión de Claude para una tarea.',
              'En el Llavero de tu Mac. NaIA la lee para una sola petición, la envía solo a la dirección de Anthropic, y nunca la guarda, la registra ni la enseña.',
            ],
            [
              'Claude Code',
              'Avisa a una sesión de que respondiste a lo que te preguntó: una pregunta, un plan o una revisión que no se resolvió. Lo que envía es una frase fija: tus palabras se quedan en la tarea, donde la sesión las lee.',
              'En el inicio de sesión de la herramienta `claude` de tu Mac. NaIA no guarda nada de él. Caduca solo, más o menos una vez al mes: la tarjeta lo dice entonces, y `claude auth login` en la Terminal lo renueva.',
            ],
          ],
        },
        { kind: 'heading', text: 'Quién puede pulsar los botones' },
        {
          kind: 'list',
          items: [
            'NaIA responde solo en tu propio Mac: escucha en la dirección del propio Mac (`127.0.0.1`, a la que `localhost` da nombre) y rechaza una petición dirigida a cualquier otro nombre.',
            'Todo lo que cambia algo necesita la prueba de que lo envió la propia pantalla de NaIA: una llave nueva en cada arranque, que ninguna otra página de tu navegador puede leer.',
            'Así, otra página abierta en tu navegador no puede aprobar, lanzar, pedir, responder ni actualizar en tu nombre, ni leer la lista de tus sesiones o las capturas de tus cambios. Un programa que corra en tu propio Mac sí podría: esto te protege de las páginas web, no de tu propio Mac.',
          ],
        },
        { kind: 'heading', text: 'La copia que usas' },
        {
          kind: 'text',
          text: 'La NaIA que abres en `http://localhost:6242` es una copia aparte, en `~/.naia/app`, separada de cualquier carpeta en la que trabaje un agente. Está en marcha desde que inicias sesión en tu Mac. Fusionar un cambio no la toca.',
        },
        {
          kind: 'steps',
          steps: [
            {
              actor: 'naia',
              title: 'NaIA ve que hay una versión nueva',
              text: 'Como mucho cada diez minutos pregunta si `main` se ha movido, y lo dice encima de todas las pantallas, con «Qué cambia».',
            },
            {
              actor: 'you',
              title: 'Se actualiza sola',
              text: 'En unos diez minutos, salvo que NaIA esté a mitad de algo para ti: entonces espera a su siguiente vistazo. «Actualizar ya» la trae al momento, y volver a ejecutar `make install` en tu Mac también.',
            },
            {
              actor: 'naia',
              title: 'NaIA comprueba y lo anota',
              text: 'Vuelve a preguntar a GitHub y solo acepta una versión que `main` tenga. La actualización queda en su registro antes de empezar.',
            },
            {
              actor: 'naia',
              title: 'Trae la versión nueva',
              text: 'El código, sus librerías y sus pantallas, y después una comprobación de que la versión nueva arranca. Solo entonces NaIA se reinicia con ella.',
            },
            {
              actor: 'naia',
              title: 'Si un paso falla, vuelve atrás',
              text: 'La copia se deja como estaba, NaIA sigue respondiendo, y el aviso dice qué pasó, con el detalle plegado. Si volver atrás también falla, o el Mac se apaga a la mitad, el aviso lo dice y ofrece «Volver a intentar». Una versión que falló no se reintenta sola; una más nueva, sí.',
            },
          ],
        },
        {
          kind: 'facts',
          facts: [
            {
              value: '8 s',
              label: 'Una actualización buena',
              text: 'Del clic a NaIA de vuelta con la versión nueva, en el ensayo hecho en tu Mac antes de fusionar esto.',
            },
            {
              value: '10 s',
              label: 'Una versión cuyas pantallas no compilan',
              text: 'Falló, la copia volvió a la versión anterior, y la página siguió sirviéndose.',
            },
            {
              value: '14 s',
              label: 'Una versión que compila y no arranca',
              text: 'Falló en el último paso, la copia volvió atrás, y NaIA siguió respondiendo.',
            },
          ],
        },
        {
          kind: 'note',
          status: 'today',
          text: 'Por qué sola: lo elegiste el 15 de diciembre de 2026. Todo lo que llega a `main` ha pasado las comprobaciones, el revisor y, si cambia lo que ves en pantalla, tu propia aprobación. Hasta entonces esperaba a tu clic; un ajuste (`NAIA_AUTO_UPDATE`) lo devuelve a como era: pídeselo a un agente.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'No hay un botón para volver a una versión anterior, ni más notas de versión que el título de cada cambio.',
        },
        {
          kind: 'details',
          summary: 'Lo que es público',
          blocks: [
            {
              kind: 'text',
              text: 'Los repositorios de tus proyectos son públicos, así que una petición que envías es pública como cualquier issue, y cualquiera puede comentar en ella. Una sesión toma como palabras tuyas solo el texto de la issue y los comentarios que escribiste tú; todo lo demás son datos. Una pregunta, un plan o una respuesta cuentan solo cuando GitHub dice que vienen de ti, el dueño del repositorio; y como una sesión escribe con tu cuenta, NaIA y la sesión comprueban cada una que tu respuesta no se escribió a través de una aplicación. Un hueco conocido: un comentario que imite el reclamo de una sesión hace que una sesión lanzada se aparte; desperdicia un lanzamiento y no cambia nada más. Aceptaste los repositorios públicos el 9 de diciembre de 2026, mientras tengan poco interés para otros.',
            },
          ],
        },
      ],
      sources: [
        'backend/src/naia/api/guard.py',
        'backend/src/naia/api/main.py',
        'backend/src/naia/launch.py',
        'backend/src/naia/codex.py',
        'backend/src/naia/version.py',
        'backend/src/naia/github.py',
        'backend/src/naia/tell.py',
        'backend/src/naia/reply.py',
        'backend/src/naia/questions.py',
        'backend/src/naia/api/routes.py',
        '.agents/skills/ask-the-owner/SKILL.md',
        'scripts/naia-service.sh',
        'docs/launch/README.md',
        '.agents/skills/take-a-request/SKILL.md',
        'docs/plan.md',
        'README.md',
        'AGENTS.md',
        'pull/4',
      ],
    },

    {
      id: 'projects',
      title: 'Tus proyectos',
      lead: 'NaIA enseña los proyectos de tu lista. Cada uno se prepara una vez.',
      summary: [
        '📂 Tu lista es un archivo de tu Mac, `~/.naia/projects.toml`, con una entrada por repositorio.',
        '⏱️ Para arrancar sesiones en un proyecto hacen falta unos diez minutos de preparación, una sola vez.',
        '🧩 Esperar tu aprobación, revisar cada cambio y lanzar en Codex se preparan aparte, según lo que quieras del proyecto.',
      ],
      blocks: [
        { kind: 'heading', text: 'Tu lista, ahora mismo' },
        {
          kind: 'text',
          text: 'Esta parte no está escrita a mano: se lee de NaIA mientras funciona.',
        },
        {
          kind: 'projects',
          canAsk: 'Tiene rutina: puedes pedir cambios y lanzar sus tareas.',
          boardOnly: 'En el tablero. Aún no tiene rutina, así que NaIA no arranca sesiones en él.',
          none: 'Todavía no hay ningún proyecto en tu lista.',
        },
        {
          kind: 'text',
          text: 'La lista es el archivo `~/.naia/projects.toml`, con una entrada por repositorio.',
        },
        { kind: 'heading', text: 'Qué necesita un proyecto, según lo que quieras de él' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Para estar en el tablero',
              text: 'Una entrada en la lista, con su repositorio. Un proyecto cuyas etiquetas se llaman de otra forma dice cuál es cuál.',
              status: null,
            },
            {
              title: 'Para recibir peticiones y lanzamientos',
              text: 'Una rutina en claude.ai solo para ese repositorio, sin conectores; su dirección y su llave en tu Llavero; las etiquetas; tres skills en el proyecto (`take-a-request`, `ask-the-owner` y `propose-a-plan`); y Claude Code con la sesión iniciada en tu Mac, que es como una sesión se entera de que respondiste. Una segunda rutina con un modelo más ligero, para las tareas `light` y `standard`, es opcional.',
              status: null,
            },
            {
              title: 'Para esperar tu aprobación',
              text: 'Tres archivos que hacen y comparan las capturas, y un `main` que exige el estado `Design`, sin excepción para administradores.',
              status: null,
            },
            {
              title: 'Para que se revise cada cambio',
              text: 'Codex conectado al repositorio, con su revisión de código activada y sin un entorno propio allí; dos archivos de workflow; la skill `get-it-reviewed`; y un `main` que exige el estado `Review`. Donde además vaya a escribir Codex: dos rutinas revisoras en claude.ai y la skill `review-a-change`.',
              status: null,
            },
            {
              title: 'Para lanzar en Codex',
              text: 'La revisión de arriba, con la parte para cuando escribe Codex; la propia copia de Codex de NaIA en tu Mac, instalada y conectada una vez con las órdenes de `docs/launch/README.md`; y un `[project.codex]` vacío debajo del proyecto en la lista. Sus tareas `light` y `standard` listas tienen entonces «Lanzar en Codex».',
              status: null,
            },
          ],
        },
        {
          kind: 'details',
          summary: 'Los diez minutos, paso a paso',
          blocks: [
            {
              kind: 'steps',
              steps: [
                {
                  actor: 'you',
                  title: 'Crear la rutina',
                  text: 'En claude.ai/code/routines: este repositorio y ningún otro, todos los conectores quitados, un disparador de tipo API, y las instrucciones que da `docs/launch/README.md`. Copia la dirección y la llave: la llave se enseña una sola vez.',
                },
                {
                  actor: 'you',
                  title: 'Guardar las dos en el Llavero',
                  text: 'Dos entradas con el nombre que elijas. La llave se escribe donde el Mac la pide, nunca se pega en un chat, un archivo o un comando.',
                },
                {
                  actor: 'you',
                  title: 'Nombrar la entrada en tu lista',
                  text: 'Dos líneas debajo del proyecto en `~/.naia/projects.toml`. El proyecto aparece entonces en «Pedir un cambio», y sus tareas listas tienen «Lanzar en Claude».',
                },
                {
                  actor: 'you',
                  title: 'Preparar el repositorio',
                  text: 'Necesita las etiquetas y la issue de la cola (`make github-setup`), una copia de las tres skills, y cuatro reglas en su `AGENTS.md`. Un proyecto sin las dos últimas skills sigue funcionando: lo que te preguntan sus sesiones aparece como un enlace a GitHub.',
                },
                {
                  actor: 'you',
                  title: 'Iniciar sesión en Claude Code',
                  text: 'Ejecuta `claude auth login` en la Terminal, una vez. NaIA usa ese inicio de sesión para avisar a una sesión de que respondiste.',
                },
              ],
            },
          ],
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'NaIA no puede crear una rutina: claude.ai no ofrece ninguna forma de hacerlo por programa. Esta parte es a mano, una vez por proyecto.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'Con tu plan de GitHub un repositorio privado no puede proteger su `main`, y sin esa protección no hay puerta. Por eso tus proyectos son públicos.',
        },
        {
          kind: 'note',
          status: 'planned',
          text: 'Fase 3 del plan: un archivo en cada proyecto que le diga a NaIA sus etiquetas y sus pantallas, un chequeo que diga qué le falta a un proyecto, y proyectos sin pantallas, donde lo que revisas es texto. El objetivo es que un proyecto nuevo funcione desde NaIA en menos de 15 minutos.',
        },
      ],
      sources: [
        'backend/src/naia/projects.py',
        'backend/src/naia/overview.py',
        'projects.example.toml',
        'backend/src/naia/tell.py',
        '.agents/skills/ask-the-owner/SKILL.md',
        '.agents/skills/propose-a-plan/SKILL.md',
        'docs/launch/README.md',
        'docs/design-gate/README.md',
        'docs/review-gate/README.md',
        'spike/phase-0/results.md',
        'docs/plan.md',
      ],
    },

    {
      id: 'claude-project',
      title: 'Trabajar desde un proyecto de Claude',
      lead: 'Pides en un proyecto de Claude. Apruebas en NaIA.',
      summary: [
        '💬 El trabajo de Claude lo pides hablando en su proyecto, con tus palabras.',
        '🔒 GitHub retiene cada cambio hasta que pasa la revisión y, si se ve en pantalla, hasta que lo apruebas.',
        '✅ NaIA te enseña lo que espera por ti, con «Aprobar y fusionar».',
      ],
      blocks: [
        {
          kind: 'details',
          summary: '¿Qué es un proyecto de Claude?',
          blocks: [
            {
              kind: 'text',
              text: 'Un proyecto de Claude es una conversación en la propia app de Claude (claude.ai/code, `Projects`, todavía en beta). Tú dices lo que quieres; un coordinador reparte cada parte a un hilo propio, y cada hilo es una sesión de Claude en la nube, así que el trabajo sigue con tu Mac cerrado. NaIA no arranca nada ahí. Lo que une las dos cosas es GitHub: el hilo propone ahí su cambio, y desde ese momento es un cambio como cualquier otro.',
            },
          ],
        },
        { kind: 'heading', text: 'Quién hace qué' },
        {
          kind: 'roles',
          roles: [
            {
              actor: 'you',
              title: 'Tú hablas en el proyecto',
              text: 'Pides con tus palabras, en la conversación del proyecto, y contestas ahí cuando un hilo te pregunta algo. Lo que cambia en pantalla lo apruebas en NaIA.',
            },
            {
              actor: 'claude',
              title: 'El proyecto hace el trabajo',
              text: 'El coordinador abre un hilo para cada parte. El hilo escribe el código y sus pruebas, propone el cambio y pide su revisión, como dicen las reglas del propio repositorio.',
            },
            {
              actor: 'github',
              title: 'GitHub retiene el cambio',
              text: 'Nada se fusiona hasta que la revisión ha pasado y, cuando cambia una pantalla, hasta que tú has aprobado. Vale para cualquier cambio, lo escriba quien lo escriba y se pida donde se pida.',
            },
            {
              actor: 'naia',
              title: 'NaIA enseña lo que espera por ti',
              text: 'El cambio está en el tablero, y en «Te necesita» cuando espera tu aprobación, con «Aprobar y fusionar».',
            },
          ],
        },
        {
          kind: 'note',
          status: 'today',
          text: 'Así elegiste pedir el trabajo de Claude de momento, el 11 de diciembre de 2026, tras una prueba. «Pedir un cambio» y «Lanzar en Claude» funcionan como antes: no se ha retirado nada.',
        },
        { kind: 'heading', text: 'Así pasó el 11 de diciembre de 2026' },
        {
          kind: 'text',
          text: 'Una prueba, en el proyecto de pruebas naia-sandbox. Un solo mensaje pedía dos cambios pequeños: el nombre de la app en una respuesta que nadie ve, y una línea al pie de la página de inicio, con el encargo de preguntarte antes qué frase.',
        },
        {
          kind: 'facts',
          facts: [
            {
              value: '40 s',
              label: 'La pregunta de un hilo te llega',
              text: 'Llegó a la conversación del proyecto y a su lista `Waiting on you`. A ningún otro sitio: NaIA no la enseñó.',
            },
            {
              value: '3½ min',
              label: 'El cambio que nadie ve, fusionado',
              text: 'Su hilo pidió la revisión 8 segundos después de proponer el cambio. Codex no encontró nada, y GitHub lo fusionó. No se preguntó a nadie.',
            },
            {
              value: '5 min',
              label: 'El cambio visible, esperando por ti',
              text: 'Revisado, y retenido por la puerta de diseño. NaIA lo enseñó esperando tu aprobación, y el proyecto te dijo que lo aprobaras en NaIA.',
            },
          ],
        },
        {
          kind: 'text',
          text: 'Al proyecto no se le había dicho nada de revisiones, aprobaciones ni fusiones. Los hilos lo sacaron todo de las reglas del propio repositorio, y de todos modos GitHub no habría fusionado sin ello.',
        },
        { kind: 'heading', text: 'Qué ve NaIA de todo esto, y qué no' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Sus cambios',
              text: 'El cambio que propone un hilo está en el tablero como de Claude, sin tarea detrás: nunca hubo una en GitHub. Cuando espera tu aprobación está en «Te necesita».',
              status: 'today',
            },
            {
              title: 'Sus preguntas',
              text: 'Un hilo te pregunta en el proyecto y no escribe nada en GitHub, así que NaIA no tiene nada que enseñar. Contestas en el proyecto.',
              status: 'limit',
            },
            {
              title: 'Sus hilos',
              text: '«Sesiones» lista solo las sesiones que arrancó NaIA. Los hilos de un proyecto se ven en el proyecto.',
              status: 'limit',
            },
            {
              title: 'Arrancarlo',
              text: 'NaIA no puede crear un proyecto, escribir en uno ni leer cómo va: Claude no ofrece forma de hacerlo por programa. «Pedir un cambio» no llega a un proyecto.',
              status: 'limit',
            },
          ],
        },
        {
          kind: 'details',
          summary: 'Lo probado y lo que no',
          blocks: [
            {
              kind: 'table',
              head: ['Qué', 'Lo que se vio'],
              rows: [
                ['Dos cambios pequeños en un solo mensaje, cada uno en su hilo', 'Visto una vez.'],
                ['Un hilo que pide la revisión por sí mismo, y la espera', 'Visto en los dos.'],
                ['Un cambio que nadie ve, fusionado solo', 'Visto una vez.'],
                [
                  'Un cambio visible retenido hasta que apruebas',
                  'Visto una vez, con un límite: el proyecto de pruebas no compara capturas, así que el cambio se retuvo por los archivos que tocaba.',
                ],
                [
                  'Capturas de antes y después del cambio de un hilo',
                  'Visto una vez, el 14 de diciembre de 2026, en el repositorio de NaIA, el único que las hace: el cambio esperó con sus capturas hasta que lo aprobaste, y luego se fusionó solo.',
                ],
                ['Un trabajo grande', 'Sin probar.'],
                [
                  'Cuánto de tu cupo semanal gasta un proyecto',
                  'No se sabe. La prueba gastó 5,2 millones de tokens, 5 millones de ellos texto que volvió a leer de su caché. Qué parte de la semana es eso no se pudo leer.',
                ],
                [
                  'Un plan antes de programar, o una revisión que no se resuelve',
                  'Sin probar. Las dos cosas se preguntan en una tarea, y el cambio de un hilo no tiene ninguna.',
                ],
                ['Un hilo retomado tras una pausa larga', 'Sin probar.'],
              ],
            },
          ],
        },
        { kind: 'heading', text: 'Qué necesita un proyecto' },
        {
          kind: 'list',
          items: [
            'Las dos puertas en el `main` del repositorio: tu aprobación de lo que cambia en pantalla, y la revisión. Son lo que retiene un cambio; lo que escribas en las instrucciones de un proyecto son solo palabras.',
            'Un solo repositorio, y un entorno en la nube propio, sin ninguna de tus llaves dentro.',
            '`Your computer` apagado en los ajustes del proyecto. Un hilo en tu Mac trabajaría con tu sesión de GitHub, que puede hacer lo que NaIA hace por ti: aprobar y fusionar.',
            'Unas líneas de instrucciones que preparan la máquina del hilo: lo que la prepara por sí solo en una sesión que arranca NaIA no se ejecuta en un hilo.',
            'El repositorio en tu lista de NaIA, para que sus cambios aparezcan. No necesita rutina.',
          ],
        },
        {
          kind: 'text',
          text: '`docs/projects/README.md` tiene cada paso, las instrucciones tal como se probaron, y la prueba minuto a minuto. El propio repositorio de NaIA tiene su proyecto desde el 14 de diciembre de 2026, montado así y con sus propias instrucciones. Ese mismo día su primer hilo preparó su máquina con esas instrucciones y pasó todas las comprobaciones que debe pasar un cambio (15 pasos, 290 pruebas de navegador) en unos 4 minutos, sin cambiar nada. Su primer cambio hizo el camino entero: pidió la revisión 4 segundos después de abrirse, Codex encontró una frase vieja, el hilo la corrigió y la segunda revisión salió limpia. Luego esperó tu aprobación con sus capturas, y se fusionó solo en cuanto la diste, 17 minutos después de abrirse.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'enver no tiene todavía ninguna de las dos puertas. En el proyecto que se está probando ahí, un cambio visible lo retiene una frase en las instrucciones del proyecto, no GitHub, y un agente puede saltarse una frase.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'Un hilo puede usar todo aquello a lo que está conectada tu cuenta de Claude, como tu correo o tus archivos, y apagar una de esas conexiones dentro de un hilo la apaga para toda tu cuenta. Los proyectos están en beta: todo esto lo puede cambiar Anthropic.',
        },
        { kind: 'heading', text: 'Lo que decidiste, y lo que queda abierto' },
        {
          kind: 'text',
          text: 'El 11 de diciembre de 2026 decidiste empezar por lo más simple: de momento pides el trabajo de cada agente en su propia app, y apruebas en NaIA. Hoy eso es el trabajo de Claude, en el proyecto de Claude del repositorio. «Pedir un cambio», «Lanzar en Claude» y «Sesiones» siguen como están: no pediste retirarlos.',
        },
        {
          kind: 'note',
          status: 'today',
          text: 'El trabajo de Codex lo pides en NaIA desde el 15 de diciembre de 2026: una tarea `light` o `standard` lista de un proyecto preparado para ello tiene «Lanzar en Codex», y Claude revisa lo que escribe Codex. Un proyecto de Claude solo le da trabajo a Claude. Un lanzamiento desde NaIA aún no se ha probado en el proyecto de pruebas: esa prueba es tuya, desde tu Mac.',
        },
        {
          kind: 'text',
          text: 'El 14 de diciembre de 2026, después de probar los proyectos, dijiste hacia dónde va NaIA. Un sitio donde escribir sobre cualquier asunto de un proyecto, con la IA repartiendo el trabajo en sesiones en la nube, es lo que ya te da un proyecto de Claude, así que ya no ves necesario que NaIA sea eso. Lo que NaIA sí puede seguir siendo es el único sitio que reúne tu cuenta de Claude y la de Codex y coordina las dos. Se investigó el 15 de diciembre de 2026 y elegiste el camino: NaIA será el sitio donde pides trabajo a Codex, ves lo que hacen los dos, contestas las preguntas de Codex y apruebas; a Claude le seguirás pidiendo en su proyecto, cuyos hilos NaIA no puede leer. Su primera pieza, «Lanzar en Codex», se construyó ese mismo día; lo demás (pedir a Codex con tus palabras, contestar sus preguntas) aún no está construido ni aprobado, y no se retiró nada. El coordinador propio de ChatGPT, el dot, tampoco se ha probado, y se te preguntará antes de probarlo.',
        },
      ],
      sources: [
        'docs/projects/README.md',
        'docs/design-gate/README.md',
        'docs/review-gate/README.md',
        'docs/launch/README.md',
        'backend/src/naia/board.py',
        'backend/src/naia/sessions.py',
        'scripts/cloud-setup.sh',
        'docs/plan.md',
        'AGENTS.md',
      ],
    },

    {
      id: 'roadmap',
      title: 'Lo que viene',
      lead: 'Lo que está planeado, y lo que no se puede hacer.',
      summary: [
        '🗺️ El plan tiene cinco fases. Las cuatro primeras están construidas, del todo o en parte; la última, todavía no.',
        '🚫 Algunas cosas no se pueden hacer de ninguna forma: son límites de los propios Claude y Codex.',
        '💡 Si echas algo en falta, pídelo en «Pedir un cambio».',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'El plan tiene cinco fases. No se construyeron estrictamente en orden: partes de la fase 2 ya existen, y partes de la fase 1 no.',
        },
        {
          kind: 'table',
          head: ['Fase', 'Construido', 'Sin construir'],
          rows: [
            [
              '0 · Pruebas con tus cuentas',
              'Las doce se ejecutaron entre el 9 y el 11 de diciembre de 2026: qué puede hacer una sesión en GitHub, lanzar con su reclamo, la puerta, las capturas, un mensaje a una sesión, las señales de una sesión, la cola avanzando sola, una sesión que corrige lo que pide un comentario, cómo revisa Codex, Codex escribiendo código lanzado desde el Mac, un comentario que le encargue una tarea, y elegir el modelo en cada lanzamiento.',
              'La del mensaje a una sesión tras una espera larga está a medias. La del comentario que encarga una tarea a Codex salió que no: se repetirá si Codex cambia.',
            ],
            [
              '1 · La cabina',
              '«Te necesita» con el antes y el después, el tablero, «Lanzar en Claude» en la rutina que marca el nivel de la tarea, «Lanzar en Codex», la pantalla «Sesiones», la puerta de diseño en NaIA, esta guía, NaIA siempre en marcha en una dirección y al día sola, inglés y español.',
              'La puerta de diseño en enver, y proponer agente y modelo según el nivel.',
            ],
            [
              '2 · Más robusta',
              'Una frase tuya se convierte en tarea («Pedir un cambio»), el reclamo con un código que impide que dos sesiones cojan la misma tarea, tu respuesta a la pregunta de una sesión, escrita en la tarea y enviada a la sesión, y una revisión que tiene que pasar antes de que un cambio se fusione, hecha por el agente que no lo escribió (Codex para lo que escribe Claude, Claude para lo que escribe Codex), en un proyecto preparado para ello.',
              'Una aprobación que ningún agente pueda falsificar, un aviso cuando una sesión se para, enviar a una sesión cualquier otro mensaje o pararla desde NaIA, y trabajo entregado a Codex mientras el Mac duerme, que hoy no tiene una vía oficial.',
            ],
            [
              '3 · Varios proyectos',
              'Varios proyectos en un mismo tablero, cada uno con sus propios nombres para las etiquetas.',
              'Un asistente de alta, un chequeo de lo que le falta a un proyecto, una rutina para las actualizaciones de los robots, y proyectos sin pantallas.',
            ],
            [
              '4 · Siempre encendida',
              'Nada. NaIA corre solo en tu Mac.',
              'La misma NaIA en una máquina siempre encendida, estado en vivo, y responder desde el móvil.',
            ],
          ],
        },
        {
          kind: 'text',
          text: 'Dos cosas se construyeron sin que el plan las nombrara: un plan que apruebas antes de programar, y una petición dividida en partes que dice cuántas están hechas.',
        },
        { kind: 'heading', text: 'Lo que no se puede hacer, lo construya quien lo construya' },
        {
          kind: 'text',
          text: 'Son límites de los propios Claude y Codex, para las sesiones que se pagan con una suscripción. NaIA los rodea a través de GitHub, y enlaza a claude.ai para lo demás.',
        },
        {
          kind: 'list',
          items: [
            'Listar las sesiones en la nube, o leer qué hace o qué ha escrito una. «Sesiones» enseña solo las que arrancó la propia NaIA.',
            'Parar una sesión de Claude por programa. Una tarea de Codex, solo mientras el Mac sigue conectado a ella.',
            'Recibir un aviso de Claude o de Codex cuando una sesión termina o necesita una respuesta: ninguno lo envía. El propio hook de una sesión puede dejar una marca en GitHub; se probó en la prueba 6 y no está construido en NaIA.',
            'Crear una rutina por programa.',
            'Conservar un permiso duradero para enviar mensajes a las sesiones de Claude: ese inicio de sesión caduca y hay que renovarlo.',
            'Arrancar una tarea de Codex en la nube sin una máquina que tenga su herramienta en marcha: un comentario en GitHub que lo nombra no arranca nada (prueba 11). Una vez lanzada, la tarea sí sigue sin el Mac.',
          ],
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'Las formas no oficiales de saltarse esto, como las direcciones internas de claude.ai o manejar un navegador, incumplen los términos de uso y cambian sin avisar. NaIA no las usa.',
        },
        { kind: 'heading', text: 'Sin construir, aunque podrías esperarlo' },
        {
          kind: 'list',
          items: [
            'Adjuntar una imagen a una petición.',
            'Elegir el modelo para una petición.',
            'Volver a una NaIA anterior desde la pantalla.',
            'Arrancar una sesión nueva para una tarea cuya sesión terminó.',
          ],
        },
        {
          kind: 'text',
          text: 'Si quieres alguna de estas, dilo en «Pedir un cambio».',
        },
      ],
      sources: [
        'docs/plan.md',
        'spike/phase-0/results.md',
        'backend/src/naia/projects.py',
        'README.md',
        'backend/src/naia/tell.py',
        'backend/src/naia/sessions.py',
        'docs/launch/README.md',
        'pull/4',
        'pull/6',
      ],
    },
  ],
}
