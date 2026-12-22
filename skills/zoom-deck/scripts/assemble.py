#!/usr/bin/env python3
"""Join a deck that several people or agents wrote in pieces, then build it.

    python assemble.py FOLDER                    writes deck.json and deck.html beside map.json
    python assemble.py FOLDER --check            only reports problems
    python assemble.py FOLDER --allow-missing    shows unwritten stops as placeholders

FOLDER holds map.json and stops/<id>/stop.json (or just a deck.json, which is built as it is).
Needs Python 3.8+ and nothing else. Errors stop the build; warnings do not.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

ID = re.compile(r"[a-z0-9][a-z0-9-]*")
PLOT_KEYS = {"id", "x", "y", "w", "point"}
PLACE = {"id", "x", "y", "w"}
STOP_KEYS = build.FRAME_KEYS - PLACE
ON_THE_MAP = ("does not fit", '"x" must', '"y" must', '"w" must', "is nested in", "is over 60x", "is not in the path")


def read(path, name, errors):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        errors.append(f"{name}: cannot read it: {e}")
        return None
    if not isinstance(data, dict):
        errors.append(f"{name}: must hold a JSON object")
        return None
    return data


class Assembled(build.Deck):
    """A build.Deck made from the pieces in memory, with messages that name the piece to fix."""

    def __init__(self, folder, allow_missing=False):
        self.dir = Path(folder).resolve()
        self.errors, self.warnings, self.assets, self.missing = [], [], {}, []
        self.data, self.source = None, ""
        data = self.join(allow_missing)
        if self.errors:
            return
        self.data = data
        self.source = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        try:
            self.check()
        except (TypeError, AttributeError, KeyError, ValueError) as e:
            self.errors.append(f"the deck has a value of the wrong kind: {e!r}")

    def place(self, where, message):
        m = re.match(r'frame "([^"]*)"(.*)', where, re.S)
        if not m:
            return "map.json" if where == "deck" else f"map.json {where}"
        if message.startswith(ON_THE_MAP) and not m[2]:
            return f'map.json plot "{m[1]}"'
        return f"stops/{m[1]}/stop.json{m[2]}"

    def err(self, where, message):
        super().err(self.place(where, message), message)

    def warn(self, where, message):
        super().warn(self.place(where, message), message)

    def join(self, allow_missing):
        errors = self.errors
        data = read(self.dir / "map.json", "map.json", errors)
        if data is None:
            return None
        for k in sorted(set(data) - (build.TOP - {"frames"}) - {"plots"}):
            hint = "; stops are written in stops/<id>/stop.json" if k == "frames" else ""
            errors.append(f'map.json: unknown key "{k}"{hint}')
        plots = data.pop("plots", None)
        if not isinstance(plots, list) or not plots:
            errors.append('map.json: needs a "plots" list with at least one plot')
            return None
        root = self.dir / "stops"
        folders = {p.name for p in root.iterdir() if p.is_dir()} if root.is_dir() else set()
        frames, seen = [], set()
        for n, plot in enumerate(plots, 1):
            if not isinstance(plot, dict):
                errors.append(f"map.json plot {n}: must be a JSON object")
                continue
            i = plot.get("id")
            if not isinstance(i, str) or not ID.fullmatch(i) or i == "overview":
                errors.append(f'map.json plot {n}: "id" must be lowercase letters, digits and hyphens, and not "overview"')
                continue
            where = f'map.json plot "{i}"'
            if i in seen:
                errors.append(f"{where}: another plot has the same id")
                continue
            seen.add(i)
            for k in sorted(set(plot) - PLOT_KEYS):
                errors.append(f'{where}: unknown key "{k}" (allowed: {", ".join(sorted(PLOT_KEYS))})')
            point = plot.get("point")
            if not isinstance(point, str) or not point.strip():
                errors.append(f'{where}: needs a "point", the one thing this stop must say')
            stop = self.stop(i, i in folders)
            if stop is None:
                self.missing.append(i)
                if not allow_missing:
                    errors.append(f"stops/{i}/stop.json: is missing (--allow-missing shows a placeholder)")
                stop = {"title": point}
            frames.append({**{k: plot.get(k) for k in ("id", "x", "y", "w")}, **stop})
        for name in sorted(folders - seen):
            errors.append(f'stops/{name}: map.json has no plot "{name}"')
        data["frames"] = frames
        return data

    def stop(self, i, exists):
        """The stop as frame keys, or None if nobody has written it."""
        folder, name = self.dir / "stops" / i, f"stops/{i}/stop.json"
        if not exists or not (folder / "stop.json").exists():
            return None
        stop = read(folder / "stop.json", name, self.errors)
        if stop is None:
            return {}
        for k in sorted(set(stop) - STOP_KEYS):
            hint = "; the map owns the stop's place" if k in PLACE else f' (allowed: {", ".join(sorted(STOP_KEYS))})'
            self.errors.append(f'{name}: unknown key "{k}"{hint}')
        elements = stop.get("elements", [])
        if not isinstance(elements, list):
            self.errors.append(f'{name}: "elements" must be a list')
            return {}
        for n, e in enumerate(elements, 1):
            if not isinstance(e, dict):
                self.errors.append(f"{name}, element {n}: must be a JSON object")
            elif "src" in e:
                e["src"] = self.picture(folder, e["src"], f"{name}, element {n}")
        return {k: v for k, v in stop.items() if k in STOP_KEYS}

    def picture(self, folder, src, where):
        if not isinstance(src, str) or not src:
            self.errors.append(f'{where}: "src" must be a file name')
        elif re.match(r"[a-z][a-z0-9+.-]*:|[\\/]", src, re.I) or "\\" in src:
            self.errors.append(f'{where}: {src} must be a file in {folder.name}/, written with forward slashes')
        elif folder.resolve() not in (folder / src).resolve().parents:
            self.errors.append(f"{where}: {src} is outside the stop's folder")
        else:
            return (folder / src).resolve().relative_to(self.dir).as_posix()
        return src


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", type=Path, help="the deck's folder, or its map.json")
    ap.add_argument("-o", "--out", type=Path, help="where to write the HTML (default: deck.html beside the map)")
    ap.add_argument("--check", action="store_true", help="report problems without writing anything")
    ap.add_argument("--allow-missing", action="store_true", help="use a placeholder for stops nobody has written")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    folder = args.project if args.project.is_dir() else args.project.parent
    split = (folder / "map.json").is_file()
    if split:
        deck = Assembled(folder, args.allow_missing)
    elif (folder / "deck.json").is_file():
        deck = build.Deck(folder / "deck.json")
    else:
        print(f"error {args.project}: no map.json or deck.json there")
        return 1
    for w in deck.warnings:
        print("warning", w)
    for e in deck.errors:
        print("error", e)
    if deck.errors:
        print(f"{len(deck.errors)} error(s). Nothing was written.")
        return 1
    missing = getattr(deck, "missing", [])
    if missing:
        print(f"placeholders for: {', '.join(missing)}")
    if args.check:
        print(f"ok, {len(deck.data['frames'])} stops, {len(deck.warnings)} warning(s)")
        return 0
    page, out = deck.page().encode("utf-8"), args.out or folder / "deck.html"
    try:
        if split:
            (folder / "deck.json").write_bytes(deck.source.encode("utf-8"))
        out.write_bytes(page)
    except OSError as e:
        print(f"error cannot write: {e}")
        return 1
    print(f"wrote {out} ({len(page) / 1024:.0f} KB, {len(deck.data['frames'])} stops)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
