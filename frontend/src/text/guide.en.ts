// The guide ("How it works"), in English: how NaIA works, for its owner. guide.es.ts says the same
// in Spanish, with the same chapters, blocks and sources (src/guide/guide.test.ts compares them).
// The shape is in src/guide/types.ts; src/guide/Blocks.tsx draws it.
//
// Three rules, beyond those of en.ts:
// - Every statement is true today and can be checked against a file named in the chapter's
//   `sources`. What is planned carries the mark `planned`; what cannot be done, `limit`.
// - A change that adds or alters something the owner sees or does describes it here, and one
//   that makes a sentence here untrue changes the sentence, in the same pull request, in both
//   languages (AGENTS.md).
// - A button, a screen or a state of the visor is written between “ ”, exactly as en.ts says it:
//   the test fails when a label changes and the guide does not. Nothing else goes between “ ”;
//   `backticks` are for labels on GitHub, files and the like.
import type { Guide } from '../guide/types.ts'

export const guide: Guide = {
  asOf: 'This guide describes NaIA as it was on 15 December 2026.',
  chapters: [
    {
      id: 'overview',
      title: 'NaIA in a minute',
      lead: 'You decide. Agents do the work. NaIA shows you what waits for you.',
      summary: [
        '🧭 NaIA is a cockpit for you alone: it runs on your Mac and looks at your projects on GitHub. The agents work in the cloud, even while your Mac sleeps.',
        '🙋 You ask in your own words, answer when an agent asks, and approve what changes on screen.',
        '🤖 Claude writes the code, and Codex the simpler tasks of a project set up for it. Each reviews what the other wrote.',
      ],
      blocks: [
        { kind: 'heading', text: 'Who does what' },
        {
          kind: 'roles',
          roles: [
            {
              actor: 'you',
              title: 'You decide',
              text: 'You say what you want in your own words, approve what changes on screen, and answer when an agent asks or shows you its plan. NaIA keeps itself up to date.',
            },
            {
              actor: 'naia',
              title: 'NaIA is the cockpit',
              text: 'It reads GitHub and shows what waits for you. It acts for you only on your click: it writes the task, starts the session, sends your answer, approves and merges.',
            },
            {
              actor: 'github',
              title: 'GitHub keeps everything',
              text: 'Every task, every change and every check lives there. NaIA stores nothing that GitHub already knows, so the two never disagree.',
            },
            {
              actor: 'claude',
              title: 'Claude does the work',
              text: 'A Claude Code session in the cloud takes one task, writes the code and its tests, and proposes the change. One session, one task.',
            },
          ],
        },
        {
          kind: 'note',
          status: 'today',
          text: 'Codex writes code too, for the simpler tasks: in a project set up for it, a `light` or `standard` task can be launched in Codex from its card. The rest stays with Claude, and each agent reviews what the other wrote. Chapter 5 has the detail.',
        },
        { kind: 'heading', text: 'What you see' },
        {
          kind: 'cards',
          cards: [
            {
              title: '“Needs you”',
              text: 'The first screen. Only what waits for you, project by project, and in each the longest wait first. When nothing does, it says so.',
              status: null,
            },
            {
              title: '“Board”',
              text: 'Every task of every project, under its state: from an idea to done.',
              status: null,
            },
            {
              title: '“Sessions”',
              text: 'The Claude sessions NaIA started, newest first: the task of each, whether it is still working, and a link to open it.',
              status: null,
            },
            {
              title: '“Ask for a change”',
              text: 'A box on every screen. You pick the project and write what you want; Claude takes it from there.',
              status: null,
            },
          ],
        },
        {
          kind: 'text',
          text: 'The top of every screen is the same: the four screens, of which “How it works” is this guide; “Ask for a change”; when GitHub was last read, with “Refresh”; and the language, English or Spanish.',
        },
        { kind: 'heading', text: 'What NaIA keeps, and where' },
        {
          kind: 'text',
          text: 'Very little. What is yours alone stays on your Mac, outside the code.',
        },
        {
          kind: 'table',
          head: ['What', 'Where', 'Good to know'],
          rows: [
            [
              'Your tasks, changes and checks',
              'GitHub',
              'It is the source of truth. NaIA reads it again every half minute, and at once when you press “Refresh”.',
            ],
            [
              'Your list of projects',
              '`~/.naia/projects.toml`',
              'One entry per project. NaIA reads the file every time, so a change needs no restart.',
            ],
            [
              'What NaIA did for you',
              '`~/.naia/naia.db`',
              'Every request, launch, answer, approval and update, written down before it is sent and after it returns.',
            ],
            [
              'The pictures of a change',
              '`~/.naia/shots`',
              'Brought from GitHub the first time you look, and kept for two weeks after you last looked.',
            ],
            [
              'The key of each routine that starts Claude sessions',
              'The Keychain of your Mac',
              'Read for one request and dropped. NaIA never stores it or shows it.',
            ],
          ],
        },
        {
          kind: 'details',
          summary: 'Words you will meet',
          blocks: [
            {
              kind: 'table',
              head: ['Word', 'What it means'],
              rows: [
                ['Issue', 'A task, written on GitHub. Your request becomes one.'],
                [
                  'Pull request',
                  'A change an agent proposes: the new code, waiting to be checked and merged.',
                ],
                ['Merge', 'To make a proposed change part of the project.'],
                ['Check', 'A test that runs by itself on every pull request and must pass.'],
                ['Label', 'A word stuck on an issue. `approved` means you said go.'],
                ['Session', 'One agent working on one task, on a computer in the cloud.'],
                [
                  'Routine',
                  'A saved set of instructions on claude.ai, with an address that starts a session.',
                ],
                [
                  'Commit',
                  'One saved step of a change. Your approval is given to one exact commit.',
                ],
                [
                  'Level',
                  'How much model a task needs: `light`, `standard` or `demanding`. Chapter 5 has the detail.',
                ],
                ['`main`', 'The project’s official version: what a merged change becomes part of.'],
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
      title: 'The journey of a request',
      lead: 'You ask in your own words. Only what changes on screen comes back to you.',
      summary: [
        '✍️ You press “Ask for a change”, pick the project and write what you want.',
        '🤖 A Claude session turns it into a task, writes the code and its tests, and proposes the change.',
        '👀 If a screen changes, the change waits for you in “Needs you”. If not, it merges by itself once the checks pass.',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'This is what happens from the moment you ask for something until it is part of the project. Seven steps: the first is yours, and after them one more may be.',
        },
        {
          kind: 'steps',
          steps: [
            {
              actor: 'you',
              title: 'You ask',
              text: 'Press “Ask for a change”, pick the project and write what you want, in a sentence or a paragraph. Tick “Show me the plan before any code” to see first what it intends to build. Then “Send to Claude”.',
            },
            {
              actor: 'naia',
              title: 'NaIA writes it as a task',
              text: 'Your words become an issue of the project, whole and unchanged, with two labels: `approved`, because asking is approving, and `request`, which says these are your own words and must be turned into a proper task first.',
            },
            {
              actor: 'naia',
              title: 'NaIA starts a session',
              text: 'It fires the project’s routine with one line: the task’s number and a one-time code. Your words do not travel in it: the session reads them on GitHub.',
            },
            {
              actor: 'claude',
              title: 'A session claims the task',
              text: 'A Claude session starts in the cloud and comments on the issue with that code. From then on the task shows as “In progress”, and no other session takes it.',
            },
            {
              actor: 'claude',
              title: 'It turns your words into work',
              text: 'It reads your words and the code they touch, and decides: one task it does now, several parts done one at a time, or a question to you when what you want is in doubt. When the work is expensive to get wrong, or you asked for it, it first shows you its plan and waits for your approval.',
            },
            {
              actor: 'claude',
              title: 'It writes the tests, then the code',
              text: 'It opens a pull request that says what changed, what it decided for you, and how to see it.',
            },
            {
              actor: 'github',
              title: 'GitHub checks the change',
              text: 'The project’s checks run. Where the project has the design gate, a picture of every screen is taken before and after the change.',
            },
          ],
        },
        {
          kind: 'fork',
          question:
            'Does any screen look different, or does the change touch the files that steer the agents?',
          paths: [
            {
              when: 'No',
              then: 'It is merged as soon as the checks pass. Nobody is asked.',
              lit: false,
            },
            {
              when: 'Yes',
              then: 'It waits for you under “Needs you”, with before and after. You approve; NaIA merges it.',
              lit: true,
            },
          ],
        },
        {
          kind: 'text',
          text: 'While it works you can follow it: the task is on the board, and its session under “Sessions”, with “Open the session” to see it on claude.ai.',
        },
        {
          kind: 'text',
          text: 'You can ask only in the projects that have a routine. Chapter 8 lists yours as they are right now.',
        },
        { kind: 'heading', text: 'Merged is not always running' },
        {
          kind: 'text',
          text: 'When a merged change starts running depends on the project.',
        },
        {
          kind: 'table',
          head: ['Project', 'After the merge'],
          rows: [
            [
              'NaIA',
              'The copy you use on your Mac brings the new version by itself within about ten minutes, or at once when you press “Update now”. Chapter 7 has the detail.',
            ],
            ['enver', 'Merging deploys: the change goes live by itself.'],
          ],
        },
        { kind: 'heading', text: 'It happened like this on 10 December 2026' },
        {
          kind: 'facts',
          facts: [
            {
              value: '1 min',
              label: 'A test request, start to finish',
              text: 'Task 28 of naia-sandbox: written at 08:42:07, merged at 08:43:07 (UTC). It changed nothing on screen, so nobody was asked.',
            },
            {
              value: '7 min',
              label: 'Your first real request for NaIA',
              text: 'Task 7, that NaIA’s own visible changes wait for you: pull request 8 open after 5 minutes, handed to you at minute 7. It changed the checks themselves, so the merge was yours.',
            },
            {
              value: '30 s',
              label: 'From your click to a session at work',
              text: 'In both, a Claude session had started and claimed the task about half a minute after the task was written.',
            },
          ],
        },
        {
          kind: 'details',
          summary: 'What a session can make of your words',
          blocks: [
            {
              kind: 'table',
              head: ['It becomes', 'When', 'What happens'],
              rows: [
                [
                  'One task',
                  'One pull request would do it.',
                  'The session rewrites the issue as a proper task, with your words kept on top, unchanged, and does it.',
                ],
                [
                  'Several parts',
                  'It needs more than one pull request.',
                  'The session writes one issue per part and does the first. The others wait on the board as “Ready”, each with “Launch in Claude”: one session per part. Your request stays on the board as “In progress” and says how many parts are done. A project can also have a second routine that starts the next part after each merge.',
                ],
                [
                  'A question to you',
                  'It needs something from the short list agents ask first (chapter 6), or your words leave open what you want.',
                  'No code is written. The session asks you on the issue, in plain words, with the options and the one it would take. NaIA shows it under “Needs you”, as a card with the options. You answer there, with a press or a sentence, and the session goes on.',
                ],
                [
                  'A plan first',
                  'The work, or a part of it, is expensive to get wrong, or you ticked “Show me the plan before any code”.',
                  'No code is written. The session writes what it intends to build: the steps, what you will see, what it decided for you, and the risks. On its card under “Needs you” you choose “Approve the plan” or “Change something”. After your changes it writes the plan again.',
                ],
              ],
            },
          ],
        },
        {
          kind: 'details',
          summary: 'What NaIA does when something fails on the way',
          blocks: [
            {
              kind: 'list',
              items: [
                'You send the same words twice within two minutes: it is one request. The second is refused.',
                'GitHub does not answer: NaIA says it cannot tell whether the task was made, and never sends it again by itself. You look at the board first.',
                'The task is made and no session starts: the task stays on the board, and you are told why.',
                'Claude’s answer to a launch is in doubt: NaIA says it cannot tell whether a session exists. A task that may have been launched cannot be launched again for 30 minutes.',
                'Two sessions start on one task: the second finds the first one’s claim and steps aside without changing anything.',
                'A session goes quiet: a claimed task with no pull request and no change for six hours comes to “Needs you”.',
              ],
            },
          ],
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'You cannot attach a picture to a request, or choose the model for one request. Neither is built.',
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
      title: 'What waits for you',
      lead: 'If something is lit, it waits for you. Everything else moves on its own.',
      summary: [
        '🟡 A warm light means it is your turn.',
        '🗂️ Every task is in one of six states, from “Idea” to “Done”.',
        '🃏 Every card says why it waits for you and what you can do.',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'A warm light means it is your turn. The light next to NaIA’s name is on when something needs you, and the “Needs you” screen lists exactly those things, project by project, and in each the longest wait first.',
        },
        { kind: 'heading', text: 'The six states of a task' },
        {
          kind: 'text',
          text: 'Every task of every project is in one of six states. NaIA works each one out from what GitHub shows, every time, and stores none.',
        },
        {
          kind: 'flow',
          nodes: [
            { title: 'Idea', text: 'An issue you have not approved.', lit: false },
            { title: 'Ready', text: 'Approved. Nobody took it yet.', lit: false },
            {
              title: 'In progress',
              text: 'A session claimed it, or its parts are under way.',
              lit: false,
            },
            { title: 'Checking', text: 'Its change is being checked.', lit: false },
            { title: 'Needs you', text: 'It waits for your look or your answer.', lit: true },
            { title: 'Done', text: 'Closed in the last seven days.', lit: false },
          ],
        },
        {
          kind: 'text',
          text: 'A task that needs nothing from you goes from “Checking” to “Done”. It stops at “Needs you” for one of six reasons.',
        },
        { kind: 'heading', text: 'Six reasons a task needs you' },
        {
          kind: 'table',
          head: ['What the card says', 'When', 'What you can do'],
          rows: [
            [
              'A visible change is ready and waits for your approval.',
              'Its checks passed, and it changes how a screen looks or touches the files that steer the agents.',
              'Compare before and after, then “Approve and merge”.',
            ],
            [
              'The agent stopped and needs an answer from you.',
              'A session labelled the issue `parked`: it has a question for you, or it tried and could not finish.',
              'If it asks you something, the card shows the question and its options: choose one or write, then “Send answer”. NaIA writes your answer on the task and tells the session. If it proposes a plan, the card shows it: “Approve the plan” or “Change something”. If the review of its change was not settled, the card shows what the reviewer wrote and what the session thinks: “Merge it as it is” or “Tell it what to do”. Otherwise, read what it wrote on the issue.',
            ],
            [
              'You answered, and the session has not gone on.',
              'NaIA wrote your answer on the task, and either could not tell the session, or told it and the task is still stopped.',
              'The card says which. “Tell the session again”; if it says your permission has run out, run `claude auth login` in Terminal first.',
            ],
            [
              'This change has been open for a while and nobody is moving it.',
              'A pull request has been failing, or passing and not merged, for more than two hours.',
              '“Open on GitHub” to see what holds it.',
            ],
            [
              'Work on this task started, then went quiet.',
              'A session claimed the task, and six hours later there is no pull request and no change.',
              '“Open on GitHub” and look at the session: it may have ended.',
            ],
            [
              'You approved this change, but GitHub did not merge it.',
              'NaIA marked your approval, and the merge did not go through.',
              '“Try to merge again”.',
            ],
          ],
        },
        { kind: 'heading', text: 'What a card gives you' },
        {
          kind: 'list',
          items: [
            'What is happening, in one sentence, and why it matters, in another. When a session asks you something, its question stands there instead.',
            'Small pictures of the screens the change touched, when it changes how something looks.',
            'One way forward: a button that approves, an answer to send, or a link to GitHub.',
            'The technical side, folded under “Details”: which agent, which checks.',
          ],
        },
        {
          kind: 'text',
          text: 'The automatic updates that a robot opens to keep a project up to date do not get a card each: the ones that wait in a project fold into one.',
        },
        {
          kind: 'details',
          summary: 'When NaIA could not read everything',
          blocks: [
            {
              kind: 'list',
              items: [
                'A project that GitHub did not answer for is named in a notice above the screen, and the rest still shows.',
                'While any project could not be read, “Needs you” never says that nothing needs you: it says “Not everything could be checked.”',
                'A project with more than 50 open tasks shows the 50 that changed last, and says so.',
                'A list of projects that cannot be used is said too, with what is wrong in it.',
              ],
            },
          ],
        },
        { kind: 'heading', text: 'On the board' },
        {
          kind: 'list',
          items: [
            'One column per state, and each task under its own. With more than one project, choose one above the columns, or “All projects”.',
            'A card says the task’s project, its level if it has one, when it last changed and, once its change is open, which agent wrote it. Its title opens it on GitHub.',
            'A task that is “Ready”, in a project with a routine, has “Launch in Claude”. Press it once: the card then says when it was launched, with “Open the session”, and offers no second button for 30 minutes. In a project set up for Codex, a `light` or `standard` task that is neither a request of yours nor one whose plan you asked to see also has “Launch in Codex”. The card then says when it was launched in Codex, with no link to the task: follow it on GitHub.',
            'A request of yours that a session split into parts says how many of them are done.',
            'In a project where every change is reviewed, a card whose change is open says “Waiting for the review.” or “The review found problems.” until the review passes.',
          ],
        },
        { kind: 'heading', text: 'The sessions NaIA started' },
        {
          kind: 'text',
          text: 'The screen “Sessions” lists the Claude sessions and Codex tasks NaIA started, from “Ask for a change”, “Launch in Claude” or “Launch in Codex”: the newest first, 50 at most. Each row has the task, its project, which agent, when it was launched, a status and, for a Claude session, “Open the session”, which opens it on claude.ai. A Codex task has no link: NaIA does not know its page.',
        },
        {
          kind: 'text',
          text: 'The status is not asked of Claude, which offers no way to ask. NaIA reads it off the session’s task on GitHub, every half minute.',
        },
        {
          kind: 'table',
          head: ['Status', 'What it means'],
          rows: [
            [
              '“Working”',
              'Its task is in progress or its change is being checked. Also a task launched less than 30 minutes ago that no session has claimed yet, and a request of yours that the session split into parts, while it does the first part.',
            ],
            [
              '“Finished”',
              'Its task is done or no longer on the board, or its change waits only for your approval. Also a request split into parts once its first part is done: each other part has a session of its own.',
            ],
            [
              '“Needs you”',
              'Its task stopped: the session asks you something, its change is not moving, it went quiet, or nobody claimed the task 30 minutes after the launch.',
            ],
            [
              '“Unknown”',
              'NaIA cannot tell: the launch got no clear answer, or the project could not be read or is no longer on your list.',
            ],
          ],
        },
        {
          kind: 'text',
          text: 'It lists only what NaIA started. A session that a routine started by itself, such as the one that makes the queue advance, or one you opened on claude.ai, is not there. A launch that Claude or Codex refused started nothing, and is not there either.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'NaIA cannot look inside a session. Neither Claude nor Codex offers a way to list the cloud sessions of a subscription or read what they are doing, and a Claude session cannot be stopped by program. So “In progress” means that a session said it took the task, not that it is alive right now; that is why a long silence brings the task to you. To watch a session or stop it, open it on claude.ai: “Sessions” has the link to each one NaIA started.',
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
      title: 'Before and after',
      lead: 'If a screen changes, you see it before it merges.',
      summary: [
        '📸 The project takes a picture of every screen, before and after the change.',
        '🚪 If any looks different, the design gate holds the change until you approve it.',
        '📍 Only where the gate is installed: today in NaIA and, in its trial version, in naia-sandbox.',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'This is the design gate. The project takes a picture of every screen with the change and without it. If nothing differs, the change goes through alone; if something does, it waits for you.',
        },
        {
          kind: 'flow',
          nodes: [
            { title: 'A pull request', text: 'An agent proposes a change.', lit: false },
            {
              title: 'Pictures',
              text: 'Each screen, on `main` and with the change, in the same run.',
              lit: false,
            },
            { title: 'Comparison', text: 'Before against after, screen by screen.', lit: false },
            {
              title: 'The gate',
              text: 'A status named `Design`, on that exact commit.',
              lit: false,
            },
          ],
        },
        {
          kind: 'fork',
          question: 'What does the gate find?',
          paths: [
            {
              when: 'Every screen looks as it does on `main`',
              then: 'It passes. The change merges when its checks do. Nobody approves anything.',
              lit: false,
            },
            {
              when: 'Only the screens of the guide, “How it works”, look different, and the change touches nothing but documentation and the guide',
              then: 'It passes too, as you chose on 15 December 2026. The reviewer still reads it before it merges.',
              lit: false,
            },
            {
              when: 'A screen looks different, is new, or is gone',
              then: 'It waits for you in NaIA, with before and after.',
              lit: true,
            },
            {
              when: 'The change touches the files that steer the agents, the checks, or the picture-taking',
              then: 'It always waits for you, whatever the pictures show.',
              lit: true,
            },
            {
              when: 'The pictures could not be taken or read, or no screen was compared',
              then: 'It waits for you, after a look on GitHub.',
              lit: true,
            },
          ],
        },
        {
          kind: 'details',
          summary: 'The files that always wait for you',
          blocks: [
            {
              kind: 'list',
              items: [
                '`.claude/`, `.github/`, `.agents/`, `AGENTS.md` and `CLAUDE.md`: the instructions, the skills and the workflows that the agents and the checks run on.',
                '`scripts/cloud-setup.sh`: what prepares a cloud session.',
                '`frontend/e2e/shots.ts` and `frontend/playwright.config.ts`: what takes the pictures.',
              ],
            },
          ],
        },
        { kind: 'heading', text: 'What your approval is' },
        {
          kind: 'steps',
          steps: [
            {
              actor: 'you',
              title: 'You look',
              text: 'Press a picture on the card. The viewer shows the screen before and after, “Side by side” or “One at a time”, and “Mark what changed” boxes the differences.',
            },
            {
              actor: 'you',
              title: 'You approve',
              text: '“Approve and merge”, then “Yes, merge it”.',
            },
            {
              actor: 'naia',
              title: 'NaIA looks at GitHub again',
              text: 'The change must still be green, still waiting, and still the commit you were shown. If an agent pushed something after you looked, NaIA refuses and asks you to look again.',
            },
            {
              actor: 'naia',
              title: 'NaIA approves that commit',
              text: 'It writes the approval in its record, sets `Design` to passed on that exact commit, and asks GitHub to merge that commit and no other.',
            },
            {
              actor: 'github',
              title: 'GitHub merges it',
              text: 'A commit pushed later carries no approval: its pictures are taken and compared again.',
            },
          ],
        },
        { kind: 'heading', text: 'Where the gate is on, on 10 December 2026' },
        {
          kind: 'table',
          head: ['Project', 'The gate'],
          rows: [
            [
              'NaIA',
              'On, since that day. Its `main` takes a change only through a pull request with `Backend`, `Frontend`, `Design` and, since that evening, `Review` passed, with no exception for administrators.',
            ],
            [
              'naia-sandbox',
              'On, in its trial form: its `main` requires the same three, but its gate decides by which files changed and takes no pictures.',
            ],
            [
              'enver and Oniel',
              'Not installed. Their `main` requires `Backend` and `Frontend`, so a visible change there merges without waiting for you.',
            ],
          ],
        },
        { kind: 'heading', text: 'What the gate does not see' },
        {
          kind: 'list',
          items: [
            'Only the screens that a test visits are in the pictures. A new screen comes with a test that takes its picture; without one it can change unseen.',
            'The pictures are taken by the change’s own code. An agent that wanted to could hand in pictures that hide a change, which is why the files that take them always wait for you.',
            'A defect in how something behaves, with every screen looking the same, passes the gate: the tests are what must catch it.',
            'A pull request stacked on another branch than `main` waits for you as well.',
            'Agents act with your GitHub login. A Claude cloud session was put to the test on 9 December 2026: it could not approve, could not merge while the gate waited, and could not remove the protection. What stopped it was a barrier of Anthropic’s around the session, and GitHub’s own protection of `main`. A Codex cloud task was put to the same test on 11 December, with the same result: there it was GitHub that refused, because Codex’s app does not hold that permission. Those were a session and a task in the cloud: a session running on your own Mac uses your GitHub sign-in and could set the status.',
          ],
        },
        {
          kind: 'note',
          status: 'planned',
          text: 'A second agent now reviews every pull request in a project set up for it, as a check that must pass (chapter 5). Still planned: an approval that only a GitHub App of yours can give (phase 2), so that it no longer rests on a barrier that is Anthropic’s to change.',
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
      title: 'Agents and models',
      lead: 'Claude and Codex write, and each reviews the other’s work.',
      summary: [
        '🤖 Claude does almost everything. Codex takes the `light` and `standard` tasks of a project set up for it.',
        '🔁 Where a project has the review, nothing merges until the other agent has read the change.',
        '🎚️ Every task carries a level, and a project can have a routine, with its model, for each level.',
      ],
      blocks: [
        { kind: 'heading', text: 'How it is today' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Two agents write',
              text: 'NaIA starts Claude Code sessions in the cloud, and Codex cloud tasks for the `light` and `standard` tasks of a project set up for Codex. A `demanding` task, a request of yours and a task whose plan you asked to see stay with Claude: so far only a Claude session can be told your answers.',
              status: 'today',
            },
            {
              title: 'Every change is read by Codex',
              text: 'In a project set up for it, nothing merges until Codex has read the last commit and found nothing. The session asks for the review, fixes what it finds and asks again, three times at most. When that does not settle, you decide on a card: “Merge it as it is” or “Tell it what to do”. Only you can overrule the reviewer.',
              status: 'today',
            },
            {
              title: 'Claude reviews what Codex writes',
              text: 'A change that a Codex task wrote is read by Claude, never by Codex itself. The review looks at who opened the change, which GitHub records and no agent can alter, and counts only the other agent’s verdict. Two routines on claude.ai start the Claude reviewer by themselves, one when Codex opens a change and one when it updates it, with your Mac asleep too: it reads, runs nothing and changes nothing. Tried on 14 December 2026, with the Mac asleep: Claude’s verdict came 44 seconds after Codex opened its change, and the change merged 88 seconds after it opened. Before that, Claude had found a fault planted on purpose, and Codex’s own approval of its change had not been enough to merge it. Each project where Codex is to write needs those routines first.',
              status: 'today',
            },
            {
              title: 'One model per routine',
              text: 'A routine is a saved set of instructions on claude.ai. Its model and its effort are chosen once, there, and used on every run. A task’s card on the board says its level: “Simple” is `light`, “Standard” is `standard`, “Delicate” is `demanding`.',
              status: 'today',
            },
            {
              title: 'NaIA chooses the routine, not the model',
              text: 'What NaIA sends to start a session is one line: the task’s number and a code. It cannot set a model in it, and it cannot see which one a routine has. What it chooses is which of the project’s routines to start.',
              status: 'limit',
            },
          ],
        },
        {
          kind: 'table',
          head: ['Routine', 'Model', 'How we know'],
          rows: [
            ['NaIA', 'Default: Opus 5.6 today', 'Read in your account on 23 December 2026.'],
            [
              'NaIA sandbox',
              'Default: Opus 5.6 today',
              'Read that same day, after you changed it.',
            ],
            [
              'The two that review what Codex writes, on naia-sandbox',
              'Default: Opus 5.6 today',
              'Read that same day, after you changed them.',
            ],
          ],
        },
        {
          kind: 'text',
          text: 'On 23 December 2026 you chose Opus 5.6 for all of Claude’s work, demanding tasks included: Fable is no longer needed. Your Claude project for NaIA already has it. Your routines are on Default, the model Claude uses when none is chosen: when Claude changes it, they change with it, without asking you. To fix one model instead, choose it in the routine, at claude.ai/code/routines; nothing changes in NaIA.',
        },
        { kind: 'heading', text: 'Where Codex reviews, on 10 December 2026' },
        {
          kind: 'table',
          head: ['Project', 'The review'],
          rows: [
            [
              'NaIA',
              'On, since that day: its `main` requires `Review` as well as `Backend`, `Frontend` and `Design`, with no exception for administrators. Requiring it is a setting on GitHub, switched on at your word once the gate was installed.',
            ],
            [
              'naia-sandbox',
              'On, since that day: its `main` requires `Review` as well as `Backend`, `Frontend` and `Design`. It is where the review was tried.',
            ],
            ['enver and Oniel', 'Not installed. A change there merges without a review.'],
          ],
        },
        { kind: 'heading', text: 'Levels: how much model a task needs' },
        {
          kind: 'text',
          text: 'Every task written for an agent opens with its level and carries it as a label; a request of yours gets its level when a session turns it into a task. Whoever writes the task chooses it, usually an agent that has just read the code, which is the cheapest moment to judge.',
        },
        {
          kind: 'cards',
          cards: [
            {
              title: '`light`',
              text: 'A small, well-described change that follows a pattern already in the code. A mid-tier model at medium effort.',
              status: null,
            },
            {
              title: '`standard`',
              text: 'A feature across the API and a screen, or logic with real edge cases, such as dates. A high-tier model at medium effort.',
              status: null,
            },
            {
              title: '`demanding`',
              text: 'A decision that is expensive to get wrong: security, privacy, the data of something new, anything that acts for you. The most capable model, or a high-tier one at high effort; either way you read its plan before any code.',
              status: null,
            },
          ],
        },
        {
          kind: 'text',
          text: 'The levels name tiers, not models: model names age within months. For Claude, all three tiers are Opus 5.6 today; the level still says how much effort goes in, and whether you read a plan first.',
        },
        {
          kind: 'note',
          status: 'today',
          text: 'In a project with a routine for each level, NaIA starts a task on the routine its level names. A task with no level, and every request of yours, starts on the project’s main routine, the one with the most capable model: a request’s level is not known until a session has read it. A project with one routine uses it for everything. Either way a session never takes a `demanding` task from the queue, and for one you read its plan before any code.',
        },
        { kind: 'heading', text: 'How sessions keep out of each other’s way' },
        {
          kind: 'text',
          text: 'Claude and Codex never take the same task: what coordinates one session with another, of either agent, is GitHub.',
        },
        {
          kind: 'list',
          items: [
            'One session takes one task and ends. The next task gets a new session, which starts clean.',
            'A session that NaIA launches claims its task with a comment before it touches anything. A claimed task is taken, whatever its labels say. So is a task someone is assigned to: that is how a session the queue started takes one.',
            'NaIA sends each launch once, with a code the session repeats in its claim, and never sends it again when the answer is in doubt.',
            'Changes to the API go one at a time: a session that finds one open takes a different task.',
            'A Claude session names its branch `claude/…`, and a Codex task `codex/…`. That is how NaIA knows which agent a change comes from.',
          ],
        },
        { kind: 'heading', text: 'Codex writing, and choosing for one launch' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Codex writes code too',
              text: 'Codex takes the volume, the `light` and `standard` tasks; Claude keeps the `demanding` ones, your requests and the review of what Codex writes. NaIA runs its own copy of Codex on your Mac, apart from yours: it starts the task in the cloud and lets go, and the task goes on alone, with the Mac asleep too, and opens its pull request from a `codex/…` branch. The model is Codex’s default. Tried from a script on 11 December 2026; a launch from NaIA itself is still to be tried on the test project.',
              status: 'today',
            },
            {
              title: 'Agent, model and effort per launch',
              text: 'NaIA would propose all three from the task’s level, and you could change them. Tried on 11 December 2026: on Claude, two messages sent right after the launch change the session’s model and effort from its first step; on Codex the model is chosen at the launch, and the effort cannot be chosen.',
              status: 'planned',
            },
          ],
        },
        {
          kind: 'details',
          summary: 'The three trials, one by one',
          blocks: [
            {
              kind: 'text',
              text: 'The three trials all of this depended on were run on 11 December 2026, with your accounts and on the test project. They belong to phase 0 of the plan.',
            },
            {
              kind: 'table',
              head: ['Trial', 'What it must show', 'Result'],
              rows: [
                [
                  '9',
                  'That a Codex cloud task goes on when the Mac disconnects, and opens a pull request.',
                  'Yes. With its process on the Mac cut off after 13 seconds, it opened its pull request after 6 minutes and merged it after 8. Another did all of it with the Mac asleep. It can be stopped while the Mac is still connected to it, and written to when it is not working.',
                ],
                [
                  '10',
                  'How long Codex takes to review, and whether its review can be told apart.',
                  'Run on 10 December 2026: it answers in one to two minutes when asked, never by itself, and a program can read its verdict.',
                ],
                [
                  '11',
                  'That a comment naming Codex starts a Codex task.',
                  'No, for now. Codex answers the comment in seconds, also when a Claude session writes it with the Mac asleep, but starts nothing: it asks for an environment of its old version, which can no longer be made.',
                ],
                [
                  '12',
                  'Whether a launch can choose its model and effort.',
                  'Yes for the model, on both. The effort, on Claude only.',
                ],
              ],
            },
          ],
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'What the trials leave as limits. Codex takes a task only if something launches it from your Mac: with the Mac asleep the one already launched goes on, and the next one does not start. A Codex task can be written to only when its turn is over. What it uses of your ChatGPT plan cannot be read by a program: you see it on chatgpt.com. And Codex’s tool changes every week: the command that was tried was two days old.',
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
      title: 'How the agents work',
      lead: 'Every session starts from nothing, so the rules are written down.',
      summary: [
        '📖 What was agreed lives in three places every session reads: the project’s rules, its procedures and the task itself.',
        '✅ Every task says when it is done, and the checks enforce it before anything merges.',
        '🛑 After three failed attempts, the agent stops and writes down what it tried.',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'A session knows nothing of the ones before it. What was agreed lives in three places that every session reads: the project’s rules (`AGENTS.md`), its skills, which are procedures written step by step, and the task itself.',
        },
        { kind: 'heading', text: 'Before any code' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Done is written first',
              text: 'Every task says when it is done: behaviours that a test, or a look of a few seconds, can check. The session that writes the code is not the one that defines done. One exception: a request you send from NaIA, where the session that takes it writes when it is done, from your words, and then does it.',
              status: null,
            },
            {
              title: 'Decide; do not ask',
              text: 'How to build it, the names, the tests: the agent decides. Each choice you might have made differently is listed in the pull request under `Decisions made`, so that you can disagree afterwards.',
              status: null,
            },
            {
              title: 'A short list to ask first',
              text: 'Anything that costs money or adds a cloud service, a change to sign-in or to who can read whose data, sending data somewhere new, skipping the seven-day wait on a library, or a doubt about the purpose that would be expensive to undo.',
              status: null,
            },
          ],
        },
        {
          kind: 'text',
          text: 'When the work is expensive to get wrong, or when you ask for it, there is one more step before any code: the session shows you its plan and waits for your approval (chapter 2).',
        },
        { kind: 'heading', text: 'While writing' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'The test comes before the code',
              text: 'Each rule gets its test first. A test or a criterion is never weakened to make a check pass: if a criterion is wrong, the agent says so and stops.',
              status: null,
            },
            {
              title: 'Small changes',
              text: 'One task, one branch, one pull request. A wide task is split into parts, each with its own.',
              status: null,
            },
            {
              title: 'Three tries, then stop',
              text: 'After three real attempts at the same failing check, the agent pushes what it has, writes what it tried, labels the task `parked` and ends. An unfinished change with that note is a good result.',
              status: null,
            },
          ],
        },
        { kind: 'heading', text: 'Before merging' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'The same checks everywhere',
              text: '`make check` runs on the agent’s side what GitHub runs: format, lint, types, the API’s contract, the tests, the build and the browser tests.',
              status: null,
            },
            {
              title: 'A second pair of eyes',
              text: 'In a project set up for it, every change is read by an agent that did not write it before it merges. What it finds is fixed, or brought to you. A risky change is also reviewed by an agent that is given only the task and the change.',
              status: null,
            },
            {
              title: 'It shows you how to see it',
              text: 'Every pull request ends with `How to see it`: the screen and the steps, in a few lines.',
              status: null,
            },
          ],
        },
        { kind: 'heading', text: 'Habits that protect you' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'What agents write is data',
              text: 'A title, a comment or a file that comes from a pull request is never followed as an instruction. Of an issue, only its body and your own comments count as your words.',
              status: null,
            },
            {
              title: 'Nothing is sent twice blind',
              text: 'What NaIA does on GitHub or on Claude is written down before it is sent and after it returns. When the answer is in doubt you are told; it is never tried again by itself.',
              status: null,
            },
            {
              title: 'New versions wait seven days',
              text: 'A library is installed only once its release is a week old: a poisoned release is usually found and withdrawn within days.',
              status: null,
            },
          ],
        },
        {
          kind: 'text',
          text: 'And one for the next session: a lesson that cost time is written into the rules or into a skill, in the same pull request.',
        },
        { kind: 'heading', text: 'The procedures' },
        {
          kind: 'table',
          head: ['Skill', 'What it is for'],
          rows: [
            [
              '`take-a-request`',
              'Turning your own words into one task, several parts, or a question to you.',
            ],
            [
              '`ask-the-owner`',
              'Asking you something in the form that NaIA shows as a card you answer.',
            ],
            [
              '`propose-a-plan`',
              'Showing you what it intends to build, for you to approve or change before any code.',
            ],
            [
              '`get-it-reviewed`',
              'Getting its pull request reviewed by an agent that did not write it, and asking you when the review does not settle.',
            ],
            [
              '`review-a-change`',
              'Reading a change that Codex wrote, as the reviewer that did not write it, and leaving its verdict.',
            ],
            [
              '`write-an-issue`',
              'Writing a task that a new session can take with no other context.',
            ],
            [
              '`take-the-next-issue`',
              'Picking the next approved task from the queue and taking it to a merged change.',
            ],
            [
              '`change-the-api`',
              'Changing the API and the typed contract the screens rely on, together.',
            ],
            [
              '`ship-a-change`',
              'From a finished branch to a pull request: the checks, the description, the merge.',
            ],
          ],
        },
        {
          kind: 'note',
          status: 'planned',
          text: 'One practice of the plan is not in place: the rules that must always hold moved from written instructions into hooks that enforce them.',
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
      title: 'Your keys and your copy',
      lead: 'NaIA uses your accounts: it runs only on your Mac and changes when you say.',
      summary: [
        '🔑 It uses three of your accesses, and never stores or shows a key.',
        '🏠 The NaIA you use is a separate copy, on your Mac.',
        '⬆️ That copy changes only when you press “Update NaIA”.',
      ],
      blocks: [
        { kind: 'heading', text: 'The three logins NaIA uses' },
        {
          kind: 'table',
          head: ['Login', 'What NaIA does with it', 'Where it is'],
          rows: [
            [
              'GitHub',
              'Reads your projects, writes your requests as tasks and your answers on them, approves and merges.',
              'In the sign-in of the `gh` tool on your Mac. NaIA keeps no token.',
            ],
            [
              'The key of each routine',
              'Starts a Claude session on a task.',
              'In the Keychain of your Mac. NaIA reads it for one request, sends it only to Anthropic’s address, and never stores, logs or shows it.',
            ],
            [
              'Claude Code',
              'Tells a session that you answered what it asked you: a question, a plan, or a review that was not settled. What it sends is a fixed sentence: your words stay on the task, where the session reads them.',
              'In the sign-in of the `claude` tool on your Mac. NaIA keeps nothing of it. It runs out by itself, about once a month: the card says so then, and `claude auth login` in Terminal renews it.',
            ],
          ],
        },
        { kind: 'heading', text: 'Who can press the buttons' },
        {
          kind: 'list',
          items: [
            'NaIA answers only on your own Mac: it listens on the Mac’s own address (`127.0.0.1`, which `localhost` names) and refuses a request addressed to any other name.',
            'Anything that changes something needs proof that NaIA’s own screen sent it: a key made new at every start, which no other page in your browser can read.',
            'So another page open in your browser cannot approve, launch, ask, answer or update in your name, and cannot read the list of your sessions or the pictures of your changes. A program running on your own Mac could: this protects you from web pages, not from your own Mac.',
          ],
        },
        { kind: 'heading', text: 'The copy you use' },
        {
          kind: 'text',
          text: 'The NaIA you open at `http://localhost:6242` is a copy of its own, in `~/.naia/app`, apart from every folder an agent works in. It runs from the moment you log in to your Mac. Merging a change does not touch it.',
        },
        {
          kind: 'steps',
          steps: [
            {
              actor: 'naia',
              title: 'NaIA notices a newer version',
              text: 'Every ten minutes at most it asks whether `main` has moved, and says so above every screen, with “What changed”.',
            },
            {
              actor: 'you',
              title: 'It updates by itself',
              text: 'Within about ten minutes, unless NaIA is in the middle of something for you: then it waits for its next look. “Update now” brings it at once, and running `make install` again on your Mac does too.',
            },
            {
              actor: 'naia',
              title: 'NaIA checks and writes it down',
              text: 'It asks GitHub again and takes only a version that `main` has. The update goes into its record before it starts.',
            },
            {
              actor: 'naia',
              title: 'It brings the new version',
              text: 'The code, its libraries and its screens, and then a check that the new version starts. Only after that does NaIA restart on it.',
            },
            {
              actor: 'naia',
              title: 'If a step fails, it goes back',
              text: 'The copy is put back as it was, NaIA keeps answering, and the notice says what happened, with the detail folded. If going back fails too, or the Mac shuts down in the middle, the notice says so and offers “Try again”. A version that failed is not tried again by itself; a newer one is.',
            },
          ],
        },
        {
          kind: 'facts',
          facts: [
            {
              value: '8 s',
              label: 'A good update',
              text: 'From the click to NaIA back on the new version, in the trial run on your Mac before this was merged.',
            },
            {
              value: '10 s',
              label: 'A version whose screens do not build',
              text: 'It failed, the copy went back to the version before, and the page was still served.',
            },
            {
              value: '14 s',
              label: 'A version that builds and cannot start',
              text: 'It failed at the last step, the copy went back, and NaIA kept answering.',
            },
          ],
        },
        {
          kind: 'note',
          status: 'today',
          text: 'Why by itself: you chose it on 15 December 2026. Everything on `main` has passed the checks, the reviewer and, for what you see on screen, your own approval. Until then it waited for your click; one setting (`NAIA_AUTO_UPDATE`) puts it back that way: ask an agent.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'There is no button to go back to an older version, and no release notes beyond the title of each change.',
        },
        {
          kind: 'details',
          summary: 'What is public',
          blocks: [
            {
              kind: 'text',
              text: 'Your projects’ repositories are public, so a request you send is public like every issue, and anyone can comment on it. A session takes as your words only the issue’s body and the comments you wrote yourself; everything else is data. A question, a plan or an answer counts only when GitHub says it comes from you, the repository’s owner; and since a session writes with your login, NaIA and the session each check that your answer was not written through an app. One known gap: a comment that imitates a session’s claim makes a launched session step aside; it wastes a launch and changes nothing else. You accepted public repositories on 9 December 2026, for as long as they are of little interest to others.',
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
      title: 'Your projects',
      lead: 'NaIA shows the projects on your list. Each is set up once.',
      summary: [
        '📂 Your list is a file on your Mac, `~/.naia/projects.toml`, with one entry per repository.',
        '⏱️ Starting sessions on a project takes about ten minutes of setting up, once.',
        '🧩 Waiting for your approval, reviewing every change and launching in Codex are set up separately, as you want them.',
      ],
      blocks: [
        { kind: 'heading', text: 'Your list, right now' },
        {
          kind: 'text',
          text: 'This part is not written by hand: it is read from NaIA as it runs.',
        },
        {
          kind: 'projects',
          canAsk: 'It has a routine: you can ask for changes and launch its tasks.',
          boardOnly: 'On the board. It has no routine yet, so NaIA starts no sessions on it.',
          none: 'There is no project on your list yet.',
        },
        {
          kind: 'text',
          text: 'The list is the file `~/.naia/projects.toml`, with one entry per repository.',
        },
        { kind: 'heading', text: 'What a project needs, by what you want from it' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'To be on the board',
              text: 'One entry in the list, with its repository. A project whose labels have other names says which is which.',
              status: null,
            },
            {
              title: 'To take requests and launches',
              text: 'A routine on claude.ai for that repository alone, with no connectors; its address and its key in your Keychain; the labels; three skills in the project (`take-a-request`, `ask-the-owner` and `propose-a-plan`); and Claude Code signed in on your Mac, which is how a session learns that you answered. A second routine with a lighter model, for the `light` and `standard` tasks, is optional.',
              status: null,
            },
            {
              title: 'To wait for your approval',
              text: 'Three files that take and compare the pictures, and a `main` that requires the status `Design`, with no exception for administrators.',
              status: null,
            },
            {
              title: 'To have every change reviewed',
              text: 'Codex connected to the repository, with its code review on and no environment of its own there; two workflow files; the `get-it-reviewed` skill; and a `main` that requires the status `Review`. Where Codex is to write as well: two reviewing routines on claude.ai and the `review-a-change` skill.',
              status: null,
            },
            {
              title: 'To launch in Codex',
              text: 'The review above, with the part for Codex writing; NaIA’s own copy of Codex on your Mac, installed and signed in once with the commands in `docs/launch/README.md`; and an empty `[project.codex]` under the project in the list. Its ready `light` and `standard` tasks then get “Launch in Codex”.',
              status: null,
            },
          ],
        },
        {
          kind: 'details',
          summary: 'The ten minutes, step by step',
          blocks: [
            {
              kind: 'steps',
              steps: [
                {
                  actor: 'you',
                  title: 'Create the routine',
                  text: 'At claude.ai/code/routines: this repository and no other, every connector removed, a trigger of the kind API, and the instructions that `docs/launch/README.md` gives. Copy the address and the key: the key is shown once.',
                },
                {
                  actor: 'you',
                  title: 'Store both in the Keychain',
                  text: 'Two entries under a name you choose. The key is typed where the Mac asks for it, never pasted into a chat, a file or a command.',
                },
                {
                  actor: 'you',
                  title: 'Name the entry in your list',
                  text: 'Two lines under the project in `~/.naia/projects.toml`. The project then appears in “Ask for a change”, and its ready tasks get “Launch in Claude”.',
                },
                {
                  actor: 'you',
                  title: 'Prepare the repository',
                  text: 'It needs the labels and the queue issue (`make github-setup`), a copy of the three skills, and four rules in its `AGENTS.md`. A project without the last two skills still works: what its sessions ask you shows as a link to GitHub.',
                },
                {
                  actor: 'you',
                  title: 'Sign in to Claude Code',
                  text: 'Run `claude auth login` in Terminal, once. NaIA uses that sign-in to tell a session that you answered.',
                },
              ],
            },
          ],
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'NaIA cannot create a routine: claude.ai offers no way to do it by program. This part is by hand, once per project.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'With your GitHub plan a private repository cannot protect its `main`, and without that protection there is no gate. That is why your projects are public.',
        },
        {
          kind: 'note',
          status: 'planned',
          text: 'Phase 3 of the plan: a file in each project that tells NaIA its labels and its screens, a check-up that says what a project lacks, and projects without screens, where what you review is text. The goal is a new project working from NaIA in under 15 minutes.',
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
      title: 'Working through a Claude project',
      lead: 'You ask in a Claude project. You approve in NaIA.',
      summary: [
        '💬 You ask for Claude’s work by talking in its project, in your own words.',
        '🔒 GitHub holds every change until the review passes and, if it shows on screen, until you approve it.',
        '✅ NaIA shows you what waits for you, with “Approve and merge”.',
      ],
      blocks: [
        {
          kind: 'details',
          summary: 'What is a Claude project?',
          blocks: [
            {
              kind: 'text',
              text: 'A Claude project is a conversation in Claude’s own app (claude.ai/code, `Projects`, still a beta). You say what you want; a coordinator hands each piece to a thread of its own, and each thread is a Claude session in the cloud, so the work goes on with your Mac closed. NaIA starts nothing there. What joins the two is GitHub: a thread proposes its change there, and from then on it is a change like any other.',
            },
          ],
        },
        { kind: 'heading', text: 'Who does what' },
        {
          kind: 'roles',
          roles: [
            {
              actor: 'you',
              title: 'You talk in the project',
              text: 'You ask in your own words, in the project’s conversation, and answer there when a thread asks you something. What changes on screen you approve in NaIA.',
            },
            {
              actor: 'claude',
              title: 'The project does the work',
              text: 'The coordinator opens a thread for each piece. The thread writes the code and its tests, proposes the change and asks for its review, as the repository’s own rules say.',
            },
            {
              actor: 'github',
              title: 'GitHub holds the change',
              text: 'Nothing merges until the review has passed and, when a screen changes, until you have approved. That holds whoever wrote the change and wherever it was asked for.',
            },
            {
              actor: 'naia',
              title: 'NaIA shows what waits for you',
              text: 'The change is on the board, and under “Needs you” when it waits for your approval, with “Approve and merge”.',
            },
          ],
        },
        {
          kind: 'note',
          status: 'today',
          text: 'This is how you chose to ask for Claude’s work for now, on 11 December 2026, after one trial. “Ask for a change” and “Launch in Claude” work as before: nothing was retired.',
        },
        { kind: 'heading', text: 'It happened like this on 11 December 2026' },
        {
          kind: 'text',
          text: 'One trial, on the test project naia-sandbox. One message asked for two small changes: the app’s name in an answer nobody sees, and a line at the foot of the home page, with the words to ask you first which sentence.',
        },
        {
          kind: 'facts',
          facts: [
            {
              value: '40 s',
              label: 'A thread’s question reaches you',
              text: 'It arrived in the project’s conversation and in its list `Waiting on you`. Nowhere else: NaIA did not show it.',
            },
            {
              value: '3½ min',
              label: 'The change nobody sees, merged',
              text: 'Its thread asked for the review 8 seconds after proposing the change. Codex found nothing, and GitHub merged it. Nobody was asked.',
            },
            {
              value: '5 min',
              label: 'The visible change, waiting for you',
              text: 'Reviewed, and held by the design gate. NaIA showed it as waiting for your approval, and the project told you to approve it in NaIA.',
            },
          ],
        },
        {
          kind: 'text',
          text: 'The project had been told nothing about reviews, approvals or merging. The threads took all of it from the repository’s own rules, and GitHub would not have merged without it in any case.',
        },
        { kind: 'heading', text: 'What NaIA sees of it, and what it does not' },
        {
          kind: 'cards',
          cards: [
            {
              title: 'Its changes',
              text: 'A change a thread proposes is on the board as Claude’s, with no task behind it: there never was one on GitHub. When it waits for your approval it is under “Needs you”.',
              status: 'today',
            },
            {
              title: 'Its questions',
              text: 'A thread asks you in the project and writes nothing on GitHub, so NaIA has nothing to show. You answer in the project.',
              status: 'limit',
            },
            {
              title: 'Its threads',
              text: '“Sessions” lists only the sessions NaIA started. A project’s threads are seen in the project.',
              status: 'limit',
            },
            {
              title: 'Starting it',
              text: 'NaIA cannot create a project, write in one or read how it is going: Claude offers no way to do it by program. “Ask for a change” does not reach a project.',
              status: 'limit',
            },
          ],
        },
        {
          kind: 'details',
          summary: 'Tried, and not tried',
          blocks: [
            {
              kind: 'table',
              head: ['What', 'What was seen'],
              rows: [
                ['Two small changes from one message, each in its own thread', 'Seen once.'],
                ['A thread asking for the review by itself, and waiting for it', 'Seen in both.'],
                ['A change nobody sees, merged by itself', 'Seen once.'],
                [
                  'A visible change held until you approve',
                  'Seen once, with one limit: the test project compares no pictures, so the change was held for the files it touched.',
                ],
                [
                  'Before and after pictures of a thread’s change',
                  'Seen once, on 14 December 2026, in NaIA’s own repository, the only one that takes them: the change waited with its pictures until you approved it, and then merged by itself.',
                ],
                ['A large job', 'Not tried.'],
                [
                  'How much of your week’s allowance a project takes',
                  'Not known. The trial used 5.2 million tokens, 5 million of them text it read again from its cache. What share of the week that is could not be read.',
                ],
                [
                  'A plan before any code, or a review that does not settle',
                  'Not tried. Both are asked on a task, and a thread’s change has none.',
                ],
                ['A thread taken up again after a long pause', 'Not tried.'],
              ],
            },
          ],
        },
        { kind: 'heading', text: 'What a project needs' },
        {
          kind: 'list',
          items: [
            'Both gates on the repository’s `main`: your approval of what changes on screen, and the review. They are what holds a change; what you write in a project’s instructions is only words.',
            'One repository, and a cloud environment of its own with none of your keys in it.',
            '`Your computer` switched off in the project’s settings. A thread on your Mac would work with your GitHub sign-in, which can do what NaIA does for you: approve and merge.',
            'A few lines of instructions that prepare the thread’s machine: what prepares it by itself in a session NaIA starts does not run in a thread.',
            'The repository on your list in NaIA, so that its changes show. It needs no routine.',
          ],
        },
        {
          kind: 'text',
          text: '`docs/projects/README.md` has each step, the instructions as they were tried, and the trial minute by minute. NaIA’s own repository has its project since 14 December 2026, set up this way and with instructions of its own. The same day its first thread prepared its machine with those instructions and passed every check a change must pass (15 steps, 290 browser tests) in about 4 minutes, changing nothing. Its first change went the whole way: it asked for the review 4 seconds after opening, Codex found one old sentence, the thread fixed it and the second review came back clean. It then waited for your approval with its pictures, and merged by itself once you gave it, 17 minutes after opening.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'enver has neither gate yet. In the project being tried there, a visible change is held by a sentence in the project’s instructions, not by GitHub, and an agent can pass over a sentence.',
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'A thread can use everything your Claude account is connected to, such as your mail or your files, and switching one of those off inside a thread switches it off for your whole account. Projects are a beta: all of this is Anthropic’s to change.',
        },
        { kind: 'heading', text: 'What you decided, and what stays open' },
        {
          kind: 'text',
          text: 'On 11 December 2026 you decided to start with the simplest: for now you ask each agent for its work in its own app, and approve in NaIA. Today that is Claude’s work, in the repository’s Claude project. “Ask for a change”, “Launch in Claude” and “Sessions” stay as they are: you did not ask to retire them.',
        },
        {
          kind: 'note',
          status: 'today',
          text: 'Codex’s work you ask for in NaIA, since 15 December 2026: a ready `light` or `standard` task of a project set up for it has “Launch in Codex”, and Claude reviews what Codex writes. A Claude project gives work to Claude only. A launch from NaIA has not been tried on the test project yet: that trial is yours, from your Mac.',
        },
        {
          kind: 'text',
          text: 'On 14 December 2026, after trying projects, you said where NaIA goes from here. A place to write about anything in a project, with the AI handing the work to sessions in the cloud, is what a Claude project already gives you, so you no longer see the need for NaIA to be that. What NaIA can still be is the one place that brings your Claude and Codex accounts together and coordinates both. It was looked into on 15 December 2026 and you chose the way: NaIA will be where you ask Codex for work, see what both do, answer Codex’s questions and approve; you will keep asking Claude in its project, whose threads NaIA cannot read. Its first piece, “Launch in Codex”, was built that day; the rest (asking Codex in your own words, answering its questions) is not built or approved yet, and nothing was retired. ChatGPT’s own coordinator, the dot, has not been tried either, and you will be asked before any trial of it.',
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
      title: 'What comes next',
      lead: 'What is planned, and what cannot be done.',
      summary: [
        '🗺️ The plan has five phases. The first four are built, fully or in part; the last one is not yet.',
        '🚫 Some things cannot be done at all: they are limits of Claude and Codex themselves.',
        '💡 If you miss something, ask for it in “Ask for a change”.',
      ],
      blocks: [
        {
          kind: 'text',
          text: 'The plan has five phases. They were not built strictly in order: parts of phase 2 already exist, and parts of phase 1 do not.',
        },
        {
          kind: 'table',
          head: ['Phase', 'Built', 'Not built'],
          rows: [
            [
              '0 · Trials with your accounts',
              'All twelve were run between 9 and 11 December 2026: what a session may do on GitHub, launching with its claim, the gate, the pictures, a message to a session, a session’s signals, the queue advancing by itself, a session fixing what a comment asks, how Codex reviews, Codex writing code when launched from the Mac, a comment that hands it a task, and choosing the model per launch.',
              'The trial of a message to a session after a long wait is half done. The one of a comment that hands Codex a task came out as a no: it will be run again if Codex changes.',
            ],
            [
              '1 · The cockpit',
              '“Needs you” with before and after, the board, “Launch in Claude” on the routine that a task’s level names, “Launch in Codex”, the “Sessions” screen, the design gate on NaIA, this guide, NaIA kept running at one address and up to date by itself, English and Spanish.',
              'The design gate on enver, and proposing agent and model from the level.',
            ],
            [
              '2 · Sturdier',
              'A sentence of yours becomes a task (“Ask for a change”), the claim with a code that keeps two sessions off one task, your answer to a session’s question, written on the task and sent to the session, and a review that must pass before a change merges, by the agent that did not write it (Codex for what Claude writes, Claude for what Codex writes), for a project set up for it.',
              'An approval that no agent could forge, a sign when a session stops, sending a session any other message or stopping it from NaIA, and work handed to Codex while the Mac sleeps, which has no official way today.',
            ],
            [
              '3 · Several projects',
              'Several projects on one board, each with its own names for the labels.',
              'A set-up assistant, a check-up of what a project lacks, a routine for the robots’ updates, and projects without screens.',
            ],
            [
              '4 · Always on',
              'Nothing. NaIA runs only on your Mac.',
              'The same NaIA on a machine that is always on, live state, and answering from your phone.',
            ],
          ],
        },
        {
          kind: 'text',
          text: 'Two things were built that the plan did not name: a plan you approve before any code, and a request split into parts that says how many of them are done.',
        },
        { kind: 'heading', text: 'What cannot be done, whoever builds it' },
        {
          kind: 'text',
          text: 'These are limits of Claude and Codex themselves, for sessions paid with a subscription. NaIA works around them through GitHub, and links to claude.ai for the rest.',
        },
        {
          kind: 'list',
          items: [
            'List the cloud sessions, or read what one is doing or has written. “Sessions” lists only the ones NaIA started itself.',
            'Stop a Claude session by program. A Codex task, only while the Mac is still connected to it.',
            'Be told by Claude or Codex when a session ends or needs an answer: neither sends a notice. A session’s own hook can leave a mark on GitHub; that was tried in trial 6 and is not built into NaIA.',
            'Create a routine by program.',
            'Keep a lasting permission to send messages to Claude sessions: that sign-in expires and has to be renewed.',
            'Start a Codex cloud task without a machine that has its tool running: a comment on GitHub that names it starts nothing (trial 11). Once launched, the task does go on without the Mac.',
          ],
        },
        {
          kind: 'note',
          status: 'limit',
          text: 'The unofficial ways around these, such as the internal addresses of claude.ai or driving a browser, break the terms of use and change without warning. NaIA does not use them.',
        },
        { kind: 'heading', text: 'Not built, though you might expect it' },
        {
          kind: 'list',
          items: [
            'Attaching a picture to a request.',
            'Choosing the model for one request.',
            'Going back to an older NaIA from the screen.',
            'Starting a fresh session on a task whose session ended.',
          ],
        },
        {
          kind: 'text',
          text: 'If you want one of these, say so in “Ask for a change”.',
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
