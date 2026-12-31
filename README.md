# token-saver

[![tests](https://github.com/joshjv11/token-saver/actions/workflows/test.yml/badge.svg)](https://github.com/joshjv11/token-saver/actions/workflows/test.yml)

A Claude Code plugin that keeps replies short and tells you when a task fits a different model or effort level.

- **Reply length you choose once:** short (300), medium (600) or long (1200 characters). Code blocks and files are not counted. Safety warnings are never cut to fit.
- **Model and effort check:** With each new request, Claude is told to check the fit and, when another one fits better, cheaper or stronger, do the task and end with a one line side note naming model, effort and why, every time it applies. You decide whether to switch.

> Side note: Haiku 5.5, low effort could do this. It is a lookup.

## Install

You need Claude Code, `python3`, and macOS or Linux (not tested on Windows).

**Easiest: hand it to Claude.** Download [token-saver.zip](https://github.com/joshjv11/token-saver/releases/latest/download/token-saver.zip), give it to Claude Code and say "install this". Or give it the link:

```text
Install the plugin at https://github.com/joshjv11/token-saver by following its INSTALL.md
```

[INSTALL.md](INSTALL.md) is written for Claude: it checks what is needed, updates an existing install, installs, and confirms. Claude asks you before it runs the commands.

**Or one line in your shell:**

```bash
claude plugin marketplace add joshjv11/token-saver && claude plugin install token-saver@joshjv11
```

**Or inside a Claude Code terminal session** (2.1.337 or later):

```text
/plugin install joshjv11/token-saver
```

Then start a new session. Claude asks one question, short, medium or long, and you answer with one word. That is the whole setup: answer with just that word and the hook saves it, with nothing to approve and no settings to edit.

If you see a hook error on every prompt, `python3` is missing.

## Use

| Type | What happens |
|---|---|
| `more` | More detail on the last answer, one size up, once |
| `tokens` | Your length, how many replies ran over, one saving habit |
| `length short` | Change length (`medium` and `long` too) |

## How it works

One Python file, three hooks, no dependencies.

| Hook | Runs | What it does |
|---|---|---|
| SessionStart | Once per session | Gives Claude your length and the model guide, or asks for a length |
| UserPromptSubmit | With each message | Repeats the limit, adds the check for the model in use, reads `more`, `tokens` and `length short` |
| Stop | After each reply | Counts the reply without code blocks, records it, shows a note when it ran over |

## Why it is built this way

- **It corrects itself.** An instruction alone drifts. The Stop hook measures every finished reply, and after two in a row over the limit in a session, the next message carries firmer wording. The first reply that fits clears it.
- **The advice knows about the prompt cache.** A cache belongs to one model, so switching model in a long chat sends the whole history again at full price. For a cheaper fit the note points to a new chat or lower effort first.
- **The advice fits the model in use.** On Haiku the cheaper suggestion is removed. On Opus and Fable, "move to Opus" is removed.
- **It can stay quiet when nobody is reading.** A prompt that starts with a tag, as automated events do, gets no switch advice on that message. On an unattended machine set `TOKEN_SAVER_UNATTENDED=1` to drop it from every message.
- **It cannot break a session.** Every error is caught, a broken settings file is ignored, and each hook has a 10 second limit. It warns and never blocks.
- **It is small enough to read.** About 230 lines of standard library Python. Tests check that it imports only `json`, `os`, `re` and `sys`, and that message text does not land in its files.
- **It says what it does not know.** The length is an instruction, the plugin has a token cost of its own, and savings have not been measured. All three are written below.

## Tests

```bash
python3 -m unittest discover -s tests
```

16 tests, standard library only. The workflow in [.github/workflows/test.yml](.github/workflows/test.yml) runs them on macOS and Linux with Python 3.10 and 3.13 on every push.

## Good to know

- The length is an instruction, not a hard cut. When a reply runs over by more than 10%, you see a note (a long safety warning can trigger it too). Nothing is blocked or rewritten.
- The check is an instruction too, so Claude can still miss one.
- Claude cannot switch model or effort for you.
- The plugin costs tokens too: about 55 in every session for the skill listing, about 1,700 when the full skill loads (both estimates from `claude plugin details`), plus a paragraph at session start and about 800 to 1,100 characters with every prompt, most of it the switch check. Savings have not been measured.
- The hooks also run in `claude -p` scripts. That use is not tested, so save a length first.
- The task to model pairings are the author's advice, not a benchmark. Model names and prices were checked on 30 December 2026.

## Privacy

The hooks are one Python file, [scripts/token_saver.py](scripts/token_saver.py). It makes no network calls and stores no message text. It keeps your length, reply counts, total characters, and the model and effort of your last 20 sessions, by session id in `~/.claude/token-saver*.json`.

## Update

```text
/plugin marketplace update joshjv11
```

Then, in your shell:

```bash
claude plugin update token-saver@joshjv11
```

## Remove

```text
/plugin uninstall token-saver@joshjv11
/plugin marketplace remove joshjv11
```

Then delete `~/.claude/token-saver*.json` if you want the saved settings gone.

## Claude chat (claude.ai)

The hooks are for Claude Code. In chat, upload the same [token-saver.zip](https://github.com/joshjv11/token-saver/releases/latest/download/token-saver.zip) once: Plugins in the sidebar, Add, Upload plugin. It needs "Code execution and file creation" switched on in Settings, Capabilities. Steps from support.claude.com, read 31 December 2026. The upload of this zip has not been tested.

The upload also syncs to the same account's Claude Code and Cowork, where the hooks run, so do not install it there a second time. A skill loads when Claude judges it relevant, and in ordinary chat nothing measures the length. To have the rules in every chat without fail, this optional text goes into Settings, Your Claude, Instructions:

```text
MODEL AND EFFORT CHECK
- Before each task, judge what it needs: is it clear, how big is it, what does a mistake cost, can I easily check the answer?
- Haiku, low effort: simple questions, summaries, rewording.
- Sonnet, medium effort: writing, everyday analysis and code.
- Opus, high effort: hard problems, money or legal decisions, long analysis.
- When another model or effort fits better, do the task and end with a one line side note naming model, effort and why, every time. If the fit is good or you are not sure, say nothing.
- Medium effort suits most work. If you skipped something or stopped early, suggest more effort. If you had everything, tried and were still wrong, suggest a stronger model. When the hard part is done, suggest stepping down.

SPEND FEW TOKENS
- Do only what I asked. One best answer, not several options unless I ask.
- No web search, files or documents unless the task needs them.
- For edits, show only the changed part.
- If a big task is unclear, ask one short question first.
- New topic in a long chat: suggest a new chat.

REPLIES
- At most 300 characters, tables included, unless I say "medium" (600) or "long" (1200). "more" means one size up, once.
- Answer first. No preamble, repeats or closing offers.
- Code and documents I ask for do not count. Never cut safety or money warnings.
```

## License

MIT. Not affiliated with Anthropic.
