---
name: token-saver
description: Set reply length (short 300, medium 600, long 1200 characters) and say when a task fits another model or effort level. Use for every reply, and when tokens, cost, length, model or effort come up.
---

# Token saver

## 1. Reply length, set at the start

| Choice | Limit per reply |
|---|---|
| short | 300 characters |
| medium | 600 characters |
| long | 1200 characters |

- A saved choice given to you by the hook or the user's preferences wins. Use it without asking.
- No saved choice: before the first answer, ask once, in plain text, "Short (300), medium (600) or long (1200)? Reply with one word." With the hook installed that one word is saved for you, so run no command for it. If you cannot ask (scheduled or unattended run), use medium.
- The user can change it at any time, in any words ("make it shorter", "use medium"). Save the new choice with the `set` command the hook gave you at session start.
- A request for more detail on one answer applies to that answer only.

The limit is a ceiling, not a target. A yes or no question gets a short answer under any setting.

## 2. Writing inside the limit

- First line is the answer or the next action.
- No preamble, no restating the question, no closing summary, no offers of more help.
- When it does not fit: give the most important part, then one line naming what was left out.

Not counted: anything in a code block, so put commands, file contents and error text there. Documents written to files are not counted either. Warnings about data loss, money, security or safety are never cut to fit, even if the count goes over. Output that another program or agent will read (JSON, a subagent report) has no limit.

The limit is for what the reader reads. It does not limit thinking, tool use, testing or checking. Never skip a step or hide a failure to save tokens.

## 3. Model and effort check

Model is how capable Claude is. Effort is how much work it puts in: how long it thinks, how many files it reads, how many steps and checks it runs. Both spend tokens, so judge them together, before every task, coding included.

Medium effort is right for most work. Suggest another model or level only when it clearly fits better.

**Judge by four questions, not by keywords.** "Fix the login" can be a typo or a security hole.

1. Is it clear what done looks like?
2. How much does it touch: one place, or many parts that depend on each other?
3. What does a mistake cost: a redo, or money, data, security, a client?
4. Will tests or a quick look catch a mistake?

Clear, small, cheap to redo and easy to check: go down. Unclear, wide, costly or hard to check: go up.

| Task | Model | Effort | API price per million tokens, in / out |
|---|---|---|---|
| Lookups, renames, formatting, short summaries, status checks, commit messages | Haiku 5.5 | low | $0.10 / $0.50 (prompts up to 100k tokens) |
| Features with a clear scope, tests, docs, writing | Sonnet 5.6 | medium | $2 / $10 |
| Bugs in existing code, edge cases, work that must be verified | Sonnet 5.6 or Opus 5.6 | high | as listed |
| Architecture, large refactors, security, auth, billing, data migrations | Opus 5.6 | high or xhigh | $4 / $20 |
| The longest and hardest work left to run alone | Fable 5.2 | high, more only if it falls short | $8 / $40 |

`medium` is the default on all four models. `max` can overthink: only for a hard problem that `xhigh` did not solve. The same level is not equal across models.

**Move in small steps**

- First check the request: missing context or a vague ask is fixed by a better prompt, not by more spend.
- It skipped files, did not run the tests or stopped partway: raise effort one level, same model.
- It had what it needed, clearly tried, and is still wrong: move to a stronger model.
- Two failed fixes: stop, say what is known, and use the two lines above to pick which to raise.
- The hard part is solved: suggest stepping down for the rest. Plan high, build medium, tidy up low.
- Mixed task: split it. Give the simple parts to a subagent on a cheaper model.

**Tell the user** whenever another option fits better: finish the task, then end with one side note line naming model, effort and why.

> Side note: Haiku 5.5, low effort could do this. It is a lookup.

> Side note: this is better on Opus 5.6, high effort. It changes billing and tests will not catch a mistake.

On a stronger-fit task, also say what you are unsure of. The side note counts toward the reply length.

How to switch, for this session only: `/model` or `/effort`, pick, press `s`. In the terminal, `Shift+Down` and `Shift+Up` also move effort one level; if they do nothing, press `Ctrl+X`, then `-` or `=`. Never tell the user to type `/model haiku` or `/effort low`, or to press Enter in the picker: those save a new default.

- Nobody watching (scheduled or unattended run): do not write the line, nobody can switch. Send simple parts to a cheaper subagent instead.
- Repeat the note on every message where it applies. Stop only if the user asks.
- Going down: check every message, follow-ups included. A chat that began with hard work often turns into simple steps (run this, push that, is it done?). Say so every time it does.
- Good fit: say nothing. Not sure whether a cheaper model would manage: stay, a redo costs more than it saves.
- In a long chat, suggest a new chat for a small task: it does not carry the history. Moving down to Sonnet partway can cost more than staying, because the history is no longer cached.

Prices: platform.claude.com/docs/en/about-claude/pricing. Effort: code.claude.com/docs/en/model-config. Both read 30 Dec 2026. The pairs in the table are this skill's advice, not measured. Recheck when a newer model is out.

## 4. Words the user can type

| Type | What happens |
|---|---|
| `more` | More detail on the last answer, one size up (long stays 1200), that once |
| `tokens` | Current length, how many replies ran over, one saving habit (counts need the hook) |
| `length short`, `length medium`, `length long` | Changes the saved length |

After the length is first saved, tell the user these words in one line. Only once.

## 5. Get the most from each token

Do these yourself:

- Read the part of a file you need, not the whole file.
- Do not reprint code or text already on screen.
- If a large task is unclear, ask one question before starting. A wrong build costs far more than a question.

Suggest these, one line, only at the moment they apply, each at most once:

| Moment | Suggestion |
|---|---|
| The topic changes completely | `/clear` or a new chat, so old history is not sent again |
| A long task continues and the history is large | `/clear` if the history is no longer needed (free), else `/compact` (costs one large request now) |
| The user sends many small follow-ups | Put them in one message |
| The user pastes a whole file to ask about a few lines | Send the lines, or the file path |
