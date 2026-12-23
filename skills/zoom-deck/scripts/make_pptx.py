#!/usr/bin/env python3
"""Make an ordinary, well-designed PowerPoint file from a slides.json.

    python make_pptx.py slides.json [-o slides.pptx] [--check]

Titles, text, charts and tables are real PowerPoint objects, on a theme and layouts that can be restyled in PowerPoint.
The format is in references/slides-format.md. To make the result fly like a zoom deck, run fly_pptx.py on it.

Needs: python -m pip install python-pptx pillow
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from to_pptx import A, ALIGN, UNIT, wrapped  # noqa: E402  (also reports missing packages)

from lxml import etree  # noqa: E402
from PIL import Image, ImageStat  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.chart.data import CategoryChartData  # noqa: E402
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION, XL_TICK_MARK  # noqa: E402
from pptx.enum.dml import MSO_THEME_COLOR as C  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR  # noqa: E402
from pptx.oxml import parse_xml  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402
from pptx.util import Emu, Pt  # noqa: E402

# bg and ink: content slides. bold and boldInk: cover, section, number and end. accent: the one thing to look at. soft: quiet fills.
STYLES = {
    "signal": dict(bg="#ffffff", ink="#16181d", bold="#d13410", boldInk="#ffffff", accent="#d13410", soft="#d5d8dd", heading="Arial Black", body="Segoe UI"),
    "harbour": dict(bg="#f3f7f8", ink="#0f2b33", bold="#0f2b33", boldInk="#f3f7f8", accent="#d9552b", soft="#bdd0d3", heading="Georgia", body="Segoe UI"),
    "field": dict(bg="#ffffff", ink="#12301f", bold="#ffd23f", boldInk="#12301f", accent="#1c7a46", soft="#cfdcd2", heading="Franklin Gothic Medium", body="Segoe UI"),
    "night": dict(bg="#14162b", ink="#f1f1f8", bold="#5b4be0", boldInk="#ffffff", accent="#ffb84d", soft="#454a78", heading="Trebuchet MS", body="Segoe UI"),
}
KEYS = {  # kind: (needed, optional)
    "cover": ({"title"}, {"text", "image", "alt"}), "section": ({"title"}, {"text", "image", "alt"}), "points": ({"title", "points"}, {"text"}),
    "text": ({"title", "text"}, set()), "columns": ({"title", "columns"}, set()), "steps": ({"title", "steps"}, set()),
    "image": ({"title", "image", "alt"}, {"text", "points"}), "photo": ({"title", "image", "alt"}, {"text"}),
    "number": ({"title", "number"}, {"text", "image", "alt"}), "chart": ({"title", "chart"}, {"text"}), "table": ({"title", "table"}, {"text"}),
    "quote": ({"quote", "by"}, {"title", "image", "alt"}), "end": ({"title"}, {"text", "image", "alt"}),
}
FULL = ("cover", "section", "number", "quote", "end")  # their picture fills the slide, with the words on top
TONES = {"light": ("bg", "ink", C.BACKGROUND_1, C.TEXT_1), "bold": ("bold", "boldInk", C.TEXT_2, C.BACKGROUND_2), "dark": ("ink", "bg", C.TEXT_1, C.BACKGROUND_1)}
CHARTS = {"bar": XL_CHART_TYPE.BAR_CLUSTERED, "column": XL_CHART_TYPE.COLUMN_CLUSTERED, "line": XL_CHART_TYPE.LINE_MARKERS, "pie": XL_CHART_TYPE.PIE}


def light(colour):
    v = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    a, b = sorted((light(a), light(b)))
    return (b + .05) / (a + .05)


def theme_part(prs):
    return next(r.target_part for r in prs.slide_master.part.rels.values() if r.reltype.endswith("/theme"))


def style_of(path):
    """The colours and fonts of somebody's existing PowerPoint file, as a style."""
    root = etree.fromstring(theme_part(Presentation(str(path))).blob)

    def colour(name):
        node = root.find(f".//{{{A}}}clrScheme/{{{A}}}{name}")[0]
        return "#" + (node.get("lastClr") or node.get("val")).lower()
    bg, ink, accent = colour("lt1"), colour("dk1"), colour("accent1")
    face = lambda n: root.find(f".//{{{A}}}{n}/{{{A}}}latin").get("typeface")
    soft = "#" + "".join(f"{round(int(bg[i:i + 2], 16) * .82 + int(ink[i:i + 2], 16) * .18):02x}" for i in (1, 3, 5))
    return dict(bg=bg, ink=ink, bold=accent, boldInk=max(("#ffffff", ink, "#111111"), key=lambda c: contrast(c, accent)), accent=accent, soft=soft,
                heading=face("majorFont"), body=face("minorFont"))


class Maker:
    def __init__(self, path):
        self.dir, self.errors, self.warnings = Path(path).resolve().parent, [], []
        try:
            self.d = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            self.errors.append(f"cannot read {path}: {e}")
            return
        self.look()
        self.check()

    # ---- checking
    def look(self):
        s = self.d.get("style", "signal")
        own = s if isinstance(s, dict) else {}
        base = own.get("base", "signal") if own else s
        if base not in STYLES:
            self.errors.append(f'style "{base}" is unknown, use one of {", ".join(STYLES)}')
            base = "signal"
        self.c = {**STYLES[base]}
        if self.d.get("match"):
            try:
                self.c.update(style_of(self.dir / self.d["match"]))
            except Exception as e:  # any broken or foreign file
                self.errors.append(f'"match": cannot read the style of {self.d["match"]}: {e}')
        for k, v in own.items():
            if k == "base":
                continue
            if k not in self.c or not isinstance(v, str) or (k not in ("heading", "body") and not re.fullmatch(r"#[0-9a-fA-F]{6}", v)):
                self.errors.append(f'style: "{k}" is not usable; colours look like "#1a2b3c"')
            else:
                self.c[k] = v
        for a, b in (("ink", "bg"), ("boldInk", "bold")):
            if contrast(self.c[a], self.c[b]) < 4.5:
                self.warnings.append(f"{a} on {b} is hard to read ({contrast(self.c[a], self.c[b]):.1f}:1, aim for 4.5)")

    def check(self):
        slides = self.d.get("slides")
        for k in set(self.d) - {"title", "style", "match", "slides", "numbers"}:
            self.errors.append(f'unknown key "{k}"')
        if not isinstance(self.d.get("title"), str) or not isinstance(slides, list) or not slides:
            self.errors.append('needs a "title" and a list of "slides"')
            return
        last = None
        for n, s in enumerate(slides, 1):
            kind = s.get("kind") if isinstance(s, dict) else None
            if kind not in KEYS:
                self.errors.append(f'slide {n}: "kind" is {kind!r}, use one of {", ".join(KEYS)}')
                continue
            need, may = KEYS[kind]
            for k in sorted(need - set(s)):
                self.errors.append(f'slide {n} ({kind}): needs "{k}"')
            for k in sorted(set(s) - need - may - {"kind", "notes", "source", "tone"}):
                self.errors.append(f'slide {n} ({kind}): cannot use "{k}"')
            if s.get("tone", "light") not in TONES:
                self.errors.append(f'slide {n}: "tone" is one of {", ".join(TONES)}')
            for k, most in (("points", 6), ("columns", 3), ("steps", 5)):
                if k in s and (not isinstance(s[k], list) or not 1 <= len(s[k]) <= most):
                    self.errors.append(f'slide {n}: "{k}" needs 1 to {most} items')
            for item in [s, *[c for c in s.get("columns", []) if isinstance(c, dict)]]:
                if item.get("image"):
                    if not (self.dir / item["image"]).is_file():
                        self.errors.append(f'slide {n}: no picture at {item["image"]}')
                    if not item.get("alt"):
                        self.errors.append(f'slide {n}: "{item["image"]}" needs "alt", a description for people who can\'t see it')
            for k in ("columns", "steps"):
                if any(not isinstance(i, dict) or not i.get("title") for i in s.get(k, []) if isinstance(s.get(k), list)):
                    self.errors.append(f'slide {n}: every one of "{k}" needs a "title"')
            if "chart" in s:
                self.check_chart(n, s["chart"])
            if "table" in s and not (isinstance(s["table"], list) and len(s["table"]) > 1 and len({len(r) for r in s["table"]}) == 1):
                self.errors.append(f'slide {n}: "table" is a list of rows of equal length, the first one being the headings')
            if len(str(s.get("title", "")).split()) > 14:
                self.warnings.append(f"slide {n}: the title is long; say it in 14 words or fewer")
            if not s.get("notes"):
                self.warnings.append(f"slide {n}: no speaker notes")
            if kind == last and kind in ("points", "text"):
                self.warnings.append(f"slides {n - 1} and {n} are both plain text; show one as columns, steps, a picture or a chart")
            last = kind

    def check_chart(self, n, c):
        ok = isinstance(c, dict) and c.get("type") in CHARTS and c.get("labels") and isinstance(c.get("series"), dict) and c["series"]
        if not ok:
            self.errors.append(f'slide {n}: "chart" needs "type" ({", ".join(CHARTS)}), "labels" and "series"')
            return
        for name, values in c["series"].items():
            if len(values) != len(c["labels"]) or any(not isinstance(v, (int, float)) for v in values):
                self.errors.append(f'slide {n}: series "{name}" needs one number for each of the {len(c["labels"])} labels')
        if c.get("highlight") and c["highlight"] not in (*c["labels"], *c["series"]):
            self.errors.append(f'slide {n}: "highlight" must be one of the labels or series')

    # ---- file
    def build(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = 12192000, 6858000
        p = self.prs.core_properties
        p.title, p.author, p.last_modified_by = self.d["title"], "", ""
        self.theme()
        self.layouts()
        for n, s in enumerate(self.d["slides"], 1):
            self.n = n
            self.tone = s.get("tone") or ("bold" if s["kind"] in FULL else "light")
            self.back, self.fg, self.quiet = self.c[TONES[self.tone][0]], TONES[self.tone][3], None
            self.big = s["kind"] in ("cover", "section", "end")
            slide = self.prs.slides.add_slide(self.sheets[self.tone])
            if s.get("image") and s["kind"] in FULL:
                self.backdrop(slide, s)
            if "title" in s:
                slide.shapes.title.text_frame.text = s["title"]
            getattr(self, "add_" + s["kind"])(slide, s)
            if "title" in s:
                self.fit(slide.shapes.title, s["title"])
            else:
                slide.shapes.title._element.getparent().remove(slide.shapes.title._element)
            if s.get("source"):
                x, w = (90, 440) if s["kind"] == "image" else (90, 1200)
                self.write(self.box(slide, x, 838, w, 30, "Source"), [f"Source: {s['source']}"], 20)
            self.contrast_on_picture(slide)
            slide.notes_slide.notes_text_frame.text = s.get("notes", "")
        return self.prs

    def theme(self):
        part, c = theme_part(self.prs), self.c
        root = etree.fromstring(part.blob)
        for name, value in dict(dk1=c["ink"], lt1=c["bg"], dk2=c["bold"], lt2=c["boldInk"], accent1=c["accent"], accent2=c["soft"], hlink=c["accent"], folHlink=c["accent"]).items():
            node = root.find(f".//{{{A}}}clrScheme/{{{A}}}{name}")
            for child in list(node):
                node.remove(child)
            etree.SubElement(node, f"{{{A}}}srgbClr").set("val", value.lstrip("#"))
        for name, face in (("majorFont", c["heading"]), ("minorFont", c["body"])):
            root.find(f".//{{{A}}}{name}/{{{A}}}latin").set("typeface", face)
        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    def layouts(self):
        """Three layouts, one for each tone. Their titles hold the font, size, colour and place."""
        keep = {"Title Only": "light", "Title Slide": "bold", "Section Header": "dark"}
        for layout in list(self.prs.slide_layouts):
            if layout.name not in keep:
                self.prs.slide_layouts.remove(layout)
        self.sheets = {}
        for layout in self.prs.slide_layouts:
            tone = keep[layout.name]
            back, ink = TONES[tone][2:]
            layout.name = f"{tone.capitalize()} slide"
            layout.background.fill.solid()
            layout.background.fill.fore_color.theme_color = back
            for ph in list(layout.placeholders):
                if ph.placeholder_format.idx != 0:
                    ph._element.getparent().remove(ph._element)
            title = layout.placeholders[0]
            self.put(title, 90, 76, 1420, 200)
            body = title._element.txBody
            for lst in body.findall(qn("a:lstStyle")):
                body.remove(lst)
            clr = {C.TEXT_1: "tx1", C.BACKGROUND_1: "bg1", C.BACKGROUND_2: "bg2"}[ink]
            body.insert(1, parse_xml(f'<a:lstStyle xmlns:a="{A}"><a:lvl1pPr algn="l"><a:lnSpc><a:spcPct val="92000"/></a:lnSpc><a:defRPr sz="4800" b="0" cap="none">'
                                     f'<a:solidFill><a:schemeClr val="{clr}"/></a:solidFill><a:latin typeface="+mj-lt"/></a:defRPr></a:lvl1pPr></a:lstStyle>'))
            pr = body.find(qn("a:bodyPr"))
            for k, v in dict(lIns="0", tIns="0", rIns="0", bIns="0", anchor="t").items():
                pr.set(k, v)
            for child in list(pr):
                pr.remove(child)
            if self.d.get("numbers", True) and tone != "bold":
                num = parse_xml(f'<p:sp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="{A}"><p:nvSpPr><p:cNvPr id="90" name="Slide number"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr>'
                                f'<p:spPr><a:xfrm><a:off x="{round(1410 * UNIT)}" y="{round(838 * UNIT)}"/><a:ext cx="{round(100 * UNIT)}" cy="{round(30 * UNIT)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
                                f'<p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0"/><a:lstStyle/><a:p><a:pPr algn="r"/><a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum"><a:rPr lang="en-US" sz="1200"><a:solidFill><a:schemeClr val="{clr}"/></a:solidFill></a:rPr><a:t>1</a:t></a:fld></a:p></p:txBody></p:sp>')
                layout.shapes._spTree.append(num)
            self.sheets[tone] = layout

    # ---- small parts
    @staticmethod
    def put(shape, x, y, w, h):
        shape.left, shape.top, shape.width, shape.height = (Emu(round(v * UNIT)) for v in (x, y, w, h))

    def box(self, slide, x, y, w, h, name):
        b = slide.shapes.add_textbox(0, 0, 10, 10)
        self.put(b, x, y, w, h)
        b.name = name
        tf = b.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        return b

    def write(self, box, paragraphs, size, colour=None, heading=False, bullets=False, gap=0, align="left", more=False):
        tf, colour = box.text_frame, colour or self.fg
        for n, text in enumerate(paragraphs):
            p = tf.paragraphs[0] if n == 0 and not more else tf.add_paragraph()
            p.alignment, p.line_spacing, p.space_after = ALIGN[align], .95 if heading else 1.1, Pt(gap * .6)
            if bullets:
                pr = p._p.get_or_add_pPr()
                pr.set("marL", str(round(size * UNIT)))
                pr.set("indent", str(-round(size * UNIT)))
                for tag in (f'<a:buClr xmlns:a="{A}"><a:schemeClr val="accent1"/></a:buClr>', f'<a:buFont xmlns:a="{A}" typeface="Arial"/>', f'<a:buChar xmlns:a="{A}" char="&#8226;"/>'):
                    pr.append(parse_xml(tag))
            for i, bit in enumerate(str(text).split("**")):
                if bit:
                    r = p.add_run()
                    r.text = bit
                    r.font.size, r.font.bold, r.font.color.theme_color = Pt(round(size * 1.2) / 2), (True if i % 2 else None), colour
                    if heading:
                        r._r.get_or_add_rPr().append(parse_xml(f'<a:latin xmlns:a="{A}" typeface="+mj-lt"/>'))

    def height(self, paragraphs, size, w, gap=0, heading=False):
        face = self.c["heading" if heading else "body"]
        return sum(wrapped(str(p).replace("**", ""), face, size, w) * size * (1.2 if heading else 1.48) + gap for p in paragraphs)

    def best(self, paragraphs, sizes, w, h, gap=0, heading=False, what="text"):
        """The largest size that fits. Says so when nothing does."""
        for size in sizes:
            longest = max((t for p in paragraphs for t in str(p).replace("**", "").split()), key=len, default="")
            if self.height(paragraphs, size, w, gap, heading) <= h and (len(longest) < 5 or self.width(longest, size, heading) <= w):
                return size
        self.warnings.append(f"slide {self.n}: the {what} doesn't fit; cut words or split the slide")
        return sizes[-1]

    def width(self, word, size, heading):
        """Roughly how wide one word is, found by asking when it stops sharing a line."""
        face, lo, hi = self.c["heading" if heading else "body"], 1, 3000
        while hi - lo > 4:
            mid = (lo + hi) // 2
            lo, hi = (lo, mid) if wrapped(f"{word} .", face, size, mid) == 1 else (mid, hi)
        return hi

    def fit(self, title, text):
        w, h = title.width / UNIT, title.height / UNIT
        size = self.best([text], (190, 172, 156, 140, 126, 112, 100, 90, 80, 72, 64, 58, 52, 46) if self.big else (92, 84, 76, 68, 60, 54, 48, 42), w, h, heading=True, what="title")
        for r in title.text_frame.paragraphs[0].runs:
            r.font.size, r.font.color.theme_color = Pt(round(size * 1.2) / 2), self.fg
        return size

    def picture(self, slide, src, alt, x, y, w, h):
        """A picture that fills its box; the longer side is cropped."""
        path = self.dir / src
        with Image.open(path) as im:
            ratio = (im.width / im.height) / (w / h)
        pic = slide.shapes.add_picture(str(path), 0, 0)
        self.put(pic, x, y, w, h)
        if ratio > 1:
            pic.crop_left = pic.crop_right = (1 - 1 / ratio) / 2
        else:
            pic.crop_top = pic.crop_bottom = (1 - ratio) / 2
        pic._element.nvPicPr.cNvPr.set("descr", alt)
        pic.name = "Picture"
        return pic

    def backdrop(self, slide, s):
        """A picture over the whole slide. The words take whichever of the two inks reads better on it."""
        pic = self.picture(slide, s["image"], s["alt"], 0, 0, 1600, 900)
        slide.shapes._spTree.remove(pic._element)
        slide.shapes._spTree.insert(2, pic._element)
        with Image.open(self.dir / s["image"]) as im:
            im = im.convert("RGB")
            h = min(im.height, im.width * 9 / 16)
            w = h * 16 / 9
            self.quiet = im.crop((round((im.width - w) / 2), round((im.height - h) / 2), round((im.width + w) / 2), round((im.height + h) / 2))).resize((160, 90))
        left = "#%02x%02x%02x" % tuple(round(v) for v in ImageStat.Stat(self.quiet.crop((8, 8, 80, 80))).mean)
        inks = [(self.c[TONES[t][1]], TONES[t][3]) for t in ("light", "dark", "bold")]
        self.fg = max(inks, key=lambda i: contrast(i[0], left))[1]

    def contrast_on_picture(self, slide):
        if not self.quiet:
            return
        ink = next(self.c[t[1]] for t in TONES.values() if t[3] == self.fg)
        for shape in slide.shapes:
            if not shape.has_text_frame or not shape.text_frame.text or shape.top < 0:
                continue
            x, y, w, h = (v / UNIT / 10 for v in (shape.left, shape.top, shape.width, shape.height))
            under = sorted(contrast(ink, "#%02x%02x%02x" % c) for _, c in self.quiet.crop((int(x), int(y), max(int(x) + 1, int(x + w)), max(int(y) + 1, int(y + h)))).getcolors(14400))
            if under[len(under) // 12] < 3:
                self.warnings.append(f'slide {self.n}: "{shape.text_frame.text[:30]}" is hard to read on the picture; leave that part of the picture calm')

    def lead(self, slide, s, h=190, w=1420):
        """The title across the top, and a line under it when there is one. Returns where the content starts."""
        size = self.best([s["title"]], (92, 84, 76, 68, 60, 54, 48, 42), w, h, heading=True, what="title")
        tall = self.height([s["title"]], size, w, heading=True)
        self.put(slide.shapes.title, 90, 76, w, tall)
        y = 76 + tall + 14
        if s.get("text") and s["kind"] in ("chart", "table", "points"):
            size = self.best([s["text"]], (36, 33, 30, 27), 1200, 100)
            more = self.height([s["text"]], size, 1200)
            self.write(self.box(slide, 90, y, 1200, more, "Text"), [s["text"]], size)
            y += more
        return y + 40

    # ---- kinds of slide
    def add_cover(self, slide, s):
        w = 760 if s.get("image") else 1420
        self.put(slide.shapes.title, 90, 84, w, 560)
        if s.get("text"):
            size = self.best([s["text"]], (42, 38, 34, 30), min(w, 1000), 130)
            h = self.height([s["text"]], size, min(w, 1000))
            self.write(self.box(slide, 90, 806 - h, min(w, 1000), h, "Subtitle"), [s["text"]], size)

    add_end = add_cover

    def add_section(self, slide, s):
        """The title across the top; with a picture, keep the picture's subject in its lower two thirds."""
        size = self.best([s["title"]], (150, 136, 122, 110, 98, 86, 76), 1420, 170 if s.get("image") else 520, heading=True, what="title")
        tall = self.height([s["title"]], size, 1420, heading=True)
        self.put(slide.shapes.title, 90, 76, 1420, tall)
        if s.get("text"):
            self.write(self.box(slide, 90, 76 + tall + 16, 1000, 110, "Text"), [s["text"]], self.best([s["text"]], (42, 38, 34, 30), 1000, 110))

    def add_number(self, slide, s):
        size = next((z for z in (620, 560, 500, 440, 380, 320, 260, 200) if self.width(s["number"], z, True) <= 1460), 150)
        size = min(size, 350) if s.get("image") else size
        self.write(self.box(slide, 80, 10, 1500, size * 1.15, "Number"), [s["number"]], size, heading=True)
        top, w = min(size * 1.15 + 20, 640), 620 if s.get("image") else 900
        self.put(slide.shapes.title, 90, top, w, min(300, 800 - top))
        if s.get("text"):
            if s.get("image"):
                h = self.height([s["text"]], 30, w)
                self.write(self.box(slide, 90, 806 - h, w, h, "Text"), [s["text"]], 30)
            else:
                self.write(self.box(slide, 1080, top + 8, 430, 800 - top, "Text"), [s["text"]], self.best([s["text"]], (34, 30, 27, 24), 430, 800 - top))

    def add_quote(self, slide, s):
        words = "\u201c" + s["quote"].strip("\u201c\u201d\"") + "\u201d"
        if "title" in s:
            self.put(slide.shapes.title, 90, -200, 1400, 90)  # listed and read out, not shown
        w = 800 if s.get("image") else 1420
        size = self.best([words], (130, 116, 104, 92, 80, 70, 60, 52, 46), w, 620, heading=True, what="quote")
        self.write(self.box(slide, 90, 84, w, 620, "Quote"), [words], size, heading=True)
        self.write(self.box(slide, 90, 752, w, 60, "Speaker"), [s["by"]], 34)

    def add_points(self, slide, s):
        y = self.lead(slide, s)
        size = self.best(s["points"], (68, 60, 54, 48, 42, 36, 31, 27), 1330, 800 - y, gap=22, what="list")
        self.write(self.box(slide, 90, y, 1420, 800 - y, "Points"), s["points"], size, bullets=True, gap=22)

    def add_text(self, slide, s):
        y = self.lead(slide, s)
        parts = s["text"].split("\n")
        size = self.best(parts, (56, 50, 46, 42, 38, 34, 30, 27), 1240, 800 - y, gap=26)
        self.write(self.box(slide, 90, y, 1240, 800 - y, "Text"), parts, size, gap=26)

    def add_columns(self, slide, s):
        """With pictures, a strip of them runs from edge to edge."""
        n, cols = len(s["columns"]), s["columns"]
        y, pics = self.lead(slide, s, 100 if any(c.get("image") for c in cols) else 190), any(c.get("image") for c in cols)
        w, gap = (1420 - 60 * (n - 1)) / n, 60
        if pics:
            each, tall = 1600 / n, 400
            for i, c in enumerate(cols):
                if c.get("image"):
                    self.picture(slide, c["image"], c["alt"], i * each, y, each, tall)
            y += tall + 34
            xs, w = [i * each + (90 if i == 0 else 40) for i in range(n)], each - 130
        else:
            y += 60
            xs = [90 + i * (w + gap) for i in range(n)]
        big = min(self.best([c["title"]], (68, 60, 54, 48, 42, 36, 32), w, 80 if pics else 170, heading=True, what="column title") for c in cols)
        head = max(self.height([c["title"]], big, w, heading=True) for c in cols) + 10
        words = [[c["text"]] if c.get("text") else c.get("points", []) for c in cols]
        small = min(self.best(t, (40, 36, 33, 30, 27, 24), w - 26, 826 - y - head, gap=12, what="column") for t in words)
        for x, c, t in zip(xs, cols, words):
            strong = C.ACCENT_1 if not pics and contrast(self.c["accent"], self.back) >= 3 else None
            self.write(self.box(slide, x, y, w, head, "Column title"), [c["title"]], big, strong, heading=True)
            if t:
                self.write(self.box(slide, x, y + head, w, 826 - y - head, "Column"), t, small, bullets=bool(c.get("points")) and not c.get("text"), gap=12)

    def add_steps(self, slide, s):
        """Things that happen in order: big numerals on one line, read from left to right."""
        n = len(s["steps"])
        y = self.lead(slide, s)
        gap = 50
        w = (1420 - gap * (n - 1)) / n
        digit = 300 if n < 4 else 230
        y = max(y, 800 - digit * 1.1 - 270)
        strong = C.ACCENT_1 if contrast(self.c["accent"], self.back) >= 3 else self.fg
        big = min(self.best([t["title"]], (54, 48, 42, 36, 32, 28), w, 120, heading=True, what="step title") for t in s["steps"])
        head = max(self.height([t["title"]], big, w, heading=True) for t in s["steps"]) + 10
        top = y + digit * 1.1 + 10
        small = min(self.best([t.get("text", "")], (33, 30, 27, 24), w, 815 - top - head, what="step") for t in s["steps"])
        for i, t in enumerate(s["steps"]):
            x = 90 + i * (w + gap)
            self.write(self.box(slide, x, y, w, digit * 1.1, f"Numeral {i + 1}"), [str(i + 1)], digit, strong, heading=True)
            self.write(self.box(slide, x, top, w, head, "Step title"), [t["title"]], big, heading=True)
            if t.get("text"):
                self.write(self.box(slide, x, top + head, w, 815 - top - head, "Step"), [t["text"]], small)

    @staticmethod
    def fill(shape, colour):
        shape.fill.solid()
        shape.fill.fore_color.theme_color = colour
        shape.line.fill.background()
        shape.shadow.inherit = False

    def add_image(self, slide, s):
        self.picture(slide, s["image"], s["alt"], 600, 0, 1000, 900)
        words = s.get("points") or ([s["text"]] if s.get("text") else [])
        h = 0
        if words:
            size = self.best(words, (36, 33, 30, 27, 24), 416 if s.get("points") else 440, 340, gap=10, what="text")
            h = self.height(words, size, 416 if s.get("points") else 440, gap=10)
            self.write(self.box(slide, 90, 806 - h, 440, h, "Text"), words, size, bullets=bool(s.get("points")), gap=10)
        self.put(slide.shapes.title, 90, 84, 450, 690 - h)

    def add_photo(self, slide, s):
        """A whole-slide picture, with the words on a solid panel so they can always be read."""
        pic = self.picture(slide, s["image"], s["alt"], 0, 0, 1600, 900)
        slide.shapes._spTree.remove(pic._element)
        slide.shapes._spTree.insert(2, pic._element)
        size = self.best([s["title"]], (92, 84, 76, 68, 60, 54, 48, 42), 620, 330, heading=True, what="title")
        th = self.height([s["title"]], size, 620, heading=True)
        wh = self.height([s["text"]], 28, 620) + 20 if s.get("text") else 0
        panel = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, 10, 10)
        self.put(panel, 60, 840 - th - wh - 80, 720, th + wh + 80)
        self.fill(panel, TONES[self.tone][2])
        panel.name = "Panel"
        slide.shapes._spTree.remove(panel._element)
        slide.shapes._spTree.insert(3, panel._element)
        self.put(slide.shapes.title, 110, 880 - th - wh - 80, 620, th + 8)
        if s.get("text"):
            self.write(self.box(slide, 110, 800 - wh + 20, 620, wh, "Text"), [s["text"]], 28)

    def add_table(self, slide, s):
        y = self.lead(slide, s)
        rows = s["table"]
        cols = len(rows[0])
        row_h = min(150, (800 - y) / len(rows))
        frame = slide.shapes.add_table(len(rows), cols, 0, 0, 10, 10)
        self.put(frame, 90, y, 1420, row_h * len(rows))
        frame.name = "Table"
        t = frame.table
        style = t._tbl.tblPr.find(qn("a:tableStyleId"))
        if style is not None:
            style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # no style, no grid
        t.horz_banding = False
        number = lambda v: bool(re.fullmatch(r"[-+\u2212]?[^\w\s]?\s?[\d.,]+\s?[%\w]{0,4}", str(v).strip()))
        nums = [all(number(r[c]) for r in rows[1:]) for c in range(cols)]
        for size in (60, 54, 48, 42, 36, 33, 30, 27, 24):
            need = [max(self.width(str(r[c]), size, False) for r in rows) + 48 for c in range(cols)]
            if sum(need) <= 1420 and size * 1.6 <= row_h:
                break
        else:
            self.warnings.append(f"slide {self.n}: the table is crowded; drop a column or shorten its cells")
        for c in range(cols):
            t.columns[c].width = Emu(round(1420 * UNIT * need[c] / sum(need)))
        for r, values in enumerate(rows):
            t.rows[r].height = Emu(round(row_h * UNIT))
            for c, v in enumerate(values):
                cell = t.cell(r, c)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left, cell.margin_right = (0 if c == 0 else Emu(round(24 * UNIT))), (0 if c == cols - 1 else Emu(round(24 * UNIT)))
                self.write(cell, [str(v)], size * (.62 if r == 0 else 1), align="right" if nums[c] else "left")
                pr = cell._tc.get_or_add_tcPr()
                if r < len(rows) - 1:
                    pr.append(parse_xml(f'<a:lnB xmlns:a="{A}" w="{28575 if r == 0 else 9525}"><a:solidFill><a:schemeClr val="{ {C.TEXT_1: "tx1", C.BACKGROUND_1: "bg1", C.BACKGROUND_2: "bg2"}[self.fg] if r == 0 else "accent2"}"/></a:solidFill></a:lnB>'))

    def add_chart(self, slide, s):
        y = self.lead(slide, s)
        c = s["chart"]
        data = CategoryChartData()
        data.categories = c["labels"]
        for name, values in c["series"].items():
            data.add_series(name, values)
        frame = slide.shapes.add_chart(CHARTS[c["type"]], 0, 0, 10, 10, data)
        self.put(frame, 70, y - 20, 1460, 840 - y)
        frame.name = "Chart"
        frame._element.nvGraphicFramePr.cNvPr.set("descr", c.get("alt") or f'{c["type"]} chart: ' + "; ".join(f"{k}: " + ", ".join(f"{a} {b}" for a, b in zip(c["labels"], v)) for k, v in c["series"].items()))
        ch = frame.chart
        ch.has_title = False
        ch.font.size = Pt(20)
        ch.font.color.theme_color = self.fg
        many, pick = len(c["series"]) > 1, c.get("highlight")
        ch.has_legend = many or c["type"] == "pie"
        if ch.has_legend:
            ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
        plot = ch.plots[0]
        unit = c.get("unit", "").replace('"', "")
        values = [v for vs in c["series"].values() for v in vs]
        prefix = c.get("prefix", "").replace('"', "")
        code = (f'"{prefix}"' if prefix else "") + ("#,##0" if all(float(v).is_integer() for v in values) else "#,##0.0#" if not prefix else "#,##0.00") + (f'"{unit}"' if unit else "")
        rest = C.ACCENT_2 if self.tone == "light" else self.fg
        shades = [C.ACCENT_1, rest, C.TEXT_1 if self.tone == "light" else C.ACCENT_2]
        for i, series in enumerate(plot.series):
            main = pick == series.name if pick in c["series"] else i == 0
            colour = (C.ACCENT_1 if main else rest) if pick in c["series"] else shades[i % 3]
            if c["type"] == "line":
                series.smooth = False
                series.format.line.color.theme_color, series.format.line.width = colour, Pt(4.5 if main else 2.5)
                series.marker.size = 9
                self.fill_format(series.marker.format, colour)
                continue
            for j, label in enumerate(c["labels"]):
                shade = colour if many else (shades[j % 3] if c["type"] == "pie" and not pick else C.ACCENT_1 if label == pick or not pick else rest)
                self.fill_format(series.points[j].format, shade)
        labels = plot
        if c["type"] == "line" and (many or len(c["labels"]) > 8):
            pass  # an axis reads better than dozens of numbers
        else:
            labels.has_data_labels = True
            dl = labels.data_labels
            dl.show_value, dl.number_format, dl.number_format_is_linked = True, code, False
            dl.font.size = Pt(36 if len(c["labels"]) <= 5 else 22)
            dl.font.color.theme_color = self.fg
            dl.font._rPr.append(parse_xml(f'<a:latin xmlns:a="{A}" typeface="+mj-lt"/>'))
            dl.position = {"line": XL_LABEL_POSITION.ABOVE, "pie": XL_LABEL_POSITION.OUTSIDE_END}.get(c["type"], XL_LABEL_POSITION.OUTSIDE_END)
        if c["type"] == "pie":
            return
        if c["type"] != "line":
            plot.gap_width, plot.overlap = 28, -8 if many else 0
        value, cat = ch.value_axis, ch.category_axis
        value.has_major_gridlines = not plot.has_data_labels
        if value.has_major_gridlines:
            value.major_gridlines.format.line.color.theme_color = rest
        else:
            value.tick_label_position = XL_TICK_LABEL_POSITION.NONE
        value.tick_labels.number_format, value.tick_labels.number_format_is_linked = code, False
        value.format.line.fill.background()
        if c["type"] != "line" and min(values) >= 0 and max(values) > 0:
            value.minimum_scale = 0  # bars that don't start at zero mislead
            if plot.has_data_labels:
                value.maximum_scale = max(values) * (1.22 if c["type"] == "bar" else 1.16)  # room for the numbers
        cat.format.line.color.theme_color = self.fg
        cat.major_tick_mark = value.major_tick_mark = XL_TICK_MARK.NONE
        if c["type"] == "bar":
            cat.reverse_order = True
        if contrast(self.c["accent"], self.back) < 1.8:
            self.warnings.append(f"slide {self.n}: the accent hardly shows on this tone; use another tone")

    @staticmethod
    def fill_format(fmt, colour):
        fmt.fill.solid()
        fmt.fill.fore_color.theme_color = colour


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slides", type=Path)
    ap.add_argument("-o", "--out", type=Path, help="default: slides.pptx beside the JSON file")
    ap.add_argument("--check", action="store_true", help="look for problems without writing anything")
    a = ap.parse_args(argv)
    m = Maker(a.slides)
    if not m.errors:
        prs = m.build()
    for w in m.warnings:
        print("warning", w)
    for e in m.errors:
        print("error", e)
    if m.errors:
        return 1
    if not a.check:
        out = a.out or a.slides.with_suffix(".pptx")
        prs.save(str(out))
        print(f"wrote {out} ({len(m.d['slides'])} slides, {m.c['heading']} and {m.c['body']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
