// Everything the visor says, in Spanish. Same keys as en.ts, which explains how to write them.
import type { Text } from './en.ts'

export const es: Text = {
  loading: 'Cargando…',
  unavailable: 'NaIA no responde. Comprueba que sigue abierta en este Mac.',
  notFound: 'No hay nada en esta dirección.',
  backHome: 'Volver a lo que te necesita',

  navNeedsYou: 'Te necesita',
  navBoard: 'Tablero',
  language: 'Idioma',
  refresh: 'Actualizar',
  readWhen: (when: string) => `Leído de GitHub ${when}`,
  justNow: 'ahora mismo',

  needsYouHeading: (count: number) =>
    count === 1 ? '1 cosa te necesita.' : `${count} cosas te necesitan.`,
  nothingNeedsYou: 'Ahora mismo nada te necesita.',
  couldNotCheck: 'No se ha podido comprobar todo.',
  movingAlone: (count: number) =>
    count === 1 ? '1 tarea avanza sola.' : `${count} tareas avanzan solas.`,
  seeBoard: 'Ver el tablero',
  openOnGitHub: 'Abrir en GitHub',
  approve: 'Aprobar y fusionar',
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
  updatesWhat: 'Las abrió un robot para mantener el proyecto al día, y siguen sin fusionarse.',
  updatesWhy: 'Suelen fusionarse solas. Las que se quedan necesitan que alguien las mire.',
  reasons: {
    design: {
      what: 'Un cambio visible está listo y espera tu aprobación.',
      why: 'No se fusiona nada hasta que lo hayas visto.',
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
  },
  checkStates: { success: 'superada', pending: 'esperando', failure: 'fallida' },
  engines: { claude: 'Claude', codex: 'Codex' },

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
  issue: (number: number) => `Issue n.º ${number}`,
  pull: (number: number) => `Pull request n.º ${number}`,

  projectProblem: (project: string) => `No se ha podido leer ${project}.`,
  truncated: (project: string) => `${project}: solo se muestran las tareas más recientes.`,
  projectsFileProblem: 'Tu lista de proyectos no se puede usar.',
  noProjectsHeading: 'Añade tu primer proyecto',
  noProjectsBody:
    'NaIA muestra los repositorios de este archivo. Créalo con una entrada por cada uno:',
}
