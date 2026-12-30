# token-saver

A Claude Code plugin that keeps replies short and tells you when a task fits a different model or effort level.

- **Reply length you choose once:** short (300), medium (600) or long (1200 characters). Code blocks and files are not counted. Safety warnings are never cut to fit.
- **Model and effort check:** With each new request, Claude is told to check the fit and, when another one fits better, cheaper or stronger, do the task and end with a one line side note naming model, effort and why, every time it applies. You decide whether to switch.

> Side note: Haiku 5.5, low effort could do this. It is a lookup.

## Install

You need Claude Code, `python3`, and macOS or Linux (not tested on Windows). In a Claude Code terminal session:

```text
/plugin install joshjv11/token-saver
```

That needs Claude Code 2.1.337 or later. On older versions, use the two-step form:

```text
/plugin marketplace add joshjv11/token-saver
/plugin install token-saver@joshjv11
```

Start a new session. Claude asks for your length and saves it. If it asks to run a `python3 ... set` command, allow it: that is the save. Or type `length short` yourself.

If you see a hook error on every prompt, `python3` is missing.

## Use

| Type | What happens |
|---|---|
| `more` | More detail on the last answer, one size up, once |
| `tokens` | Your length, how many replies ran over, one saving habit |
| `length short` | Change length (`medium` and `long` too) |

## Good to know

- The length is an instruction, not a hard cut. When a reply runs over by more than 10%, you see a note (a long safety warning can trigger it too). Nothing is blocked or rewritten.
- The check is an instruction too, so Claude can still miss one.
- Claude cannot switch model or effort for you.
- The plugin costs tokens too: about 55 in every session for the skill listing, about 1,600 when the full skill loads (both estimates from `claude plugin details`), plus a paragraph at session start and about 800 to 1,000 characters with every prompt, most of it the switch check. Savings have not been measured.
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

The install above is for Claude Code. For chat, paste this into Settings, Your Claude, Instructions:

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
