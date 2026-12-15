// Everything the visor says, in English: the default language. es.ts says the same in Spanish and
// must have the same keys (its type is this object's, and text.test.ts compares them). Screens read
// the current language's object with useText() (useText.ts); the browser tests import this file.
//
// Write for the owner, who decides what gets built and how it looks: one short, plain sentence,
// no jargon. The technical detail (checks, branches) belongs under "Details", never in a headline.
//
// The guide ("How it works") is long, so its words have files of their own, guide.en.ts and
// guide.es.ts: `guide` below. They follow the same rule: the same shape in both languages.
import { guide } from './guide.en.ts'

export const en = {
  loading: 'Loading…',
  unavailable: 'NaIA is not answering. Check that it is still running on this Mac.',
  notFound: 'There is nothing at this address.',
  backHome: 'Back to what needs you',

  // The frame around every screen.
  navNeedsYou: 'Needs you',
  navBoard: 'Board',
  navSessions: 'Sessions',
  navGuide: 'How it works',
  language: 'Language',
  refresh: 'Refresh',
  readWhen: (when: string) => `Read from GitHub ${when}`,
  justNow: 'just now',

  // The notice that a newer NaIA is ready (the copy that stays running on this Mac).
  updateReady: 'A new version of NaIA is ready.',
  updateReadyAuto: 'A new version of NaIA is ready. It updates by itself within a few minutes.',
  updateNow: 'Update now',
  updateWhat: 'What changed',
  update: 'Update NaIA',
  updating: 'Updating NaIA. It comes back by itself in about a minute.',
  updateFailed: 'The update did not finish.',
  updateRetry: 'Try again',
  updateEnded: {
    cut_short: 'NaIA stopped in the middle.',
    went_back: 'NaIA went back to the version it had.',
    stuck:
      'NaIA could not go back to the version it had. If trying again fails, ask an agent to run make install.',
  },

  // Asking for a change in his own words.
  ask: 'Ask for a change',
  askHeading: 'What do you want built or changed?',
  askProject: 'Project',
  askWords: 'In your own words',
  askPlaceholder:
    'For example: show the week on the first screen, so I see what is planned without opening the board.',
  askNote:
    'Claude turns it into tasks and does them. What changes on screen waits for your approval.',
  askPlan: 'Show me the plan before any code',
  askSend: 'Send to Claude',
  askSending: 'Sending…',
  askSent: (issue: number) => `Sent. It is task #${issue} on the board.`,
  askNotStarted: (issue: number) =>
    `It is on the board as task #${issue}, but NaIA could not confirm that a session started.`,
  askLaunchLater: 'Its card on the board says what can be done.',
  askAnother: 'Ask for something else',
  askNoProject:
    'None of your projects can start Claude sessions yet. The README says how to give a project its routine.',

  // Needs you.
  needsYouHeading: (count: number) =>
    count === 1 ? '1 thing needs you.' : `${count} things need you.`,
  nothingNeedsYou: 'Nothing needs you right now.',
  // Nothing waits in what could be read, but not everything could: never say "nothing" then.
  couldNotCheck: 'Not everything could be checked.',
  movingAlone: (count: number) =>
    count === 1 ? '1 task is moving on its own.' : `${count} tasks are moving on their own.`,
  seeBoard: 'See the board',
  openOnGitHub: 'Open on GitHub',
  approve: 'Approve and merge',
  mergeAgain: 'Try to merge again',
  approveAsk: 'Merge this change?',
  approveYes: 'Yes, merge it',
  approveNo: 'Not yet',
  approved: 'Approved. GitHub is merging it.',
  details: 'Details',
  lastChange: (when: string) => `Last change ${when}`,
  workedBy: 'Agent',
  nobody: 'none',
  checksHeading: 'Checks',
  noChecks: 'No checks have run.',
  updatesHeading: (count: number) =>
    count === 1 ? '1 automatic update is waiting.' : `${count} automatic updates are waiting.`,
  updatesWhat: (count: number): string =>
    count === 1
      ? 'A bot opened it to keep the project up to date, and it has not been merged.'
      : 'A bot opened them to keep the project up to date, and they have not been merged.',
  updatesWhy: (count: number): string =>
    count === 1
      ? 'These usually merge by themselves. One that stays needs a look.'
      : 'They usually merge by themselves. The ones that stay need a look.',
  reasons: {
    design: {
      what: 'A visible change is ready and waits for your approval.',
      why: 'Nothing is merged until you have looked at it.',
    },
    unheard: {
      what: 'You answered, and the session has not gone on.',
      why: 'Your answer is on the task. The session may not know it yet.',
    },
    blocked: {
      what: 'The agent stopped and needs an answer from you.',
      why: 'The task will not move until you reply.',
    },
    stuck: {
      what: 'This change has been open for a while and nobody is moving it.',
      why: 'It may need a push, or to be closed.',
    },
    stalled: {
      what: 'Work on this task started, then went quiet.',
      why: 'The session may have ended without finishing.',
    },
    unmerged: {
      what: 'You approved this change, but GitHub did not merge it.',
      why: 'It stays approved. Try the merge again, or open it to see what stops it.',
    },
  },
  // A session parked its task and asks him something; he answers here.
  asks: 'Claude stopped and asks:',
  recommended: 'Recommended',
  // Not everything the session wrote shows on the card: he must not answer what he has not read.
  cutNote: 'Not everything Claude wrote fits here. Read it whole on GitHub before you answer.',
  questionMore: 'More from Claude',
  replyWords: 'Or answer in your own words',
  replyWordsOnly: 'Your answer',
  replySend: 'Send answer',
  replyNote: 'Your answer is written on the task, and Claude is told to read it.',
  // A plan: what a session intends to build, for him to approve or change before any code.
  proposes: 'Claude proposes a plan:',
  planSteps: 'Steps',
  planShows: 'What you will see',
  planDecisions: 'Decided for you',
  planRisks: 'Risks',
  planAnswer: 'Your decision',
  planApprove: 'Approve the plan',
  planChange: 'Change something',
  planApproveWords: 'Add something, if you like',
  planChangeWords: 'What should change?',
  planNote: 'No code is written until you approve.',
  // A review that was not settled: the reviewer still objects, or never answered.
  unsettled: 'The review of this change is not settled:',
  reviewFound: 'What the reviewer wrote',
  reviewSilent: 'The reviewer has not read this change yet.',
  reviewElsewhere: 'Read what the reviewer wrote on GitHub.',
  reviewThinks: 'What Claude thinks',
  reviewPass: 'Merge it as it is',
  reviewChange: 'Tell it what to do',
  reviewChangeWords: 'What should it do?',
  reviewNote: 'Only you can merge a change the reviewer did not pass.',
  reviewNoteUnread: 'Nobody has reviewed this change: if you merge it, it goes in unread.',
  reviewPassed: 'You passed it. It merges as soon as GitHub lets it.',
  // On a task's card, while its change is open.
  reviewWaiting: 'Waiting for the review.',
  reviewProblems: 'The review found problems.',
  answeredGoesOn: 'You answered. Claude goes on with it.',
  answeredWhen: (when: string) => `You answered ${when}.`,
  tell: 'Tell the session',
  tellAgain: 'Tell the session again',
  telling: 'Telling the session…',
  notTold: 'The session has not been told yet.',
  // What came of telling the session, when it is not working on the task again.
  told: {
    delivered: 'The session got the message, and the task is still stopped.',
    login:
      'Your permission to talk to Claude’s sessions has run out. Open Terminal, run claude auth login, and tell the session again.',
    gone: 'The session has ended, so it cannot go on with the task.',
    refused: 'Claude did not deliver the message. Open the session to see why.',
    unknown: 'NaIA cannot tell whether the session got the message.',
    no_cli: 'NaIA did not find Claude Code on this Mac, so it could not tell the session.',
    no_session: 'NaIA does not know which session asked. Open the task on GitHub.',
  },

  checkStates: { success: 'passed', pending: 'waiting', failure: 'failed' },
  engines: { claude: 'Claude', codex: 'Codex' },
  // How much model a task needs: the level its issue carries. It decides which routine starts it.
  levels: { light: 'Simple', standard: 'Standard', demanding: 'Delicate' },
  levelOf: (level: string) => `Level: ${level}`,
  // A request of his that a session split into parts: how far it is.
  partsDone: (done: number, total: number) => `Parts done: ${done} of ${total}`,

  // A change's screenshots, before and after.
  shotsChanged: (count: number) =>
    count === 1 ? '1 screen changed.' : `${count} screens changed.`,
  shotsSame: (count: number) =>
    count === 1 ? '1 other screen looks the same.' : `${count} other screens look the same.`,
  loadingShots: 'Loading the screenshots…',
  noShots: 'This project sent no screenshots of this change.',
  shotsNoDifference: 'The screenshots show no difference.',
  shotsProblem: 'The screenshots could not be loaded.',
  seeScreen: (name: string, view: string) => `See before and after: ${name}, ${view}`,
  moreScreens: (count: number) => `and ${count} more`,
  screens: 'Screens',
  screenStatus: { changed: 'Changed', added: 'New screen', removed: 'Removed screen' },
  before: 'Before',
  after: 'After',
  beforeOf: (name: string, view: string) => `${name}, ${view}, before`,
  afterOf: (name: string, view: string) => `${name}, ${view}, after`,
  compareHow: 'How to compare',
  sideBySide: 'Side by side',
  oneAtATime: 'One at a time',
  whichSide: 'Which one to show',
  markChanges: 'Mark what changed',
  marks: (count: number) => (count === 1 ? '1 area changed' : `${count} areas changed`),
  close: 'Close',

  // Board.
  boardHeading: 'Board',
  states: {
    idea: 'Idea',
    ready: 'Ready',
    in_progress: 'In progress',
    checking: 'Checking',
    needs_you: 'Needs you',
    done: 'Done',
  },
  projects: 'Projects',
  allProjects: 'All projects',
  emptyColumn: 'Nothing here.',
  launch: 'Launch in Claude',
  launchedWhen: (when: string) => `Launched ${when}.`,
  launchUnknown: 'NaIA cannot tell whether it started. Look at claude.ai/code.',
  openSession: 'Open the session',
  launchCodex: 'Launch in Codex',
  launchedCodexWhen: (when: string) => `Launched in Codex ${when}.`,
  launchCodexUnknown: 'NaIA cannot tell whether it started. Look at chatgpt.com/codex.',
  issue: (number: number) => `Issue #${number}`,
  pull: (number: number) => `Pull request #${number}`,

  // Sessions.
  sessionsHeading: 'Sessions',
  sessionsNote:
    'The Claude sessions and Codex tasks NaIA started, newest first. What each is doing comes from GitHub.',
  noSessions: 'NaIA has not started any session yet.',
  sessionStatus: {
    working: 'Working',
    finished: 'Finished',
    needs_you: 'Needs you',
    unknown: 'Unknown',
  },
  sessionTask: (issue: number) => `Task #${issue}`,
  noSessionPage: 'No link to the session.',
  engineName: { claude: 'Claude', codex: 'Codex' },
  codexNoPage: 'Follow it on its task.',

  // Notices.
  projectProblem: (project: string) => `${project} could not be read.`,
  truncated: (project: string) => `${project}: only the most recent tasks are shown.`,
  projectsFileProblem: 'Your list of projects cannot be used.',
  noProjectsHeading: 'Add your first project',
  noProjectsBody: 'NaIA shows the repositories listed in this file. Create it with one entry each:',

  // The guide: how NaIA works, a chapter at a time (src/guide/). Its chapters are `guide`.
  guideChapters: 'Chapters',
  guideChapter: (number: number, total: number) => `Chapter ${number} of ${total}`,
  guideOtherChapters: 'Other chapters',
  guidePrevious: 'Previous',
  guideNext: 'Next',
  guideLegend: 'How to read the guide',
  guideYourTurn: 'Your turn',
  guideStatus: {
    today: 'Works today',
    planned: 'Planned, not built',
    limit: 'A limit today',
  },
  guideActors: { you: 'You', naia: 'NaIA', github: 'GitHub', claude: 'Claude' },
  guideSummary: 'In short',
  guideSources: 'Where this comes from',
  guideSourcesNote:
    'What this chapter says was written from these files of NaIA’s repository, and can be checked against them.',
  guidePull: (number: number) => `Pull request ${number}`,
  guide,
}

/** The shape every language has: es.ts is checked against it. */
export type Text = typeof en
