// Everything the visor says, in Spanish. Same keys as en.ts, which explains how to write them.
import type { Text } from './en.ts'
import { guide } from './guide.es.ts'

export const es: Text = {
  loading: 'Cargando…',
  unavailable: 'NaIA no responde. Comprueba que sigue abierta en este Mac.',
  notFound: 'No hay nada en esta dirección.',
  backHome: 'Volver a lo que te necesita',

  navNeedsYou: 'Te necesita',
  navBoard: 'Tablero',
  navSessions: 'Sesiones',
  navGuide: 'Cómo funciona',
  language: 'Idioma',
  refresh: 'Actualizar',
  readWhen: (when: string) => `Leído de GitHub ${when}`,
  justNow: 'ahora mismo',

  // The notice that a newer NaIA is ready (the copy that stays running on this Mac).
  updateReady: 'Hay una versión nueva de NaIA.',
  updateReadyAuto: 'Hay una versión nueva de NaIA. Se pone sola en unos minutos.',
  updateNow: 'Actualizar ya',
  updateWhat: 'Qué cambia',
  update: 'Actualizar NaIA',
  updating: 'Actualizando NaIA. Vuelve solo en un minuto.',
  updateFailed: 'La actualización no terminó.',
  updateRetry: 'Volver a intentar',
  updateEnded: {
    cut_short: 'NaIA se paró a la mitad.',
    went_back: 'NaIA volvió a la versión que tenía.',
    stuck:
      'NaIA no pudo volver a la versión que tenía. Si al reintentar falla, pide a un agente que ejecute make install.',
  },

  // Asking for a change in his own words.
  ask: 'Pedir un cambio',
  askHeading: '¿Qué quieres que se haga o se cambie?',
  askProject: 'Proyecto',
  askWords: 'Con tus palabras',
  askPlaceholder:
    'Por ejemplo: enseña la semana en la primera pantalla, para ver lo planeado sin abrir el tablero.',
  askNote:
    'Claude lo convierte en tareas y las hace. Lo que cambie en pantalla espera tu aprobación.',
  askPlan: 'Enséñame el plan antes de programar',
  askSend: 'Enviar a Claude',
  askSending: 'Enviando…',
  askSent: (issue: number) => `Enviado. Es la tarea #${issue} del tablero.`,
  askNotStarted: (issue: number) =>
    `Está en el tablero como tarea #${issue}, pero NaIA no pudo confirmar que arrancara una sesión.`,
  askLaunchLater: 'Su tarjeta en el tablero dice qué se puede hacer.',
  askAnother: 'Pedir otra cosa',
  askNoProject:
    'Ninguno de tus proyectos puede arrancar sesiones de Claude todavía. El README explica cómo darle su rutina a un proyecto.',

  needsYouHeading: (count: number) =>
    count === 1 ? '1 cosa te necesita.' : `${count} cosas te necesitan.`,
  nothingNeedsYou: 'Ahora mismo nada te necesita.',
  couldNotCheck: 'No se ha podido comprobar todo.',
  movingAlone: (count: number) =>
    count === 1 ? '1 tarea avanza sola.' : `${count} tareas avanzan solas.`,
  seeBoard: 'Ver el tablero',
  openOnGitHub: 'Abrir en GitHub',
  approve: 'Aprobar y fusionar',
  mergeAgain: 'Intentar fusionarlo otra vez',
  approveAsk: '¿Fusionar este cambio?',
  approveYes: 'Sí, fusionarlo',
  approveNo: 'Todavía no',
  approved: 'Aprobado. GitHub lo está fusionando.',
  details: 'Detalles',
  lastChange: (when: string) => `Último cambio ${when}`,
  workedBy: 'Agente',
  nobody: 'ninguno',
  checksHeading: 'Comprobaciones',
  noChecks: 'No se ha ejecutado ninguna comprobación.',
  updatesHeading: (count: number) =>
    count === 1
      ? '1 actualización automática está esperando.'
      : `${count} actualizaciones automáticas están esperando.`,
  updatesWhat: (count: number) =>
    count === 1
      ? 'La abrió un robot para mantener el proyecto al día, y sigue sin fusionarse.'
      : 'Las abrió un robot para mantener el proyecto al día, y siguen sin fusionarse.',
  updatesWhy: (count: number) =>
    count === 1
      ? 'Suelen fusionarse solas. Si esta se queda, necesita que alguien la mire.'
      : 'Suelen fusionarse solas. Las que se quedan necesitan que alguien las mire.',
  reasons: {
    design: {
      what: 'Un cambio visible está listo y espera tu aprobación.',
      why: 'No se fusiona nada hasta que lo hayas visto.',
    },
    unheard: {
      what: 'Respondiste, pero la sesión no ha seguido.',
      why: 'Tu respuesta está en la tarea. Puede que la sesión aún no lo sepa.',
    },
    blocked: {
      what: 'El agente se ha parado y necesita una respuesta tuya.',
      why: 'La tarea no avanzará hasta que contestes.',
    },
    stuck: {
      what: 'Este cambio lleva un tiempo abierto y nadie lo mueve.',
      why: 'Puede que necesite un empujón, o cerrarse.',
    },
    stalled: {
      what: 'El trabajo en esta tarea empezó y después se quedó en silencio.',
      why: 'Puede que la sesión se cerrara sin terminar el trabajo.',
    },
    unmerged: {
      what: 'Aprobaste este cambio, pero GitHub no lo fusionó.',
      why: 'Sigue aprobado. Prueba a fusionarlo otra vez, o ábrelo para ver qué lo impide.',
    },
  },
  // A session parked its task and asks him something; he answers here.
  asks: 'Claude se ha parado y te pregunta:',
  recommended: 'Recomendada',
  cutNote: 'No todo lo que escribió Claude cabe aquí. Léelo entero en GitHub antes de responder.',
  questionMore: 'Más de Claude',
  replyWords: 'O respóndele con tus palabras',
  replyWordsOnly: 'Tu respuesta',
  replySend: 'Enviar respuesta',
  replyNote: 'Tu respuesta queda escrita en la tarea, y NaIA avisa a Claude para que la lea.',
  // A plan: what a session intends to build, for him to approve or change before any code.
  proposes: 'Claude te propone un plan:',
  planSteps: 'Pasos',
  planShows: 'Lo que verás',
  planDecisions: 'Decidido por ti',
  planRisks: 'Riesgos',
  planAnswer: 'Tu decisión',
  planApprove: 'Aprobar el plan',
  planChange: 'Cambiar algo',
  planApproveWords: 'Añade algo, si quieres',
  planChangeWords: '¿Qué hay que cambiar?',
  planNote: 'No se escribe código hasta que apruebes.',
  // A review that was not settled: the reviewer still objects, or never answered.
  unsettled: 'La revisión de este cambio no está resuelta:',
  reviewFound: 'Lo que escribió el revisor',
  reviewSilent: 'El revisor aún no ha revisado este cambio.',
  reviewElsewhere: 'Lee en GitHub lo que escribió el revisor.',
  reviewThinks: 'Lo que opina Claude',
  reviewPass: 'Fusiónalo así',
  reviewChange: 'Dile qué hacer',
  reviewChangeWords: '¿Qué debe hacer?',
  reviewNote: 'Solo tú puedes fusionar un cambio que el revisor no ha aprobado.',
  reviewNoteUnread: 'Nadie ha revisado este cambio: si lo fusionas, entra sin revisar.',
  reviewPassed: 'Lo has aprobado tú. Se fusiona en cuanto GitHub lo permita.',
  // On a task's card, while its change is open.
  reviewWaiting: 'Esperando la revisión.',
  reviewProblems: 'La revisión encontró fallos.',
  answeredGoesOn: 'Respondiste. Claude sigue con ella.',
  answeredWhen: (when: string) => `Respondiste ${when}.`,
  tell: 'Avisar a la sesión',
  tellAgain: 'Avisar a la sesión otra vez',
  telling: 'Avisando a la sesión…',
  notTold: 'Todavía no se ha avisado a la sesión.',
  told: {
    delivered: 'La sesión recibió el aviso, pero la tarea sigue parada.',
    login:
      'Tu permiso para hablar con las sesiones de Claude ha caducado. Abre la Terminal, ejecuta claude auth login y avisa a la sesión otra vez.',
    gone: 'La sesión ya terminó, así que no puede seguir con la tarea.',
    refused: 'Claude no entregó el aviso. Abre la sesión para ver por qué.',
    unknown: 'NaIA no sabe si el aviso llegó a la sesión.',
    no_cli: 'NaIA no encontró Claude Code en este Mac, así que no pudo avisar a la sesión.',
    no_session: 'NaIA no sabe qué sesión hizo la pregunta. Abre la tarea en GitHub.',
  },

  checkStates: { success: 'superada', pending: 'esperando', failure: 'fallida' },
  engines: { claude: 'Claude', codex: 'Codex' },
  levels: { light: 'Sencilla', standard: 'Normal', demanding: 'Delicada' },
  levelOf: (level: string) => `Nivel: ${level}`,
  partsDone: (done: number, total: number) => `Partes hechas: ${done} de ${total}`,

  shotsChanged: (count: number) =>
    count === 1 ? 'Ha cambiado 1 pantalla.' : `Han cambiado ${count} pantallas.`,
  shotsSame: (count: number) =>
    count === 1 ? 'Otra pantalla se ve igual.' : `Otras ${count} pantallas se ven igual.`,
  loadingShots: 'Cargando las capturas…',
  noShots: 'Este proyecto no ha enviado capturas de este cambio.',
  shotsNoDifference: 'Las capturas no muestran ninguna diferencia.',
  shotsProblem: 'No se han podido cargar las capturas.',
  seeScreen: (name: string, view: string) => `Ver antes y después: ${name}, ${view}`,
  moreScreens: (count: number) => `y ${count} más`,
  screens: 'Pantallas',
  screenStatus: { changed: 'Ha cambiado', added: 'Pantalla nueva', removed: 'Pantalla eliminada' },
  before: 'Antes',
  after: 'Después',
  beforeOf: (name: string, view: string) => `${name}, ${view}, antes`,
  afterOf: (name: string, view: string) => `${name}, ${view}, después`,
  compareHow: 'Cómo comparar',
  sideBySide: 'Una junto a otra',
  oneAtATime: 'De una en una',
  whichSide: 'Cuál mostrar',
  markChanges: 'Marcar lo que ha cambiado',
  marks: (count: number) => (count === 1 ? 'Ha cambiado 1 zona' : `Han cambiado ${count} zonas`),
  close: 'Cerrar',

  boardHeading: 'Tablero',
  states: {
    idea: 'Idea',
    ready: 'Lista',
    in_progress: 'En curso',
    checking: 'Comprobando',
    needs_you: 'Te necesita',
    done: 'Hecha',
  },
  projects: 'Proyectos',
  allProjects: 'Todos los proyectos',
  emptyColumn: 'Nada por aquí.',
  launch: 'Lanzar en Claude',
  launchedWhen: (when: string) => `Lanzada ${when}.`,
  launchUnknown: 'NaIA no sabe si llegó a empezar. Míralo en claude.ai/code.',
  openSession: 'Abrir la sesión',
  launchCodex: 'Lanzar en Codex',
  launchedCodexWhen: (when: string) => `Lanzada en Codex ${when}.`,
  launchCodexUnknown: 'NaIA no sabe si llegó a empezar. Míralo en chatgpt.com/codex.',
  issue: (number: number) => `Issue n.º ${number}`,
  pull: (number: number) => `Pull request n.º ${number}`,

  sessionsHeading: 'Sesiones',
  sessionsNote:
    'Las sesiones de Claude y las tareas de Codex que NaIA ha lanzado, la más reciente primero. Lo que hace cada una sale de GitHub.',
  noSessions: 'NaIA todavía no ha lanzado ninguna sesión.',
  sessionStatus: {
    working: 'Trabajando',
    finished: 'Terminada',
    needs_you: 'Te necesita',
    unknown: 'No se sabe',
  },
  sessionTask: (issue: number) => `Tarea n.º ${issue}`,
  noSessionPage: 'Sin enlace a la sesión.',
  engineName: { claude: 'Claude', codex: 'Codex' },
  codexNoPage: 'Síguela en su tarea.',

  projectProblem: (project: string) => `No se ha podido leer ${project}.`,
  truncated: (project: string) => `${project}: solo se muestran las tareas más recientes.`,
  projectsFileProblem: 'Tu lista de proyectos no se puede usar.',
  noProjectsHeading: 'Añade tu primer proyecto',
  noProjectsBody:
    'NaIA muestra los repositorios de este archivo. Créalo con una entrada por cada uno:',

  guideChapters: 'Capítulos',
  guideChapter: (number: number, total: number) => `Capítulo ${number} de ${total}`,
  guideOtherChapters: 'Otros capítulos',
  guidePrevious: 'Anterior',
  guideNext: 'Siguiente',
  guideLegend: 'Cómo leer la guía',
  guideYourTurn: 'Te toca a ti',
  guideStatus: {
    today: 'Funciona hoy',
    planned: 'Planeado, sin construir',
    limit: 'Un límite de hoy',
  },
  guideActors: { you: 'Tú', naia: 'NaIA', github: 'GitHub', claude: 'Claude' },
  guideSummary: 'En resumen',
  guideSources: 'De dónde sale esto',
  guideSourcesNote:
    'Lo que dice este capítulo se escribió a partir de estos archivos del repositorio de NaIA, y se puede comprobar con ellos.',
  guidePull: (number: number) => `Pull request n.º ${number}`,
  guide,
}
