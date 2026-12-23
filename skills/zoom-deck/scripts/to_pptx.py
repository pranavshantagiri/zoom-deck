#!/usr/bin/env python3
"""Turn a zoom deck into a real PowerPoint file.

    python to_pptx.py FOLDER_OR_DECK.JSON [-o deck.pptx] [--heading "Font"] [--body "Font"]

Every stop becomes a slide with real, editable text, pictures, links and speaker notes. One picture of the whole
canvas sits behind them, cropped to each stop, and the Morph transition turns the change of crop into a camera
flight. PowerPoint 2019, 2021 and Microsoft 365 play it; older versions and other apps show a fade.

Needs: pip install python-pptx pillow. A canvas drawn as SVG or with decor also needs Chrome or Edge to photograph it.
"""
import argparse
import base64
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assemble  # noqa: E402
import build  # noqa: E402

try:
    from lxml import etree
    from PIL import Image, ImageFont
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.dml import MSO_THEME_COLOR
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml import parse_xml
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Pt
except ImportError as e:
    sys.exit(f"error {e.name} is missing. Run: python -m pip install python-pptx pillow")

UNIT = 12192000 / 1600  # EMU per board unit; a slide is one 1600 x 900 board
PT = .6                 # points per board unit
A, P = "http://schemas.openxmlformats.org/drawingml/2006/main", "http://schemas.openxmlformats.org/presentationml/2006/main"
ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
MORPH = """<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:p="%s">
<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">
<p:transition spd="slow" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" p14:dur="%d"><p159:morph option="byObject"/></p:transition></mc:Choice>
<mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>"""


def browser():
    names = [os.environ.get("CHROME_PATH"), shutil.which("chrome"), shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("msedge")]
    for root in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if root:
            names += [f"{root}/Google/Chrome/Application/chrome.exe", f"{root}/Microsoft/Edge/Application/msedge.exe"]
    names += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    return next((n for n in names if n and Path(n).is_file()), None)


def photograph(html, w, h):
    """A picture of some HTML, taken with an installed browser."""
    exe = browser()
    if not exe:
        raise RuntimeError("Chrome or Edge is needed to turn SVG art into slides; set CHROME_PATH if it is somewhere unusual")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page, shot = Path(tmp) / "page.html", Path(tmp) / "shot.png"
        page.write_text(html, encoding="utf-8")
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000", f"--user-data-dir={tmp}/profile",
                        f"--window-size={round(w)},{round(h)}", f"--screenshot={shot}", page.as_uri()], capture_output=True, timeout=90)
        if not shot.is_file():
            raise RuntimeError("the browser could not photograph the canvas")
        return Image.open(io.BytesIO(shot.read_bytes())).convert("RGBA")


def raw(uri):
    return base64.b64decode(uri.split(",", 1)[1])


FACES = {"Arial Black": "ariblk", "Arial": "arialbd", "Segoe UI": "segoeuib", "Georgia": "georgiab", "Calibri": "calibrib", "Cambria": "cambriab",
         "Trebuchet MS": "trebucbd", "Verdana": "verdanab", "Palatino Linotype": "palab", "Bahnschrift": "bahnschrift", "Century Gothic": "GOTHICB", "Franklin Gothic Medium": "framd", "Impact": "impact"}


def wrapped(text, face, size, width):
    """How many lines a heading takes in its PowerPoint font, which is often wider than the web one."""
    try:
        font = ImageFont.truetype(FACES[face] + ".ttf", 100)
        measure = lambda t: font.getlength(t) * size / 100
    except (KeyError, OSError):
        measure = lambda t: len(t) * size * .62
    lines, line = 1, ""
    for word in text.split():
        if line and measure(f"{line} {word}") > width * .98:
            lines, line = lines + 1, word
        else:
            line = f"{line} {word}".strip()
    return lines


class Slides:
    def __init__(self, deck, heading=None, body=None):
        self.deck, self.d, self.c = deck, deck.data, deck.colours
        self.world = self.d["world"]
        self.heading = heading or self.font("display")
        self.body = body or self.font("body")
        self.frames = {f["id"]: f for f in self.d["frames"]}
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = 12192000, 6858000
        self.prs.core_properties.title = self.d["title"]
        self.prs.core_properties.author = self.prs.core_properties.last_modified_by = ""
        self.theme()
        self.cache = {}
        self.sky = self.canvas()

    def font(self, role):
        """The first font of the theme that an Office computer has; an embedded web font can't go in a .pptx."""
        names = [n.strip().strip('"') for n in self.c[role].split(",")]
        ships = {"Georgia", "Palatino Linotype", "Segoe UI", "Arial", "Calibri", "Cambria", "Bahnschrift", "Century Gothic", "Franklin Gothic Medium", "Trebuchet MS", "Verdana", "Impact"}
        return next((n for n in names if n in ships), "Segoe UI")

    def theme(self):
        """Put the deck's colours and fonts in the file's theme, so PowerPoint's own pickers offer them."""
        part = next(r.target_part for r in self.prs.slide_master.part.rels.values() if r.reltype.endswith("/theme"))
        root = etree.fromstring(part.blob)
        c = self.c
        colours = dict(dk1=c["ink"], lt1=c["bg"], dk2=c["panelInk"], lt2=c["panel"], accent1=c["accent"], hlink=c["accent"], folHlink=c["accent"])
        for name, value in colours.items():
            node = root.find(f".//{{{A}}}clrScheme/{{{A}}}{name}")
            for child in list(node):
                node.remove(child)
            etree.SubElement(node, f"{{{A}}}srgbClr").set("val", value.lstrip("#"))
        for name, face in (("majorFont", self.heading), ("minorFont", self.body)):
            root.find(f".//{{{A}}}{name}/{{{A}}}latin").set("typeface", face)
        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    def canvas(self):
        """The whole canvas as one picture: 6400 pixels wide, or 8192 for a canvas larger than that."""
        self.most = 8192 if self.world["w"] > 6400 else 6400
        w, h, src = self.world["w"], self.world["h"], self.world.get("background")
        uri = self.deck.assets.get(src, "") if src else ""
        if src and not self.world.get("decor") and "svg" not in uri[:20]:
            im = Image.open(io.BytesIO(raw(uri))).convert("RGB")
            if abs(im.width / im.height - w / h) > .002:
                im = im.resize((im.width, round(im.width * h / w)))
        elif src or self.world.get("decor"):
            k = min(1, self.most / w)
            tags = f'<img src="{uri}" style="left:0;top:0;width:{w * k}px;height:{h * k}px">' if src else ""
            for o in self.world.get("decor", []):
                tags += f'<img src="{self.deck.assets[o["src"]]}" style="left:{o["x"] * k}px;top:{o["y"] * k}px;width:{o["w"] * k}px">'
            shot = photograph(f'<style>*{{margin:0}}body{{background:{self.c["bg"]};overflow:hidden}}img{{position:absolute}}</style>{tags}', w * k, h * k)
            im = shot.convert("RGB")
        else:
            return None
        if im.width > self.most:
            im = im.resize((self.most, round(self.most * im.height / im.width)), Image.LANCZOS)
        self.sharp = im.width / w  # picture pixels for each canvas unit
        out = io.BytesIO()
        im.save(out, "JPEG", quality=88, subsampling=0)
        return out.getvalue()

    def picture_bytes(self, src, w, h=None):
        """PowerPoint-safe PNG or JPEG bytes and the picture's shape. SVG is drawn at twice its size on the slide."""
        key = src, round(w), round(h or 0)
        if key not in self.cache:
            uri = self.deck.assets[src]
            if "svg" in uri[:20]:
                body = raw(uri).decode("utf-8", "replace")
                box = re.search(r'viewBox="\s*[-\d.]+[ ,]+[-\d.]+[ ,]+([\d.]+)[ ,]+([\d.]+)', body)
                ratio = float(box[2]) / float(box[1]) if box else 1
                im = photograph(f'<style>*{{margin:0}}body{{overflow:hidden}}img{{width:{w * 2}px;height:{w * 2 * ratio}px;display:block}}</style><img src="{uri}">', w * 2, w * 2 * ratio)
            else:
                im = Image.open(io.BytesIO(raw(uri)))
            out = io.BytesIO()
            im.save(out, "PNG") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB").save(out, "JPEG", quality=90)
            self.cache[key] = out.getvalue(), im.height / im.width
        return self.cache[key]

    # ---- one slide
    def build(self):
        layout = next(l for l in self.prs.slide_layouts if l.name == "Title Only")
        for ph in list(layout.placeholders):
            if ph.placeholder_format.type is not None and ph.placeholder_format.idx >= 10:
                ph._element.getparent().remove(ph._element)
        self.first, jumps = {}, []
        before = None
        for stop in self.d["path"]:
            s = self.prs.slides.add_slide(layout)
            self.first.setdefault(stop, s)
            f = self.frames.get(stop)
            view = (f["x"], f["y"], f["w"], f["w"] * 9 / 16) if f else self.wide()
            self.backdrop(s, view)
            steps, now = {}, None
            if f and f.get("close") and view[2] * self.sharp < 1300:
                now = self.close_up(s, f)
            if f:
                self.stop(s, f, steps, jumps)
            else:
                self.overview(s)
            s.notes_slide.notes_text_frame.text = (f.get("notes", "") if f else self.d.get("notes", "")) or ""
            self.transition(s, before, view)
            if steps or now:
                self.reveal(s, steps, now)
            before = view
        for shape, target in jumps:
            if target in self.first:
                shape.click_action.target_slide = self.first[target]
        return self.prs

    def close_up(self, s, f):
        """A sharp picture of this stop, swapped in the moment the camera has landed on the soft one."""
        data, _ = self.picture_bytes(f["close"], 1600, 900)
        pic = s.shapes.add_picture(io.BytesIO(data), 0, 0, 12192000, 6858000)
        pic.name = f"!!close {f['id']}"
        pic._element.nvPicPr.cNvPr.set("descr", "")
        s.shapes._spTree.remove(pic._element)
        s.shapes._spTree.insert(3 if self.sky else 2, pic._element)
        return pic.shape_id

    def wide(self):
        w, h = self.world["w"], self.world["h"]
        if w / h > 16 / 9:
            return 0, (h - w * 9 / 16) / 2, w, w * 9 / 16
        return (w - h * 16 / 9) / 2, 0, h * 16 / 9, h

    def backdrop(self, s, view):
        s.background.fill.solid()
        s.background.fill.fore_color.theme_color = MSO_THEME_COLOR.BACKGROUND_1
        if not self.sky:
            return
        x, y, w, h = view
        W, H = self.world["w"], self.world["h"]
        # Only the part of the view that is on the canvas gets a picture; the slide's own colour fills the rest.
        l, t, r, b = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        k = 12192000 / w
        pic = s.shapes.add_picture(io.BytesIO(self.sky), round((l - x) * k), round((t - y) * k), round((r - l) * k), round((b - t) * k))
        pic.crop_left, pic.crop_top, pic.crop_right, pic.crop_bottom = l / W, t / H, 1 - r / W, 1 - b / H
        pic.name = "!!canvas"  # the same name on every slide tells Morph that it is one object
        pic._element.nvPicPr.cNvPr.set("descr", "")
        s.shapes._spTree.remove(pic._element)
        s.shapes._spTree.insert(2, pic._element)

    def overview(self, s):
        title = s.shapes.title
        title.text_frame.text = self.d["title"]
        self.put(title, 0, -140, 1600, 100)  # read out and listed, but not shown over the picture
        ox, oy, ow, _ = self.wide()
        for f in self.d["frames"]:
            t = f.get("titleBox", {})
            size = self.title_size(f) * f["w"] / ow * PT
            if f.get("hideTitle") or size < 7:
                continue
            k, j = f["w"] / ow, 1600 / ow
            box = s.shapes.add_textbox(0, 0, 10, 10)
            self.put(box, (f["x"] - ox) * j + t.get("x", 90) * k, (f["y"] - oy) * j + t.get("y", 70) * k, t.get("w", 1420) * k, size / PT * 1.3)
            self.words(box, [f["title"]], size / PT, f.get("ink"), t.get("align"), heading=True)
            box.name = f"!!title {f['id']}"

    def title_size(self, f):
        """The title's size, reduced if the PowerPoint font would push it onto what is below."""
        t = f.get("titleBox", {})
        x, y, w, size = t.get("x", 90), t.get("y", 70), t.get("w", 1420), t.get("size", 92)
        below = [e["y"] for e in f.get("elements", []) if e["y"] > y + size * .5 and e["x"] < x + w and e["x"] + e["w"] > x]
        room = min(below, default=900) - y
        for smaller in (1, .95, .9, .85, .8, .75, .7, .65, .6):
            if wrapped(f["title"], self.heading, size * smaller, w) * size * smaller * 1.12 <= room:
                return size * smaller
        return size * .6

    def stop(self, s, f, steps, jumps):
        t = f.get("titleBox", {})
        title = s.shapes.title
        size = self.title_size(f)
        self.put(title, t.get("x", 90), t.get("y", 70) if f.get("hideTitle") in (None, False, "away") else -200, t.get("w", 1420), size * 1.25)
        self.words(title, [f["title"]], size, None if f.get("panel") else f.get("ink"), t.get("align"), heading=True, panel=f.get("panel"))
        title.name = f"!!title {f['id']}"
        if f.get("panel"):
            sheet = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, 12192000, 6858000)
            self.solid(sheet, MSO_THEME_COLOR.BACKGROUND_2)
            sheet.name = "Sheet"
            s.shapes._spTree.remove(sheet._element)
            s.shapes._spTree.insert(sum(x.name.startswith(("!!canvas", "!!close")) for x in s.shapes) + 2, sheet._element)
        for e in f.get("elements", []):
            made = [m for m in getattr(self, "add_" + e["type"])(s, e, f) if m is not None]
            for m in made:
                m.rotation = e.get("rotate", 0)
                if e.get("goto"):
                    jumps.append((m, e["goto"]))
                if e.get("step"):
                    steps.setdefault(e["step"], []).append(m.shape_id)

    @staticmethod
    def put(shape, x, y, w, h):
        shape.left, shape.top, shape.width, shape.height = (Emu(round(v * UNIT)) for v in (x, y, w, h))

    @staticmethod
    def solid(shape, colour, line=None):
        shape.fill.solid()
        shape.fill.fore_color.theme_color = colour
        shape.shadow.inherit = False
        if line:
            shape.line.color.theme_color = line
            shape.line.width = Pt(2.25)
        else:
            shape.line.fill.background()

    def words(self, shape, paragraphs, size, ink=None, align=None, heading=False, panel=False, bold=False, bullets=False, more=False, gap=0, colour=None):
        tf = shape.text_frame
        tf.word_wrap = True
        if not more:
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.vertical_anchor = MSO_ANCHOR.TOP
        for n, text in enumerate(paragraphs):
            p = tf.paragraphs[0] if n == 0 and not more else tf.add_paragraph()
            p.alignment = ALIGN[align or "left"]
            p.line_spacing = .92 if heading else 1.08
            p.space_after = Pt(gap * PT)
            pr = p._p.get_or_add_pPr()
            if bullets:
                pr.set("marL", str(round(size * 1.1 * UNIT)))
                pr.set("indent", str(-round(size * 1.1 * UNIT)))
                pr.append(parse_xml(f'<a:buClr xmlns:a="{A}"><a:schemeClr val="accent1"/></a:buClr>'))
                pr.append(parse_xml(f'<a:buFont xmlns:a="{A}" typeface="Arial"/>'))
                pr.append(parse_xml(f'<a:buChar xmlns:a="{A}" char="&#8226;"/>'))
            else:
                pr.append(parse_xml(f'<a:buNone xmlns:a="{A}"/>'))
            for i, bit in enumerate(str(text).split("**")):
                if not bit:
                    continue
                run = p.add_run()
                run.text = bit
                run.font.size = Pt(round(size * PT * 2) / 2)
                run.font.bold = bool((heading and self.heading not in ("Impact", "Arial Black")) or bold or i % 2)
                rpr = run._r.get_or_add_rPr()
                rpr.append(parse_xml(f'<a:latin xmlns:a="{A}" typeface="{"+mj-lt" if heading else "+mn-lt"}"/>'))
                if ink:
                    run.font.color.rgb = RGBColor.from_string(ink.lstrip("#").upper())
                else:
                    run.font.color.theme_color = colour or (MSO_THEME_COLOR.TEXT_2 if panel else MSO_THEME_COLOR.TEXT_1)

    def lines(self, text, w, size):
        """How many lines some text needs, generously."""
        per = max(1, w / (size * .5))
        return sum(max(1, -(-len(p.replace("**", "")) // per)) for p in str(text).split("\n"))

    def pad(self, s, e, h, f):
        """The solid panel behind backed text."""
        shape = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if self.deck.cards != "outlined" else MSO_SHAPE.RECTANGLE, 0, 0, 10, 10)
        self.put(shape, e["x"], e["y"], e["w"], h + 56)
        if self.deck.cards != "outlined":
            shape.adjustments[0] = min(.5, 20 / min(e["w"], h + 56))
        self.solid(shape, MSO_THEME_COLOR.BACKGROUND_2, MSO_THEME_COLOR.TEXT_2 if self.deck.cards == "outlined" else None)
        return shape

    def plain_or_backed(self, s, e, f, h):
        if e.get("backed"):
            shape = self.pad(s, e, h, f)
        else:
            shape = s.shapes.add_textbox(0, 0, 10, 10)
            self.put(shape, e["x"], e["y"], e["w"], h)
        return shape, dict(panel=e.get("backed") or f.get("panel"), ink=None if e.get("backed") or f.get("panel") else f.get("ink"))

    def inset(self, shape, x=34, y=26):
        tf = shape.text_frame
        tf.margin_left = tf.margin_right = Emu(round(x * UNIT))
        tf.margin_top = tf.margin_bottom = Emu(round(y * UNIT))

    def add_text(self, s, e, f):
        size = e.get("size", 36)
        if e.get("goto"):
            w = min(e["w"], len(e["text"].replace("**", "")) * size * .56 + 60)
            shape = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, 0, 0, 10, 10)
            self.put(shape, e["x"], e["y"], w, size * 1.42 + 36)
            shape.adjustments[0] = .5
            self.solid(shape, MSO_THEME_COLOR.ACCENT_1)
            self.words(shape, [e["text"]], size, self.c["accentInk"], "center", bold=True)
            shape.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        else:
            shape, how = self.plain_or_backed(s, e, f, self.lines(e["text"], e["w"], size) * size * 1.42)
            self.words(shape, e["text"].split("\n"), size, align=e.get("align"), gap=size * .5, **how)
            if e.get("backed"):
                self.inset(shape)
        shape.name = "Text"
        return [shape]

    def add_list(self, s, e, f):
        size = e.get("size", 36)
        shape, how = self.plain_or_backed(s, e, f, sum(self.lines(i, e["w"] - size, size) for i in e["items"]) * size * 1.85)
        self.words(shape, e["items"], size, bullets=True, gap=size * .4, **how)
        if e.get("backed"):
            self.inset(shape)
        shape.name = "List"
        return [shape]

    def add_stat(self, s, e, f):
        shape, how = self.plain_or_backed(s, e, f, 170 + self.lines(e["label"], e["w"], 34) * 46)
        self.words(shape, [e["value"]], 150, align=e.get("align"), heading=True, **how)
        self.words(shape, [e["label"]], 34, align=e.get("align"), more=True, **how)
        if e.get("backed"):
            self.inset(shape)
        shape.name = "Figure"
        return [shape]

    def add_image(self, s, e, f):
        w, frame = e["w"], e.get("style") == "photo"
        data, ratio = self.picture_bytes(e["src"], w, e.get("h"))
        out, x, y = [], e["x"], e["y"]
        h = e.get("h") or w * ratio
        if frame:
            card = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, 10, 10)
            inner = w - 36
            self.put(card, x, y, w, inner * ratio + 82)
            card.fill.solid()
            card.fill.fore_color.rgb = RGBColor(255, 255, 255)
            card.line.fill.background()
            card.name = "Photo frame"
            out.append(card)
            x, y, w, h = x + 18, y + 18, inner, inner * ratio
        pic = s.shapes.add_picture(io.BytesIO(data), 0, 0, 10, 10)
        self.put(pic, x, y, w, h)
        cut = 1 - (h / w) / ratio if ratio > h / w else 0  # fill the box, cropping the longer side
        side = 1 - ratio / (h / w) if ratio < h / w else 0
        pic.crop_top = pic.crop_bottom = cut / 2
        pic.crop_left = pic.crop_right = side / 2
        if e.get("style") == "round":
            pic.auto_shape_type = MSO_SHAPE.OVAL
        pic._element.nvPicPr.cNvPr.set("descr", e["alt"])
        pic.name = "Picture"
        out.append(pic)
        if e.get("caption"):
            box = s.shapes.add_textbox(0, 0, 10, 10)
            self.put(box, x, y + h + 12, w, 40)
            self.words(box, [e["caption"]], 26, "#222222" if frame else f.get("ink"), "center" if frame else None)
            box.name = "Caption"
            out.append(box)
        return out

    def add_card(self, s, e, f):
        plain, w = self.deck.cards == "plain", e["w"]
        big, small = (46, 34) if plain else (38, 30)
        pad = 0 if plain else 32
        out, top = [], 0
        if e.get("src"):
            data, ratio = self.picture_bytes(e["src"], w)
            top = w * ratio
        inner = w - 2 * pad
        text = (self.lines(e["title"], inner, big) * big * 1.2 + 8 if e.get("title") else 0) + (self.lines(e["text"], inner, small) * small * 1.42 if e.get("text") else 0)
        h = top + text + (20 if plain and top else 0) + (0 if plain else 58)
        if plain:
            shape = s.shapes.add_textbox(0, 0, 10, 10)
            how = dict(ink=None if f.get("panel") else f.get("ink"), panel=f.get("panel"))
            self.put(shape, e["x"], e["y"] + top + (20 if top else 0), w, text)
        else:
            shape = self.pad(s, {**e}, h - 56, f)
            how = dict(panel=True)
        if e.get("title"):
            self.words(shape, [e["title"]], big, heading=True, gap=8, **how)
        if e.get("text"):
            self.words(shape, e["text"].split("\n"), small, more=bool(e.get("title")), **how)
        if not plain:
            self.inset(shape, 32, 28)
            shape.text_frame.margin_top = Emu(round((top + 28) * UNIT))
        shape.name = "Card"
        out.append(shape)
        if e.get("src"):
            pic = s.shapes.add_picture(io.BytesIO(data), 0, 0, 10, 10)
            self.put(pic, e["x"], e["y"], w, top)
            pic._element.nvPicPr.cNvPr.set("descr", e["alt"])
            pic.name = "Picture"
            out.append(pic)
        return out

    # ---- movement
    def transition(self, s, before, view):
        gap = 1200
        if before:  # longer trips and deeper dives take longer
            far = abs(before[0] + before[2] / 2 - view[0] - view[2] / 2) / max(before[2], view[2])
            deep = max(before[2] / view[2], view[2] / before[2])
            gap = round(min(2600, 1100 + 500 * far + 130 * deep) / self.d.get("speed", 1))
        tag = parse_xml(MORPH % (P, gap))
        after = s._element.find(qn("p:clrMapOvr"))
        after.addnext(tag) if after is not None else s._element.append(tag)

    @staticmethod
    def reveal(s, steps, now=None):
        """Fade each step's shapes in, one click per step. `now` is a shape that appears by itself on landing."""
        n = [2]

        def new():
            n[0] += 1
            return n[0]
        clicks = ""
        if now:
            clicks = (f'<p:par><p:cTn id="{new()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst><p:par><p:cTn id="{new()}" fill="hold">'
                      f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="{new()}" presetID="1" presetClass="entr" presetSubtype="0" fill="hold" nodeType="afterEffect"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
                      f'<p:childTnLst><p:set><p:cBhvr><p:cTn id="{new()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{now}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
                      f'</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
        for step in sorted(steps):
            shapes = ""
            for i, sid in enumerate(steps[step]):
                shapes += (f'<p:par><p:cTn id="{new()}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" {"grpId=" + chr(34) + "0" + chr(34)} '
                           f'nodeType="{"clickEffect" if i == 0 else "withEffect"}"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                           f'<p:set><p:cBhvr><p:cTn id="{new()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>'
                           f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
                           f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{new()}" dur="500"/><p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
                           f'</p:childTnLst></p:cTn></p:par>')
            clicks += (f'<p:par><p:cTn id="{new()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="{new()}" fill="hold">'
                       f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{shapes}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
        pics = {e.get("id") for e in s._element.iter(qn("p:cNvPr")) if e.getparent().tag == qn("p:nvPicPr")}
        builds = "".join(f'<p:bldP spid="{sid}" grpId="0" animBg="1"/>' for step in steps.values() for sid in step if str(sid) not in pics)
        s._element.append(parse_xml(
            f'<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek">'
            f'<p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{clicks}</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
            f'{"<p:bldLst>" + builds + "</p:bldLst>" if builds else ""}</p:timing>'))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", type=Path, help="the deck's folder, map.json or deck.json")
    ap.add_argument("-o", "--out", type=Path, help="output file (default: deck.pptx beside the deck)")
    ap.add_argument("--heading", help="heading font (one that the presenter's computer has)")
    ap.add_argument("--body", help="body font")
    args = ap.parse_args(argv)
    folder = args.project if args.project.is_dir() else args.project.parent
    split = (folder / "map.json").is_file() and args.project.name != "deck.json"
    deck = assemble.Assembled(folder) if split else build.Deck(args.project if args.project.is_file() else folder / "deck.json")
    for e in deck.errors:
        print("error", e)
    if deck.errors:
        return 1
    out = args.out or folder / "deck.pptx"
    try:
        slides = Slides(deck, args.heading, args.body)
        slides.build().save(str(out))
    except (OSError, RuntimeError, subprocess.SubprocessError) as e:
        print("error", e)
        return 1
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB, {len(deck.data['path'])} slides, {slides.heading} and {slides.body})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
