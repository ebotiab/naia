# The model a task's level asks for: design

Date: 2026-12-10. Third of four pieces that make NaIA usable for complex work. The owner chose
two routines per project; the rest is the builder's.

## Intent

Every project has one Claude routine, and a routine's model is fixed: the same model plans a
delicate change and fixes a label. The owner wants the most capable model where a mistake is
expensive and a lighter one for the rest, without choosing each time.

## What the platform allows (read 2026-12-10)

- A routine's model and effort are chosen once, on claude.ai, "for Claude to use on every run"
  (code.claude.com/docs/en/routines).
- The call that starts a routine takes only `text`; "unknown fields in the body are ignored"
  (platform.claude.com/docs/en/api/claude-code/routines-fire).
- Routines cannot be created or given an API trigger by program.
- `/model <name>` can be given to a cloud session in the web interface; whether a message sent
  with `claude -p --cloud` runs it is not documented, and it could not take effect before the
  session's first turn, which is the one that reads the request. Not used.

So the model a task gets is the routine it starts on, and choosing a model means having more
than one routine.

## Approaches

1. **One routine per level** (three). The finest fit; three routines to create and keep per
   project, by hand.
2. **Two routines: a main one and a lighter one (chosen by the owner).** The main one, with
   the most capable model, takes his requests and the `demanding` tasks; the lighter one the
   `light` and `standard` tasks. Most of the saving for half the set-up.
3. **Switch the model inside the session** with `/model`. Undocumented for this use, and too
   late for planning. Rejected.

The configuration is a map from level to routine, so 1 and 2 are the same code: a project names
as many routines as it has.

## The design

- `projects.py`: `[project.claude.levels]`, a map from `light` / `standard` / `demanding` to a
  Keychain entry. `ClaudeRoutine.keychain_for(level)` gives the entry for a level, and the main
  one (`keychain`) for a level not named and for no level.
- `board.py`: `Task.level`, from the issue's `level:` label (ignoring case; between two, the
  higher).
- `launch.py`: "Launch in Claude" starts the task on `keychain_for(task.level)`. A request
  ("Ask for a change") has no level yet and starts on the main routine: understanding what he
  wants and splitting it is where a mistake costs most. The record of a launch keeps the entry's
  name (`routine`), never what it holds.
- The visor: a task's card on the board shows its level ("Simple", "Standard", "Delicate").
- Guides: `docs/launch/README.md` (the second routine, its Keychain entry, the `levels` lines),
  `projects.example.toml`, the in-app guide's chapter on models.

## What stays as it is, and is said

- A request that turns out to be one `light` or `standard` task is done by the session that
  read it, on the main routine's model: handing it to the lighter routine needs a way to
  release a claim (issue #13).
- The optional queue routine (`docs/launch/README.md`) has one model of its own; it never takes
  a `demanding` task.
- NaIA cannot see which model a routine has: the owner sets it on claude.ai.
- Effort is the routine's too.

## Not verified

A real launch through a second routine: it needs the owner to create one.
