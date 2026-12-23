import contextlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
SCRIPTS = next(p for p in (ROOT / ".claude/skills/zoom-deck/scripts", ROOT / "skills/zoom-deck/scripts") if p.is_dir())
sys.path.insert(0, str(SCRIPTS))
try:
    import pptx
    from PIL import Image
    from pptx.util import Pt
    import to_pptx
except (ImportError, SystemExit):
    pptx = None


@unittest.skipIf(pptx is None, "python-pptx and pillow are not installed")
class Export(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        Image.new("RGB", (640, 360), "#336699").save(self.dir / "world.png")
        Image.new("RGB", (300, 200), "#ffcc00").save(self.dir / "pic.png")
        self.deck = {
            "title": "Test", "notes": "Hello all", "world": {"w": 6400, "h": 3600, "background": "world.png"},
            "path": ["overview", "one", "two", "one", "overview"],
            "frames": [
                {"id": "one", "title": "One", "x": 800, "y": 900, "w": 1600, "ink": "#ffffff", "notes": "Say this", "elements": [
                    {"type": "text", "x": 90, "y": 300, "w": 600, "text": "Plain and **bold**"},
                    {"type": "card", "x": 90, "y": 450, "w": 400, "title": "Card", "text": "Words", "step": 1},
                    {"type": "image", "x": 900, "y": 300, "w": 300, "src": "pic.png", "alt": "A yellow box", "step": 2},
                    {"type": "text", "x": 90, "y": 750, "w": 300, "text": "Go", "goto": "two"}]},
                {"id": "two", "title": "Two", "x": 3000, "y": 100, "w": 1600, "panel": True, "elements": [
                    {"type": "list", "x": 90, "y": 300, "w": 600, "items": ["a", "b"]},
                    {"type": "stat", "x": 900, "y": 300, "w": 500, "value": "42", "label": "answers"}]}]}

    def export(self):
        (self.dir / "deck.json").write_text(json.dumps(self.deck), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(to_pptx.main([str(self.dir)]), 0, out.getvalue())
        return pptx.Presentation(str(self.dir / "deck.pptx"))

    def test_one_slide_per_stop_with_notes_and_titles(self):
        s = list(self.export().slides)
        self.assertEqual([x.shapes.title.text for x in s], ["Test", "One", "Two", "One", "Test"])
        self.assertEqual([x.notes_slide.notes_text_frame.text for x in s], ["Hello all", "Say this", "", "Say this", "Hello all"])

    def test_close_picture_appears_on_landing_only_where_the_canvas_is_soft(self):
        for f in self.deck["frames"]:
            f["close"] = "pic.png"
        self.deck["frames"].append({"id": "wide", "title": "Wide", "x": 0, "y": 0, "w": 6400, "close": "world.png"})
        Image.new("RGB", (1920, 1080), "#336699").save(self.dir / "world.png")
        self.deck["path"] = ["one", "wide"]
        one, wide = self.export().slides
        close = next(s for s in one.shapes if s.name == "!!close one")
        self.assertEqual([s.name for s in one.shapes][:2], ["!!canvas", "!!close one"])
        self.assertIn(f'<p:spTgt spid="{close.shape_id}"/>'.encode(), one.part.blob)
        self.assertIn(b'nodeType="afterEffect"', one.part.blob)
        self.assertFalse(any(s.name.startswith("!!close") for s in wide.shapes))

    def test_text_is_editable_text(self):
        one = self.export().slides[1]
        runs = [r for sh in one.shapes if sh.has_text_frame for p in sh.text_frame.paragraphs for r in p.runs]
        self.assertTrue(next(r for r in runs if r.text == "bold").font.bold)
        self.assertEqual(next(r for r in runs if r.text == "Plain and ").font.size, Pt(21.5))

    def test_canvas_is_cropped_to_each_stop_and_morphs(self):
        prs = self.export()
        for i, (x, y) in {1: (800, 900), 2: (3000, 100)}.items():
            pic = next(sh for sh in prs.slides[i].shapes if sh.name == "!!canvas")
            self.assertAlmostEqual(pic.crop_left, x / 6400, 4)
            self.assertAlmostEqual(pic.crop_top, y / 3600, 4)
            self.assertAlmostEqual(1 - pic.crop_left - pic.crop_right, .25, 4)
        with zipfile.ZipFile(self.dir / "deck.pptx") as z:
            self.assertIn(b"morph", z.read("ppt/slides/slide2.xml"))
            canvases = [n for n in z.namelist() if n.startswith("ppt/media/") and n.endswith(".jpg")]
        self.assertEqual(len(canvases), 2, "one canvas and one picture, however many slides use them")

    def test_a_square_canvas_is_not_stretched_in_the_overview(self):
        self.deck["world"].update(w=3600, h=3600)
        self.deck["frames"][1].update(x=1900, y=2000)
        pic = next(sh for sh in self.export().slides[0].shapes if sh.name == "!!canvas")
        self.assertEqual((pic.crop_left, pic.crop_top), (0, 0))
        self.assertAlmostEqual(pic.width / pic.height, 1, 3)

    def test_a_long_title_shrinks_instead_of_covering_the_text(self):
        self.deck["frames"][0]["title"] = "A title that is far too long for a single line at this size"
        self.deck["frames"][0]["elements"][0]["y"] = 200
        size = self.export().slides[1].shapes.title.text_frame.paragraphs[0].runs[0].font.size
        self.assertLess(size, Pt(50))

    def test_steps_links_and_alt_text(self):
        prs = self.export()
        one = prs.slides[1]
        self.assertEqual(one._element.xpath("count(.//p:cTn[@nodeType='clickEffect'])"), 2)
        link = next(sh for sh in one.shapes if sh.has_text_frame and sh.text_frame.text == "Go")
        self.assertEqual(link.click_action.target_slide.slide_id, prs.slides[2].slide_id)
        self.assertIn("A yellow box", [sh._element.nvPicPr.cNvPr.get("descr") for sh in one.shapes if sh.name == "Picture"])


if __name__ == "__main__":
    unittest.main()
