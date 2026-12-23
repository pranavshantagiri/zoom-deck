import base64
import contextlib
import copy
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "skills" / "zoom-deck" / "scripts"))
import build  # noqa: E402

GOOD = {
    "title": "Test", "world": {"w": 6400, "h": 3600},
    "frames": [
        {"id": "one", "title": "One", "x": 100, "y": 100, "w": 1600,
         "elements": [{"type": "text", "x": 90, "y": 300, "w": 600, "text": "Hello"}]},
        {"id": "two", "title": "Two", "x": 3000, "y": 100, "w": 1600},
    ],
}


class BuildTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.deck = copy.deepcopy(GOOD)
        self.el = self.deck["frames"][0]["elements"][0]

    def load(self):
        p = self.dir / "deck.json"
        p.write_text(json.dumps(self.deck), encoding="utf-8")
        return build.Deck(p)

    def fails(self, text):
        self.assertIn(text, "\n".join(self.load().errors))

    def warns(self, text):
        d = self.load()
        self.assertEqual(d.errors, [])
        self.assertIn(text, "\n".join(d.warnings))

    def test_good_deck_is_clean_and_gets_a_default_path(self):
        d = self.load()
        self.assertEqual((d.errors, d.warnings), ([], []))
        self.assertEqual(d.data["path"], ["overview", "one", "two", "overview"])

    def test_text_cannot_break_out_of_the_page(self):
        nasty = "</script><script>alert(1)</script> __TITLE__"
        self.el["text"] = nasty
        self.deck["title"] = "<b>"
        page = self.load().page()
        self.assertNotIn("<script>alert", page)
        self.assertIn("<title>&lt;b&gt;</title>", page)
        data = re.search(r'id="deck">(.*?)</script>', page, re.S)[1]
        self.assertEqual(json.loads(data)["frames"][0]["elements"][0]["text"], nasty)

    def test_page_has_no_placeholders_left_or_remote_addresses(self):
        page = self.load().page()
        self.assertIsNone(re.search(r"__[A-Z]+__", page))
        self.assertEqual(set(re.findall(r"https?://[^\s\"'<)]+", page)), {"http://www.w3.org/2000/svg"})

    def test_images_are_embedded(self):
        (self.dir / "a.svg").write_bytes(b"<svg/>")
        self.deck["world"]["background"] = "a.svg"
        self.assertIn(base64.b64encode(b"<svg/>").decode(), self.load().page())

    def test_image_paths(self):
        for src, text in (("no.png", "does not exist"), ("https://x.test/a.png", "not a local file"),
                          ("../a.png", "outside the deck's folder"), ("a.txt", "use .svg")):
            with self.subTest(src):
                self.deck["world"]["background"] = src
                self.fails(text)

    def test_mistakes_in_elements(self):
        for change, text in (({"colour": "red"}, 'unknown key "colour"'), ({"type": "video"}, '"type" must be one of'),
                             ({"x": 1200}, "outside the frame"), ({"goto": "three"}, "not a frame"),
                             ({"text": ""}, 'needs "text"'), ({"enter": "zoom"}, '"enter" is "zoom"')):
            with self.subTest(change):
                self.deck = copy.deepcopy(GOOD)
                self.deck["frames"][0]["elements"][0].update(change)
                self.fails(text)

    def test_mistakes_in_frames(self):
        for change, text in (({"id": "two"}, "same id"), ({"id": "Big One"}, "lowercase"), ({"x": 6000}, "does not fit"),
                             ({"w": "wide"}, "must be a number"), ({"title": ""}, 'needs a "title"')):
            with self.subTest(change):
                self.deck = copy.deepcopy(GOOD)
                self.deck["frames"][0].update(change)
                self.fails(text)

    def test_path_must_name_real_frames(self):
        self.deck["path"] = ["one", "nope"]
        self.fails('"nope" is not a frame id')

    def test_overlap_and_shallow_dive_warn(self):
        self.deck["frames"][1]["x"] = 900
        self.warns("overlap")
        self.deck["frames"][1].update(x=200, y=200, w=800)
        self.warns("not small enough")

    def test_close_pictures_and_titles_that_step_aside(self):
        (self.dir / "a.png").write_bytes(b"png")
        f = self.deck["frames"][0]
        f.update(close="a.png", hideTitle="away")
        d = self.load()
        self.assertEqual(d.errors, [])
        self.assertIn("a.png", d.assets)
        f.update(close="gone.png", hideTitle="sometimes")
        self.fails("gone.png")
        self.fails("hideTitle")

    def test_unreadable_colours_warn(self):
        self.deck["theme"] = {"preset": "paper", "ink": "#dddddd"}
        self.warns("hard to read")

    def test_card_style(self):
        self.deck["theme"] = {"cards": "outlined"}
        self.assertIn('<body class="outlined">', self.load().page())
        self.deck["theme"] = {"cards": "glass"}
        self.fails('"cards" is "glass"')

    def test_broken_file_writes_nothing(self):
        p = self.dir / "deck.json"
        p.write_text("{", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build.main([str(p)]), 1)
        self.assertFalse((self.dir / "deck.html").exists())

    def test_examples_are_clean_and_up_to_date(self):
        for folder in (p.parent for p in (ROOT / "examples").glob("*/deck.json")):
            with self.subTest(folder.name):
                d = build.Deck(folder / "deck.json")
                self.assertEqual((d.errors, d.warnings), ([], []))
                self.assertTrue(d.page() == (folder / "deck.html").read_text(encoding="utf-8"), "rebuild this example")


if __name__ == "__main__":
    unittest.main()
