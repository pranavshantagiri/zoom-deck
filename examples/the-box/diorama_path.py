"""Finds zoom-deck's Blender kit, wherever this example has been copied."""
import sys
from pathlib import Path

for up in Path(__file__).resolve().parents:
    for kit in (up / ".claude/skills/zoom-deck/scripts", up / "skills/zoom-deck/scripts"):
        if (kit / "diorama.py").is_file():
            sys.path.insert(0, str(kit))
