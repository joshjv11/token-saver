#!/usr/bin/env python3
"""Claude Code hooks for the token-saver skill. Warns, never blocks."""
import json
import os
import re
import sys

LIMITS = {"short": 300, "medium": 600, "long": 1200}
CONFIG = os.path.expanduser(os.environ.get("TOKEN_SAVER_CONFIG", "~/.claude/token-saver.json"))
# A bare word sets the first choice only. Later it must name length or replies,
# so that answering "long" to an unrelated question does not change the setting.
FIRST = re.compile(r"^\s*(short|medium|long)\s*[.!]?\s*$", re.I)
CHANGE = re.compile(r"^\s*(?:(?:reply\s+)?length\s*[:=]?\s*(short|medium|long)|(short|medium|long)\s+(?:replies|answers))\s*[.!]?\s*$", re.I)
EXEMPT = ("Code blocks, files and output another program or agent reads (such as issue replies) do not count; "
          "safety warnings are never cut.")
MODELS = ("Before any task, coding included, judge the model and effort it needs from how clear it is, how much it touches, "
          "what a mistake costs and whether tests can catch one. Haiku 5.5 low: lookups, renames, summaries. "
          "Sonnet 5.6 medium: everyday coding and writing. Sonnet 5.6 or Opus 5.6 high: bugs with edge cases. "
          "Opus 5.6 high or xhigh: architecture, security, billing, migrations. "
          "Medium effort suits most work. On a clear mismatch, cheaper or stronger, say model, effort and why in one line, "
          "once per kind of task, then do the task. Good fit, unsure or unattended: say nothing.")
SCRIPT = os.path.abspath(__file__)
STATS = os.path.splitext(CONFIG)[0] + "-stats.json"
LAST = os.path.splitext(CONFIG)[0] + "-last.json"
MORE = re.compile(r"^\s*more\s*[.!]?\s*$", re.I)
STATUS = re.compile(r"^\s*(?:tokens|token status)\s*[?.!]?\s*$", re.I)


def load():
    try:
        with open(CONFIG) as f:
            value = json.load(f).get("length")
        return value if value in LIMITS else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def save(length):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG, "w") as f:
        json.dump({"length": length}, f)


def stats():
    empty = {"replies": 0, "over": 0, "characters": 0, "bonus": None, "bonus_session": None}
    try:
        with open(STATS) as f:
            saved = json.load(f)
        numbers = {key: saved[key] if isinstance(saved.get(key), int) else value for key, value in empty.items()}
        numbers["bonus_session"] = saved.get("bonus_session")
        return numbers
    except (OSError, ValueError, TypeError, AttributeError):
        return empty


def keep(numbers):
    with open(STATS, "w") as f:
        json.dump(numbers, f)


def status(length):
    n = stats()
    average = n["characters"] // n["replies"] if n["replies"] else 0
    return (f"token-saver status, show it as a short list: length {length} ({LIMITS[length]} characters); "
            f"{n['replies']} replies counted, {n['over']} over the limit, average {average} characters. "
            "Then give the one habit from the skill that fits this conversation best.")


def remember(data):
    """Note what this session ran on, since the prompt hook is not told."""
    effort = data.get("effort")
    level = effort.get("level") if isinstance(effort, dict) else None
    if data.get("session_id") and (data.get("model") or level):
        with open(LAST, "w") as f:
            json.dump({"session": data["session_id"], "model": data.get("model"), "effort": level}, f)


def running(data):
    try:
        with open(LAST) as f:
            last = json.load(f)
        if not data.get("session_id") or last["session"] != data["session_id"]:
            return ""
        parts = [last["model"] or "", f"{last['effort']} effort" if last["effort"] else ""]
        return f" Last turn ended on {', '.join(p for p in parts if p)}; the user may have switched since."
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def rule(length):
    return f"token-saver: replies are {length}, at most {LIMITS[length]} characters. {EXEMPT}"


def context(event, text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))


def prose_length(text):
    text = re.sub(r"^[ \t]*(`{3,}|~{3,}).*?(^[ \t]*\1[ \t]*$|\Z)", "", text, flags=re.S | re.M)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return len(text.strip())


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "set":
        choice = sys.argv[2].lower() if len(sys.argv) > 2 else ""
        if choice not in LIMITS:
            sys.exit("use: set short|medium|long")
        save(choice)
        print(rule(choice))
        return

    data = json.load(sys.stdin)
    length = load()
    session = data.get("session_id")

    if mode == "session":
        model = data.get("model")
        advice = MODELS + (f" You are running on {model}." if isinstance(model, str) else "")
        change = f'When the user picks or changes a reply length, in any words or through a question, save it with python3 "{SCRIPT}" set short|medium|long.'
        if length:
            context("SessionStart", f"{rule(length)} {change} {advice} Follow the token-saver skill.")
        else:
            context("SessionStart", (
                "token-saver: no reply length is saved. Before your first answer, ask the user once: "
                "Short (300), medium (600) or long (1200 characters)? If nobody can answer, use medium "
                f"and save nothing. {change} {advice} Follow the token-saver skill."))
    elif mode == "prompt":
        prompt = data.get("prompt") or ""
        match = CHANGE.match(prompt) or (None if length else FIRST.match(prompt))
        numbers = stats()
        if numbers["bonus"] and numbers["bonus_session"] == session:
            numbers["bonus"] = None
            keep(numbers)
        if STATUS.match(prompt):
            context("UserPromptSubmit", status(length) if length else
                    "token-saver status: no reply length is saved yet. Ask for one: short (300), medium (600) or long (1200)?")
        elif length and MORE.match(prompt):
            bigger = {"short": "medium", "medium": "long", "long": "long"}[length]
            numbers.update(bonus=LIMITS[bigger], bonus_session=session)
            keep(numbers)
            context("UserPromptSubmit", f"token-saver: for this answer only, up to {numbers['bonus']} characters. Add detail, do not repeat.")
        elif match:
            length = next(g for g in match.groups() if g).lower()
            save(length)
            context("UserPromptSubmit", rule(length) + " Saved. Confirm in one line.")
        elif length:
            context("UserPromptSubmit", rule(length) + running(data))
    elif mode == "stop":
        remember(data)
        if not length or data.get("stop_hook_active"):
            return
        count = prose_length(data.get("last_assistant_message") or "")
        numbers = stats()
        mine = numbers["bonus"] and numbers["bonus_session"] == session
        limit = numbers["bonus"] if mine else LIMITS[length]
        # 10% grace: a note about a few characters is not worth reading.
        over = count > limit * 1.1
        numbers.update(replies=numbers["replies"] + 1, over=numbers["over"] + over,
                       characters=numbers["characters"] + count)
        if mine:
            numbers["bonus"] = None
        keep(numbers)
        if over:
            print(json.dumps({"systemMessage": f"token-saver: reply was {count} characters, the limit was {limit}."}))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:  # A broken hook must never stop a session.
        print(f"token-saver: {error}", file=sys.stderr)
