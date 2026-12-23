# slides.json: ordinary slides

`python scripts/make_pptx.py slides.json` writes `slides.pptx` beside it. Pictures are found relative to the JSON file.
`--check` looks for problems and writes nothing. A full example is `docs/examples/the-box/` in Agent Studio, or
`examples/the-box/` in the zoom-deck repository.

```json
{
  "title": "Why the canteen should compost",
  "style": "field",
  "slides": [
    { "kind": "cover", "title": "Our bins are full of soil", "text": "For the school board", "notes": "…" },
    { "kind": "chart", "title": "Most of it is peel",
      "chart": { "type": "column", "labels": ["Peel", "Bread", "Rice"], "series": { "Share": [48, 22, 18] }, "unit": "%", "highlight": "Peel" },
      "source": "Our own count, one week in March", "notes": "…" }
  ]
}
```

## The file

| Key | Use |
|---|---|
| `title` | Needed. The name in the file's properties |
| `style` | `signal` (white and red), `harbour` (pale blue and navy), `field` (white, yellow and green) or `night` (dark). Or an object: `{"base": "field", "accent": "#b3261e", "heading": "Cambria"}` with any of `bg`, `ink`, `bold`, `boldInk`, `accent`, `soft`, `heading`, `body` |
| `match` | Path to an existing .pptx: take its colours and fonts. Its layouts and logo are not copied |
| `numbers` | `false` hides slide numbers |
| `slides` | Needed. In order |

Every slide has a `kind` and can have `notes` (say it out loud), `source` (small, at the bottom) and `tone`: `light`, `bold`
(the style's strong colour) or `dark`. Leave `tone` out and `cover`, `section`, `number`, `quote` and `end` are bold, the rest light.

## Kinds of slide

| Kind | Needs | Can have | Good for |
|---|---|---|---|
| `cover`, `end` | `title` | `text`, `image` + `alt` | First and last |
| `section` | `title` | `text`, `image` + `alt` | A change of subject, in longer talks |
| `chart` | `title`, `chart` | `text` | Comparing amounts |
| `number` | `title`, `number` | `text`, `image` + `alt` | One figure worth remembering. The title finishes the sentence |
| `image` | `title`, `image`, `alt` | `text` or `points` | A picture beside words |
| `photo` | `title`, `image`, `alt` | `text` | A picture that fills the slide |
| `steps` | `title`, `steps` | | Things that happen in order: 1 to 5 of `{"title", "text"}` |
| `columns` | `title`, `columns` | | Things to compare: 1 to 3 of `{"title", "text" or "points", "image", "alt"}` |
| `table` | `title`, `table` | `text` | Exact values. A list of rows; the first is the headings |
| `quote` | `quote`, `by` | `image` + `alt` | Real words from a real person |
| `points` | `title`, `points` | `text` | A short list, 6 at most |
| `text` | `title`, `text` | | A paragraph. Use `\n` between paragraphs |

`**two stars**` make words bold.

`chart` has `type` (`bar`, `column`, `line`, `pie`), `labels`, `series` (a name and its numbers), and can have `unit`,
`prefix` (such as `"$"`), `highlight` (the label or series that matters; the rest goes quiet) and `alt`. People can edit the numbers in PowerPoint.

## Pictures that fill the slide

On `cover`, `section`, `number`, `quote` and `end`, the picture covers the whole slide and the words sit on top, in whichever of
the style's colours reads best there. Make or choose a 16:9 picture with a calm area where the words go: the left half for most, the
top for `section`. "Hard to read on the picture" means that area is too busy or too close to the words' colour.
`scene.py` in the example shows one way to get such pictures: one scene, photographed from several sides, so the deck looks like a set.

## Making it good

- Give a talk a rhythm: a full picture, then a chart, then a big number on colour. Three white slides in a row look like a form.

- Titles say the point: "Waste fell after the bins moved", not "Results".
- Pick the kind from the content. Two `points` or `text` slides in a row get a warning; most talks need one or none.
- Never invent a number, a quote or a source. Ask, or leave the slide out.
- "Doesn't fit" means cut words or split the slide. The script won't shrink text below 12 points.
- Look at every slide at full size before handing it over.
