#!/usr/bin/env python3
"""Build dist/token-saver.zip: one folder that Claude Code can install and claude.ai can upload."""
import json
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = [
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    "hooks/hooks.json",
    "scripts/token_saver.py",
    "skills/token-saver/SKILL.md",
    "INSTALL.md",
    "README.md",
    "LICENSE",
]


def main():
    with open(os.path.join(ROOT, ".claude-plugin", "plugin.json")) as f:
        version = json.load(f)["version"]
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    target = os.path.join(ROOT, "dist", "token-saver.zip")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            z.write(os.path.join(ROOT, name), "token-saver/" + name)
        # claude.ai looks for the skill file at the top of the folder.
        z.write(os.path.join(ROOT, "skills", "token-saver", "SKILL.md"), "token-saver/SKILL.md")
    print(f"{target} (version {version}, {os.path.getsize(target)} bytes)")


if __name__ == "__main__":
    main()
