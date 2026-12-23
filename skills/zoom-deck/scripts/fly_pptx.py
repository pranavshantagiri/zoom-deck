#!/usr/bin/env python3
"""Make any finished PowerPoint file fly: its slides are laid out on one board and the camera moves between them.

    python fly_pptx.py talk.pptx [-o talk-flying.pptx] [--html FOLDER] [--colour "#262b33"] [--pictures FOLDER]

Your file is not changed. In the copy, everything stays editable and lands exactly where it was. --html also writes
a version for the browser, where slides are pictures.

It needs pictures of the slides. With PowerPoint on Windows it takes them itself. Anywhere else, export the slides as
PNG or JPEG pictures and give their folder with --pictures. PowerPoint 2019, 2021 and Microsoft 365 play the flight.

Needs: python -m pip install python-pptx pillow
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from to_pptx import MORPH, P  # noqa: E402  (also reports missing packages)

from lxml import etree  # noqa: E402
from PIL import Image  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.oxml import parse_xml  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402

EXPORT = r"""
$ErrorActionPreference = 'Stop'
$had = [bool](Get-Process POWERPNT -ErrorAction SilentlyContinue)
$app = New-Object -ComObject PowerPoint.Application
try {
  $deck = $app.Presentations.Open($env:FLY_IN, -1, 0, 0)
  $w = 1600; $h = [int](1600 * $deck.PageSetup.SlideHeight / $deck.PageSetup.SlideWidth)
  foreach ($s in $deck.Slides) { $s.Export((Join-Path $env:FLY_OUT ('{0:d4}.png' -f $s.SlideIndex)), 'PNG', $w, $h) }
  $deck.Close()
} finally { if (-not $had -and $app.Presentations.Count -eq 0) { $app.Quit() } }
"""


def photograph(deck, folder):
    folder.mkdir(exist_ok=True)
    if os.name != "nt":
        raise RuntimeError("export the slides as pictures from your presentation app, and pass the folder with --pictures")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", EXPORT], capture_output=True, text=True, timeout=600,
                       env={**os.environ, "FLY_IN": str(Path(deck).resolve()), "FLY_OUT": str(folder.resolve())})
    if r.returncode:
        raise RuntimeError("PowerPoint could not export the slides. Is it installed? You can also export pictures yourself and use --pictures.\n" + r.stderr.strip()[:300])
    return pictures(folder)


def pictures(folder):
    """Slide pictures in slide order: Slide2 comes before Slide10."""
    files = [f for f in Path(folder).iterdir() if f.suffix.lower() in (".png", ".jpg", ".jpeg")]
    return sorted(files, key=lambda f: ([int(n) for n in re.findall(r"\d+", f.stem)][-1:] or [0], f.name))


def layout(n, tw, th, gap=140):
    """Where each slide goes on a board as wide as a slide is: rows that snake, so each trip is to a neighbour."""
    best = None
    for cols in range(1, n + 1):
        rows = -(-n // cols)
        w, h = cols * tw + (cols + 1) * gap, rows * th + (rows + 1) * gap
        scale = max(w / tw, h / th)
        if best is None or scale < best[0]:
            best = scale, cols, rows, w, h
    scale, cols, rows, w, h = best
    W, H = tw * scale, th * scale
    places = []
    for i in range(n):
        row, col = divmod(i, cols)
        used = min(cols, n - row * cols)
        shift = (cols - used) * (tw + gap) / 2  # centre a short last row
        col = col if row % 2 == 0 else used - 1 - col
        places.append(((W - w) / 2 + gap + shift + col * (tw + gap), (H - h) / 2 + gap + row * (th + gap)))
    return round(W), round(H), places


def transition(slide, ms):
    root = slide._element
    for old in root.findall(qn("p:transition")) + [e for e in root if str(e.tag).endswith("}AlternateContent") and b"transition" in etree.tostring(e)]:
        root.remove(old)
    after = root.find(qn("p:clrMapOvr"))
    (after if after is not None else root.find(qn("p:cSld"))).addnext(parse_xml(MORPH % (P, ms)))


def appear(slide):
    """Swap the picture for the real slide the moment the camera has landed. Both look the same, so nobody sees it."""
    ids = [c.get("id") for s in slide.shapes if s.name != "!!canvas" for c in [s._element.xpath(".//p:cNvPr")[0]]]
    n = iter(range(5, 10 ** 6))
    sets = "".join(
        f'<p:par><p:cTn id="{next(n)}" presetID="1" presetClass="entr" presetSubtype="0" fill="hold" nodeType="{"afterEffect" if i == 0 else "withEffect"}"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
        f'<p:childTnLst><p:set><p:cBhvr><p:cTn id="{next(n)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>'
        f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set></p:childTnLst></p:cTn></p:par>' for i, sid in enumerate(ids))
    slide._element.append(parse_xml(
        f'<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek">'
        f'<p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst><p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst>'
        f'<p:childTnLst><p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{sets}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
        f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        f'</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'))


def fly(src, out, colour="#262b33", given=None, html=None):
    src, out = Path(src), Path(out)
    if out.resolve() == src.resolve():
        raise RuntimeError("the output would overwrite your original; choose another name")
    prs = Presentation(str(src))
    slides = [s for s in prs.slides if s._element.get("show") != "0"]
    count, sw, sh = len(prs.slides), prs.slide_width, prs.slide_height
    if not slides:
        raise RuntimeError("there are no slides to show")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        shots, bare = pictures(given) if given else photograph(src, tmp / "full"), None
        if len(shots) != count:
            raise RuntimeError(f"there are {count} slides but {len(shots)} pictures")
        if not given:  # the same slides with nothing on them, to cover the board once the camera has landed
            empty = Presentation(str(src))
            for s in empty.slides:
                for shape in list(s.shapes):
                    shape._element.getparent().remove(shape._element)
                for timing in s._element.findall(qn("p:timing")):  # PowerPoint refuses animations of missing shapes
                    s._element.remove(timing)
            empty.save(str(tmp / "bare.pptx"))
            bare = photograph(tmp / "bare.pptx", tmp / "bare")
        order = [i for i, s in enumerate(prs.slides) if s._element.get("show") != "0"]
        tw, th = 1600, round(1600 * sh / sw)
        W, H, places = layout(len(slides), tw, th, max(140, round(th * 16 / 9 - tw) + 40))  # room for 16:9 views of 4:3 slides
        k = min(1, 6400 / W)
        board = Image.new("RGB", (round(W * k), round(H * k)), colour)
        for i, (x, y) in zip(order, places):
            with Image.open(shots[i]) as im:
                board.paste(im.convert("RGB").resize((round(tw * k), round(th * k)), Image.LANCZOS), (round(x * k), round(y * k)))
        buf = io.BytesIO()
        board.save(buf, "JPEG", quality=88)

        def canvas(slide, x, y, w, h):
            pic = slide.shapes.add_picture(io.BytesIO(buf.getvalue()), 0, 0, sw, sh)
            pic.crop_left, pic.crop_top, pic.crop_right, pic.crop_bottom = x / W, y / H, 1 - (x + w) / W, 1 - (y + h) / H
            pic.name = "!!canvas"
            pic._element.nvPicPr.cNvPr.set("descr", "")
            slide.shapes._spTree.remove(pic._element)
            slide.shapes._spTree.insert(2, pic._element)

        kept = []
        for n, (i, slide, (x, y)) in enumerate(zip(order, slides, places), 1):
            animated = slide._element.find(qn("p:timing")) is not None
            for j, shape in enumerate(slide.shapes):  # a name of its own stops Morph pairing it with another slide's text
                shape.name = f"!!{n}.{j} {shape.name.lstrip('!')}"
            if bare:
                cover = slide.shapes.add_picture(str(bare[i]), 0, 0, sw, sh)
                cover.name = f"!!{n} background"
                cover._element.nvPicPr.cNvPr.set("descr", "")
                slide.shapes._spTree.remove(cover._element)
                slide.shapes._spTree.insert(2, cover._element)
            canvas(slide, x, y, tw, th)
            transition(slide, 1700)
            if animated:
                kept.append(i + 1)
            elif len(slide.shapes) > 1:
                appear(slide)
        plain = min(prs.slide_layouts, key=lambda layout: len(layout.placeholders))
        overview = prs.slides.add_slide(plain)
        for ph in list(overview.placeholders):
            ph._element.getparent().remove(ph._element)
        canvas(overview, 0, 0, W, H)
        overview.shapes[0]._element.nvPicPr.cNvPr.set("descr", "All the slides on one board")
        transition(overview, 1700)
        ids = prs.slides._sldIdLst
        ids.insert(0, ids[-1])
        prs.save(str(out))
        if html:
            web(Path(html), src, slides, order, shots, places, board, (W, H, tw, th))
    return len(slides), kept


def web(folder, src, slides, order, shots, places, board, size):
    import build
    W, H, tw, th = size
    (folder / "slides").mkdir(parents=True, exist_ok=True)
    board.save(folder / "board.webp", quality=84)
    frames = []
    for n, (i, s, (x, y)) in enumerate(zip(order, slides, places), 1):
        with Image.open(shots[i]) as im:
            im.convert("RGB").save(folder / "slides" / f"{n:03}.webp", quality=90)
        title = s.shapes.title.text_frame.text.strip() if s.shapes.title is not None else ""
        said = " ".join(p.text for shape in s.shapes if shape.has_text_frame for p in shape.text_frame.paragraphs if p.text)
        notes = s.notes_slide.notes_text_frame.text if s.has_notes_slide and s.notes_slide.notes_text_frame else ""
        wide = min(1600, 900 * tw / th)  # a frame is 16:9; other shapes sit in the middle of it
        w, down = tw * 1600 / wide, (900 - wide * th / tw) / 2
        frames.append({"id": f"slide-{n}", "title": (title or f"Slide {n}")[:120], "hideTitle": True, "x": round(x - (w - tw) / 2, 1), "y": round(y - down * w / 1600, 1), "w": round(w, 1), "notes": notes,
                       "elements": [{"type": "image", "x": (1600 - wide) / 2, "y": round(down, 1), "w": wide, "src": f"slides/{n:03}.webp", "alt": said[:1500] or title or f"Slide {n}", "enter": "fade"}]})
    (folder / "deck.json").write_text(json.dumps({"title": src.stem, "theme": "night", "world": {"w": W, "h": H, "background": "board.webp"}, "frames": frames}, ensure_ascii=False, indent=2), encoding="utf-8")
    if build.main([str(folder / "deck.json")]):
        raise RuntimeError("the browser version could not be built")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck", type=Path)
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("--html", type=Path, metavar="FOLDER", help="also write a browser version here")
    ap.add_argument("--colour", default="#262b33", help="the board behind the slides")
    ap.add_argument("--pictures", type=Path, metavar="FOLDER", help="slide pictures you exported yourself")
    a = ap.parse_args(argv)
    out = a.out or a.deck.with_name(a.deck.stem + "-flying.pptx")
    try:
        n, kept = fly(a.deck, out, a.colour, a.pictures, a.html)
    except Exception as e:  # files from anywhere: say what went wrong in one line
        print("error", e)
        return 1
    if kept:
        print(f"note slides {', '.join(map(str, kept))} keep their own animations")
    print(f"wrote {out} ({n} slides and an overview)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
