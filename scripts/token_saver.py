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
          "Medium effort suits most work. When another model or effort fits better, do the task and end with a one line "
          "side note saying so, on every such message. Good fit or unattended: say nothing.")
DOWN = ("a lookup, status check, rename, summary, simple question, routine command or small edit fits "
        "'Side note: Haiku 5.5 or Sonnet 5.6, low or medium effort, could do this'")
HARD = "a hard bug, architecture, security, billing or a migration fits "
UP = HARD + "'Side note: this is better on Opus 5.6, high effort'"
UP_OPUS = HARD + "'Side note: this is better at high effort'"
ALWAYS = ("End the reply with that one line, naming one model, one effort and why, on every message where another option fits better, "
          "even if said before, unless the user asked you to stop. Name a model or effort other than the one in use. "
          "Say nothing when the current choice is right, you are unsure, or nobody is reading.")
LONG_CHAT = " For a cheaper fit in a long chat, add that a new chat or lower effort beats switching model."
# Set TOKEN_SAVER_UNATTENDED=1 where nobody is watching.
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
        streaks = saved.get("streaks")
        numbers["streaks"] = streaks if isinstance(streaks, dict) else {}
        return numbers
    except (OSError, ValueError, TypeError, AttributeError):
        return dict(empty, streaks={})


def keep(numbers):
    with open(STATS, "w") as f:
        json.dump(numbers, f)


def status(length):
    n = stats()
    average = n["characters"] // n["replies"] if n["replies"] else 0
    return (f"token-saver status, show it as a short list: length {length} ({LIMITS[length]} characters); "
            f"{n['replies']} replies counted, {n['over']} over the limit, average {average} characters. "
            "Then give the one habit from the skill that fits this conversation best.")


def records():
    try:
        with open(LAST) as f:
            saved = json.load(f)["sessions"]
        return saved if isinstance(saved, dict) else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def remember(data):
    """Note what each session runs on, since the prompt hook is not told."""
    session = data.get("session_id")
    effort = data.get("effort")
    level = effort.get("level") if isinstance(effort, dict) else None
    model = data.get("model")
    if not session or not (model or level):
        return
    saved = records()
    old = saved.pop(session, None)
    old = old if isinstance(old, dict) else {}
    # Older versions send no model on Stop, so keep the one already known.
    saved[session] = {"model": model or old.get("model"), "effort": level or old.get("effort")}
    with open(LAST, "w") as f:
        json.dump({"sessions": dict(list(saved.items())[-20:])}, f)


def check(model):
    """The switch reminder that fits the model in use."""
    name = model if isinstance(model, str) else ""
    if "haiku" in name:
        return f"On this model: {UP}. {ALWAYS}"
    if "fable" in name:
        return f"On this model: {DOWN}. {ALWAYS}{LONG_CHAT}"
    return f"On this model: {DOWN}; {UP_OPUS if 'opus' in name else UP}. {ALWAYS}{LONG_CHAT}"


def running(data):
    """What this session last ran on, then the check. Silent check when nobody can switch."""
    last = records().get(data.get("session_id"))
    last = last if isinstance(last, dict) else {}
    model = last.get("model") if isinstance(last.get("model"), str) else None
    parts = [p for p in (model, f"{last['effort']} effort" if last.get("effort") else None) if p]
    note = f" This session last ran on {', '.join(parts)}; the user may have switched since." if parts else ""
    # A prompt that starts with a tag is an automated event, not a person.
    if os.environ.get("TOKEN_SAVER_UNATTENDED") == "1" or str(data.get("prompt") or "").lstrip().startswith("<"):
        return note
    return f"{note} Check before starting. {check(model)}"


def nudge(numbers, session):
    """Feedback from the Stop hook: firmer wording after two replies in a row ran over."""
    streak = numbers["streaks"].get(str(session))
    if not isinstance(streak, int) or streak < 2:
        return ""
    return (f" The last {streak} replies in this session ran over the limit: "
            "put the answer in the first line and cut the rest.")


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
        remember(data)
        model = data.get("model")
        advice = MODELS + (f" You are running on {model}." if isinstance(model, str) else "")
        change = f'When the user changes a saved length, or picks one in more than one word, save it with python3 "{SCRIPT}" set short|medium|long.'
        if length:
            context("SessionStart", f"{rule(length)} {change} {advice} Follow the token-saver skill.")
        else:
            context("SessionStart", (
                "token-saver: no reply length is saved. Before your first answer, ask the user once, in plain text: "
                "Short (300), medium (600) or long (1200 characters)? Reply with one word. That one word reply "
                "is saved for you, so run no command for it. If nobody can answer, use medium "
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
            context("UserPromptSubmit", rule(length) + nudge(numbers, session) + running(data))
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
        streaks = numbers["streaks"]
        streak = streaks.pop(str(session), 0)
        streak = streak if isinstance(streak, int) else 0
        streaks[str(session)] = streak + 1 if over else 0
        numbers.update(replies=numbers["replies"] + 1, over=numbers["over"] + over,
                       characters=numbers["characters"] + count,
                       streaks=dict(list(streaks.items())[-20:]))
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
