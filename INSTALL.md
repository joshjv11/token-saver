# Installing token-saver, for Claude

A person gave you this folder, this zip or this repository and asked you to install it. This page is the whole job. Tell them what it does before you change anything, and stop if they say no.

## What it is, in one line for the person

token-saver keeps replies to a length they pick and adds a one line note when a task fits a cheaper or stronger model. It adds three hooks that run one Python file, `scripts/token_saver.py`. That file makes no network calls and stores no message text. It writes only `~/.claude/token-saver*.json`.

## If you are Claude Code (you can run commands)

1. Check the two things it needs:

```bash
python3 -V && claude -v
```

2. Check it is not already there:

```bash
claude plugin list | grep token-saver
```

```bash
test -e ~/.claude/skills/token-saver && echo "found a hand installed copy"
```

No output from both means it is a first install. If the first line prints, it is already installed: update it instead of installing, then skip to step 4.

```bash
claude plugin marketplace update joshjv11 && claude plugin update token-saver@joshjv11
```

If the first line shows `@synced`, the plugin came from claude.ai and updates there. Stop and tell the person.

If the second line prints, stop and tell the person. A hand installed copy that is also wired into their `settings.json` would run beside the plugin.

3. Install. Use the internet route whenever you can, also when you were handed the zip, because it can be updated:

```bash
claude plugin marketplace add joshjv11/token-saver && claude plugin install token-saver@joshjv11
```

With no internet, install from this folder. The plugin keeps reading from the folder, so copy it to a place that stays, not Downloads or a temporary folder. Replace the first path with the folder that holds this file:

```bash
mkdir -p ~/.claude/token-saver-src && cp -R "/full/path/to/token-saver/." ~/.claude/token-saver-src/
```

```bash
claude plugin marketplace add ~/.claude/token-saver-src && claude plugin install token-saver@joshjv11
```

4. Confirm it shows as enabled:

```bash
claude plugin list | grep -A3 token-saver
```

5. Tell the person: start a new session, then answer one question with one word (short, medium or long). Nothing else to set up.

If `claude` is not found in the shell, give the person these two lines to type in a Claude Code terminal session:

```text
/plugin marketplace add joshjv11/token-saver
/plugin install token-saver@joshjv11
```

## If you are Claude in chat (claude.ai, no commands)

You cannot install this yourself. Tell the person the one step that is theirs:

1. Open Plugins in the sidebar, choose Add, then Upload plugin, and pick `token-saver.zip`. On the older layout it is Customize, Skills, the plus button, Upload a skill.
2. It needs "Code execution and file creation" switched on in Settings, Capabilities.

A plugin uploaded this way also syncs to the same account's Claude Code and Cowork, where its hooks run. So do not also install it from the shell. In ordinary chat there are no hooks, so the length is an instruction the skill carries and nothing measures it. A skill loads when Claude judges it relevant, so the person may need to say "use token-saver" in a new chat.

The chat steps come from support.claude.com, read on 31 December 2026. The upload of this zip has not been tested by the author.

## Remove

```bash
claude plugin uninstall token-saver@joshjv11 && claude plugin marketplace remove joshjv11
```

The saved settings stay in `~/.claude/token-saver*.json`. Delete those files too if the person wants them gone. After a no internet install, `~/.claude/token-saver-src` can be deleted as well.
