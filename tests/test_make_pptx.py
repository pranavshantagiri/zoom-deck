import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
SKILL = next(p for p in (ROOT / ".claude/skills/zoom-deck", ROOT / "skills/zoom-deck") if p.is_dir())
EXAMPLE = next(p for p in (ROOT / "docs/examples/the-box", ROOT / "examples/the-box") if p.is_dir())
sys.path.insert(0, str(SKILL / "scripts"))
try:
    from PIL import Image
    from pptx import Presentation
    from pptx.oxml import parse_xml
    from pptx.oxml.ns import qn
    import fly_pptx
    import make_pptx
except (ImportError, SystemExit):
    Presentation = None

ALL = [
    {"kind": "cover", "title": "Cover", "text": "Sub", "image": "a.png", "alt": "A"},
    {"kind": "section", "title": "Part one"},
    {"kind": "points", "title": "Points", "points": ["One **bold** word", "Two"], "text": "Aside"},
    {"kind": "columns", "title": "Columns", "columns": [{"title": "A", "text": "a"}, {"title": "B", "points": ["b", "c"], "image": "a.png", "alt": "A"}]},
    {"kind": "steps", "title": "Steps", "steps": [{"title": "First", "text": "x"}, {"title": "Second"}]},
    {"kind": "image", "title": "Image", "image": "a.png", "alt": "A blue square", "points": ["p"]},
    {"kind": "photo", "title": "Photo", "image": "a.png", "alt": "A", "text": "Words"},
    {"kind": "number", "title": "of them", "number": "98%", "text": "More", "source": "Us"},
    {"kind": "chart", "title": "Bars", "chart": {"type": "bar", "labels": ["x", "y"], "series": {"s": [1, 2]}, "unit": " m", "highlight": "y"}},
    {"kind": "chart", "title": "Lines", "chart": {"type": "line", "labels": ["x", "y"], "series": {"s": [1, 2], "t": [2, 1]}, "highlight": "s"}},
    {"kind": "chart", "title": "Pie", "chart": {"type": "pie", "labels": ["x", "y"], "series": {"s": [1.5, 2]}}},
    {"kind": "table", "title": "Table", "table": [["Who", "Depth"], ["Whale", "600 m"]]},
    {"kind": "quote", "quote": "Words", "by": "Someone"},
    {"kind": "text", "title": "Text", "text": "One\nTwo"},
    {"kind": "end", "title": "End", "notes": "Thanks"},
]


@unittest.skipIf(Presentation is None, "python-pptx and pillow are not installed")
class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        Image.new("RGB", (400, 200), "#336699").save(self.dir / "a.png")

    def run_it(self, module, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = module.main([str(a) for a in args])
        return code, out.getvalue()

    def make(self, slides, **top):
        path = self.dir / "slides.json"
        path.write_text(json.dumps({"title": "T", "slides": slides, **top}), encoding="utf-8")
        return self.run_it(make_pptx, path)


class Make(Base):
    def test_every_kind_in_every_style(self):
        for style in make_pptx.STYLES:
            code, out = self.make(ALL, style=style)
            self.assertEqual(code, 0, out)
        prs = Presentation(str(self.dir / "slides.pptx"))
        self.assertEqual(len(prs.slides), len(ALL))
        kinds = dict(zip((f"{n}-{s['kind']}" for n, s in enumerate(ALL)), prs.slides))
        self.assertTrue(any(s.has_chart for s in kinds["8-chart"].shapes))
        self.assertTrue(any(s.has_table for s in kinds["11-table"].shapes))
        self.assertEqual(kinds["14-end"].notes_slide.notes_text_frame.text, "Thanks")
        self.assertEqual(kinds["1-section"].shapes.title.text_frame.text, "Part one")
        for slide in prs.slides:  # nothing hangs off the slide, and pictures are described
            for shape in slide.shapes:
                self.assertGreaterEqual(shape.left, 0)
                self.assertLessEqual(shape.left + shape.width, prs.slide_width + 10)
                self.assertLessEqual(shape.top + shape.height, prs.slide_height + 10, shape.name)
                if shape.shape_type == 13:
                    self.assertTrue(shape._element.nvPicPr.cNvPr.get("descr"))

    def test_colours_and_fonts_come_from_the_theme(self):
        self.make(ALL)
        for slide in Presentation(str(self.dir / "slides.pptx")).slides:
            self.assertNotIn(b"srgbClr", slide.part.blob)

    def test_match_takes_another_files_style(self):
        self.make(ALL[:2], style={"base": "field", "accent": "#123456", "heading": "Cambria"})
        (self.dir / "slides.pptx").rename(self.dir / "brand.pptx")
        look = make_pptx.style_of(self.dir / "brand.pptx")
        self.assertEqual((look["accent"], look["heading"]), ("#123456", "Cambria"))
        self.assertEqual(self.make(ALL[:2], match="brand.pptx")[0], 0)

    def test_problems_are_named(self):
        for slide, words in (
            ({"kind": "nope"}, "kind"), ({"kind": "points", "title": "x"}, "points"), ({"kind": "text", "title": "x", "text": "y", "colour": 1}, "colour"),
            ({"kind": "image", "title": "x", "image": "gone.png", "alt": "y"}, "gone.png"), ({"kind": "columns", "title": "x", "columns": [{"title": "a", "image": "a.png"}]}, "alt"),
            ({"kind": "chart", "title": "x", "chart": {"type": "bar", "labels": ["a"], "series": {"s": [1, 2]}}}, "one number"),
            ({"kind": "table", "title": "x", "table": [["a", "b"], ["c"]]}, "equal length"),
        ):
            code, out = self.make([slide])
            self.assertEqual(code, 1, slide)
            self.assertIn(words, out)
        self.assertFalse((self.dir / "slides.pptx").exists())

    def test_warns_when_words_do_not_fit(self):
        self.assertIn("doesn't fit", self.make([{"kind": "text", "title": "x", "text": "many words " * 300}])[1])

    def test_tones_and_pictures_that_fill_the_slide(self):
        code, out = self.make([
            {"kind": "number", "title": "of them", "number": "9", "image": "a.png", "alt": "A"},
            {"kind": "points", "title": "x", "points": ["a"], "tone": "dark"}, {"kind": "points", "title": "x", "points": ["a"]}])
        self.assertEqual(code, 0, out)
        prs = Presentation(str(self.dir / "slides.pptx"))
        pic = next(s for s in prs.slides[0].shapes if s.shape_type == 13)
        self.assertEqual((pic.left, pic.top, pic.width, pic.height), (0, 0, prs.slide_width, prs.slide_height))
        self.assertEqual([s.slide_layout.name for s in list(prs.slides)[1:]], ["Dark slide", "Light slide"])
        self.assertIn("tone", self.make([{"kind": "section", "title": "x", "tone": "loud"}])[1])

    def test_warns_when_a_picture_swallows_the_words(self):
        im = Image.new("RGB", (1600, 900), "#ffffff")
        im.paste("#000000", (0, 0, 1600, 450))
        for x in range(0, 1600, 80):
            im.paste("#777777", (x, 0, x + 40, 900))
        im.save(self.dir / "busy.png")
        slide = {"kind": "cover", "title": "Some words that sit on it", "text": "And more", "alt": "Stripes"}
        self.assertIn("hard to read", self.make([{**slide, "image": "busy.png"}])[1])
        self.assertNotIn("hard to read", self.make([{**slide, "image": "a.png"}])[1])

    def test_prefix_in_front_of_chart_numbers(self):
        self.make([{"kind": "chart", "title": "x", "chart": {"type": "bar", "labels": ["a", "b"], "series": {"s": [1.5, 2]}, "prefix": "$"}}])
        chart = next(s for s in Presentation(str(self.dir / "slides.pptx")).slides[0].shapes if s.has_chart).chart
        self.assertIn("$", chart.plots[0].data_labels.number_format)

    def test_the_example_has_no_problems(self):
        code, out = self.run_it(make_pptx, EXAMPLE / "slides.json", "--check")
        self.assertEqual((code, out), (0, ""))


class Fly(Base):
    def shots(self, count):
        folder = self.dir / "shots"
        folder.mkdir(exist_ok=True)
        for n in range(1, count + 1):
            Image.new("RGB", (160, 90), (n * 10, 90, 90)).save(folder / f"Slide{n}.PNG")
        return folder

    def test_flies_with_given_pictures(self):
        self.make(ALL)
        src = self.dir / "slides.pptx"
        before = src.read_bytes()
        code, out = self.run_it(fly_pptx, src, "--pictures", self.shots(len(ALL)), "--html", self.dir / "web")
        self.assertEqual(code, 0, out)
        self.assertEqual(src.read_bytes(), before)
        slides = list(Presentation(str(self.dir / "slides-flying.pptx")).slides)
        self.assertEqual(len(slides), len(ALL) + 1)
        for slide in slides:
            self.assertEqual(slide.shapes[0].name, "!!canvas")
            self.assertIn(b"morph", slide.part.blob)
        self.assertTrue(any(s.has_chart for s in slides[9].shapes))
        names = [s.name for slide in slides for s in slide.shapes if s.name != "!!canvas"]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue((self.dir / "web/deck.html").is_file())

    def test_4_by_3_frames_do_not_overlap_in_the_browser(self):
        prs = Presentation()
        for _ in range(5):
            prs.slides.add_slide(prs.slide_layouts[5]).shapes.title.text = "Hello"
        prs.slides[1]._element.set("show", "0")
        prs.slides[3]._element.append(parse_xml('<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>'))
        prs.save(str(self.dir / "old.pptx"))
        code, out = self.run_it(fly_pptx, self.dir / "old.pptx", "--pictures", self.shots(5), "--html", self.dir / "web")
        self.assertEqual(code, 0, out)
        self.assertNotIn("overlap", out)
        self.assertIn("slides 4 keep", out)
        slides = list(Presentation(str(self.dir / "old-flying.pptx")).slides)
        self.assertIsNotNone(slides[4]._element.find(qn("p:timing")))

    def test_problems_are_named(self):
        self.make(ALL[:2])
        src = self.dir / "slides.pptx"
        self.assertIn("overwrite", self.run_it(fly_pptx, src, "-o", src)[1])
        self.assertIn("2 slides but 5 pictures", self.run_it(fly_pptx, src, "--pictures", self.shots(5))[1])

    def test_pictures_sort_by_number(self):
        self.assertEqual([p.stem for p in fly_pptx.pictures(self.shots(11))][:3] , ["Slide1", "Slide2", "Slide3"])


if __name__ == "__main__":
    unittest.main()
