#!/usr/bin/env python3
"""Turn a deck.json into one self-contained zooming presentation.

    python build.py deck.json              writes deck.html next to deck.json
    python build.py deck.json -o talk.html
    python build.py deck.json --check      only reports problems

Needs Python 3.8+ and nothing else. Errors stop the build; warnings do not.
"""
import argparse
import base64
import html
import json
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "template.html"
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".gif": "image/gif"}
SANS = '"Segoe UI Variable Display","Avenir Next",Avenir,"Segoe UI",system-ui,sans-serif'
SERIF = '"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif'
THEMES = {
    "paper": dict(bg="#f2efe8", ink="#1d2321", panel="#ffffff", panelInk="#1d2321", accent="#c2401c", display=SERIF, body=SANS),
    "night": dict(bg="#12151f", ink="#eef0f7", panel="#1e2332", panelInk="#eef0f7", accent="#ffc24b", display=SANS, body=SANS),
    "sky": dict(bg="#bfe3f2", ink="#0d2b45", panel="#ffffff", panelInk="#0d2b45", accent="#e4572e", display=SANS, body=SANS),
    "chalk": dict(bg="#24463c", ink="#f5f3e7", panel="#f5f3e7", panelInk="#1c352d", accent="#f2b84b", display=SERIF, body=SANS),
}
FRAME_KEYS = {"id", "title", "x", "y", "w", "panel", "ink", "hideTitle", "titleBox", "elements", "notes", "close"}
COMMON = {"type", "x", "y", "w", "enter", "step", "rotate", "goto"}
ELEMENTS = {  # type: (required, optional)
    "text": ({"text"}, {"size", "align", "backed"}),
    "card": (set(), {"title", "text", "src", "alt"}),
    "image": ({"src", "alt"}, {"h", "style", "caption", "motion"}),
    "stat": ({"value", "label"}, {"align", "backed"}),
    "list": ({"items"}, {"size", "backed"}),
}
ENTER = {"up", "left", "right", "pop", "drop", "fade"}
MOTION = {"float", "pulse", "spin"}
STYLE = {"photo", "round"}
TOP = {"title", "lang", "theme", "world", "frames", "path", "trail", "speed", "notes"}


def luminance(hex_colour):
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + .05) / (lo + .05)


class Deck:
    def __init__(self, path):
        self.dir = path.resolve().parent
        self.errors, self.warnings, self.assets = [], [], {}
        try:
            self.data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            self.data = None
            self.errors.append(f"cannot read {path.name}: {e}")
            return
        if not isinstance(self.data, dict):
            self.data = None
            self.errors.append("the deck must be a JSON object")
            return
        try:
            self.check()
        except (TypeError, AttributeError, KeyError) as e:
            self.errors.append(f"the deck has a value of the wrong kind: {e!r}")

    def err(self, where, message):
        self.errors.append(f"{where}: {message}")

    def warn(self, where, message):
        self.warnings.append(f"{where}: {message}")

    def unknown(self, where, obj, allowed):
        for k in sorted(set(obj) - allowed):
            self.err(where, f'unknown key "{k}" (allowed: {", ".join(sorted(allowed))})')

    def numbers(self, where, obj, keys):
        ok = True
        for k in keys:
            v = obj.get(k)
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                self.err(where, f'"{k}" must be a number')
                ok = False
        if ok and "w" in keys and obj["w"] <= 0:
            self.err(where, '"w" must be more than 0')
            ok = False
        return ok

    def one_of(self, where, obj, key, allowed):
        if key in obj and obj[key] not in allowed:
            self.err(where, f'"{key}" is "{obj[key]}", use one of {", ".join(sorted(allowed))}')

    def embed(self, where, src, kinds=MIME):
        """Read a local file into a data URI. Remote files would break offline use."""
        if not isinstance(src, str) or not src:
            return self.err(where, "needs a file path")
        if re.match(r"[a-z][a-z0-9+.-]+:|//", src, re.I):
            return self.err(where, f"{src} is not a local file; save it beside the deck first")
        p = (self.dir / src).resolve()
        if self.dir not in p.parents:
            return self.err(where, f"{src} is outside the deck's folder")
        if p.suffix.lower() not in kinds:
            return self.err(where, f"{src}: use {', '.join(kinds)}")
        if not p.is_file():
            return self.err(where, f"{src} does not exist")
        if src not in self.assets:
            raw = p.read_bytes()
            if len(raw) > 2_000_000:
                self.warn(where, f"{src} is {len(raw) / 1e6:.1f} MB; shrink it so the deck stays smooth")
            self.assets[src] = f"data:{kinds[p.suffix.lower()]};base64,{base64.b64encode(raw).decode()}"
        return self.assets[src]

    def check(self):
        d = self.data
        self.unknown("deck", d, TOP)
        if not d.get("title"):
            self.err("deck", 'needs a "title"')
        self.theme()
        world = d.get("world") or {}
        self.unknown("world", world, {"w", "h", "background", "decor"})
        if not self.numbers("world", world, ("w", "h")):
            return
        if world.get("background"):
            self.embed("world", world["background"])
        for i, o in enumerate(world.get("decor", []), 1):
            where = f"decor {i}"
            self.unknown(where, o, {"src", "x", "y", "w", "motion"})
            self.numbers(where, o, ("x", "y", "w"))
            self.one_of(where, o, "motion", MOTION)
            self.embed(where, o.get("src"))
        frames = d.get("frames") or []
        if not frames:
            return self.err("deck", "needs at least one frame")
        ids = [f.get("id") for f in frames]
        for i, f in enumerate(frames, 1):
            self.frame(f, f'frame "{f.get("id") or i}"', world, ids)
        if self.errors:
            return
        self.arrangement(frames)
        path = d.setdefault("path", ["overview", *ids, "overview"])
        for p in path:
            if p != "overview" and p not in ids:
                self.err("path", f'"{p}" is not a frame id or "overview"')
        if not path:
            self.err("path", "is empty")
        for i in ids:
            if i not in path and not any(e.get("goto") == i for f in frames for e in f.get("elements", [])):
                self.warn(f'frame "{i}"', "is not in the path and nothing links to it")

    def theme(self):
        t = self.data.get("theme", "paper")
        t = {"preset": t} if isinstance(t, str) else dict(t)
        name = t.pop("preset", "paper")
        if name not in THEMES:
            self.err("theme", f'"{name}" is not a preset ({", ".join(THEMES)})')
            name = "paper"
        self.cards = t.pop("cards", "soft")
        if self.cards not in ("soft", "outlined", "plain"):
            self.err("theme", f'"cards" is "{self.cards}", use soft, outlined or plain')
        files = {k: t.pop(k) for k in ("displayFile", "bodyFile") if k in t}
        self.unknown("theme", t, set(THEMES["paper"]) | {"preset", "cards", "displayFile", "bodyFile"})
        self.colours = {**THEMES[name], **{k: v for k, v in t.items() if k in THEMES["paper"]}}
        self.fonts = ""
        for key, src in files.items():
            uri = self.embed("theme", src, {".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf"})
            self.assets.pop(src, None)
            if uri:
                role = key[:-4]
                self.fonts += f'@font-face{{font-family:"deck-{role}";src:url({uri});font-weight:100 900}}\n'
                self.colours[role] = f'"deck-{role}",' + self.colours[role]
        for k, v in self.colours.items():
            if k in ("display", "body"):
                if re.search(r"[;{}<>]", v):
                    self.err("theme", f'"{k}" must be a plain font list')
            elif not re.fullmatch(r"#[0-9a-fA-F]{6}", str(v)):
                return self.err("theme", f'"{k}" must be a colour like #1d2321')
        c = self.colours
        for a, b in (("ink", "bg"), ("panelInk", "panel")):
            if contrast(c[a], c[b]) < 4.5:
                self.warn("theme", f"{a} on {b} is hard to read (contrast {contrast(c[a], c[b]):.1f}, aim for 4.5)")
        c["accentInk"] = "#ffffff" if contrast("#ffffff", c["accent"]) >= contrast("#111111", c["accent"]) else "#111111"

    def frame(self, f, where, world, ids):
        self.unknown(where, f, FRAME_KEYS)
        i = f.get("id")
        if not isinstance(i, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", i) or i == "overview":
            self.err(where, '"id" must be lowercase letters, digits and hyphens, and not "overview"')
        elif ids.count(i) > 1:
            self.err(where, "another frame has the same id")
        if not f.get("title"):
            self.err(where, 'needs a "title" (use "hideTitle": true to hide it)')
        if f.get("hideTitle", False) not in (True, False, "away"):
            self.err(where, '"hideTitle" is true, false or "away"')
        if f.get("close"):
            self.embed(where, f["close"])
        if f.get("ink") and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(f["ink"])):
            self.err(where, '"ink" must be a colour like #1d2321')
        self.unknown(where + " titleBox", f.get("titleBox", {}), {"x", "y", "w", "size", "align"})
        if self.numbers(where, f, ("x", "y", "w")):
            if f["x"] < 0 or f["y"] < 0 or f["x"] + f["w"] > world["w"] or f["y"] + f["w"] * 9 / 16 > world["h"]:
                self.err(where, f'does not fit on the {world["w"]} x {world["h"]} canvas (its height is w x 9/16)')
        els = f.get("elements", [])
        if len(els) > 7:
            self.warn(where, f"has {len(els)} elements; split it or nest a second frame")
        words = len(re.findall(r"\w+", " ".join(str(v) for e in els for k, v in e.items() if k in ("text", "title", "items", "label"))))
        if words > 75:
            self.warn(where, f"has {words} words; people read or listen, not both")
        for n, e in enumerate(els, 1):
            w = f"{where}, element {n}"
            kind = e.get("type")
            if kind not in ELEMENTS:
                self.err(w, f'"type" must be one of {", ".join(ELEMENTS)}')
                continue
            need, extra = ELEMENTS[kind]
            self.unknown(w, e, COMMON | need | extra)
            for k in sorted(need):
                if e.get(k) in (None, "", []):
                    self.err(w, f'a {kind} needs "{k}"')
            if kind == "card" and not (e.get("title") or e.get("text") or e.get("src")):
                self.err(w, "the card is empty")
            if kind == "list" and not isinstance(e.get("items"), list):
                self.err(w, '"items" must be a list')
            self.one_of(w, e, "enter", ENTER)
            self.one_of(w, e, "motion", MOTION)
            self.one_of(w, e, "style", STYLE)
            if self.numbers(w, e, ("x", "y", "w")) and (e["x"] < 0 or e["y"] < 0 or e["x"] + e["w"] > 1600 or e["y"] >= 900):
                self.err(w, "is outside the frame's 1600 x 900 board")
            if not isinstance(e.get("step", 0), int) or e.get("step", 0) < 0:
                self.err(w, '"step" must be 0, 1, 2 ...')
            if "src" in e:
                self.embed(w, e["src"])
                if kind == "card" and not e.get("alt"):
                    self.err(w, 'its picture needs "alt" text')
            if e.get("size", 99) < 26:
                self.warn(w, "text under 26 is too small to read from the back of a room")
            if "goto" in e and e["goto"] != "overview" and e["goto"] not in ids:
                self.err(w, f'"goto" points to "{e["goto"]}", which is not a frame')

    def arrangement(self, frames):
        def box(f):
            return f["x"], f["y"], f["x"] + f["w"], f["y"] + f["w"] * 9 / 16
        for n, a in enumerate(frames):
            for b in frames[n + 1:]:
                big, small = (a, b) if a["w"] >= b["w"] else (b, a)
                p, q = box(big), box(small)
                if not (min(p[2], q[2]) > max(p[0], q[0]) and min(p[3], q[3]) > max(p[1], q[1])):
                    continue
                inside = p[0] <= q[0] and p[1] <= q[1] and p[2] >= q[2] and p[3] >= q[3]
                if not inside and a.get("hideTitle") and b.get("hideTitle"):
                    continue  # nothing of one shows while the camera is at the other
                if not inside:
                    self.warn(f'frames "{a["id"]}" and "{b["id"]}"', "overlap; move them apart or put one fully inside the other")
                elif big["w"] / small["w"] < 3:
                    self.warn(f'frame "{small["id"]}"', f'is nested in "{big["id"]}" but not small enough to feel like a dive (3x to 30x)')
                elif big["w"] / small["w"] > 60:
                    self.warn(f'frame "{small["id"]}"', f'is over 60x smaller than "{big["id"]}"; nobody will see it coming')

    def page(self):
        d = self.data
        world = {k: v for k, v in d["world"].items()}
        payload = dict(title=d["title"], world=world, frames=d["frames"], path=d["path"], trail=bool(d.get("trail")),
                       speed=d.get("speed", 1), notes=d.get("notes", ""), assets=self.assets)
        # "<" is escaped so no text in the deck can close the script element.
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        parts = {"__LANG__": html.escape(d.get("lang", "en"), quote=True), "__TITLE__": html.escape(d["title"]), "__FONTS__": self.fonts, "__CARDS__": self.cards,
                 "__THEME__": ";".join(f"--{k}:{v}" for k, v in self.colours.items()), "__DECK__": text}
        return re.sub("|".join(parts), lambda m: parts[m[0]], TEMPLATE.read_text(encoding="utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build a zooming presentation from a deck.json file.")
    ap.add_argument("deck", type=Path)
    ap.add_argument("-o", "--out", type=Path, help="output file (default: the deck's name with .html)")
    ap.add_argument("--check", action="store_true", help="report problems without writing anything")
    args = ap.parse_args(argv)
    deck = Deck(args.deck)
    for w in deck.warnings:
        print("warning", w)
    for e in deck.errors:
        print("error", e)
    if deck.errors:
        print(f"{len(deck.errors)} error(s). Nothing was written.")
        return 1
    if args.check:
        print(f"ok, {len(deck.warnings)} warning(s)")
        return 0
    out = args.out or args.deck.with_suffix(".html")
    out.write_text(deck.page(), encoding="utf-8", newline="\n") if sys.version_info >= (3, 10) else out.write_bytes(deck.page().encode("utf-8"))
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB, {len(deck.data['frames'])} frames, {len(deck.data['path'])} stops)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
