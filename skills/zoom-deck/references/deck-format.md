# deck.json reference

The builder rejects unknown keys, so a typo is reported and not ignored.

- [Deck](#deck)
- [Theme](#theme)
- [World](#world)
- [Frames](#frames)
- [Elements](#elements)
- [Controls in the finished deck](#controls-in-the-finished-deck)

## Deck

| Key | Meaning |
|---|---|
| `title` | Required. Browser tab title |
| `world` | Required. The canvas |
| `frames` | Required. The places the camera can go |
| `path` | Order of stops: frame ids and `"overview"`. An id may appear more than once. Default: overview, every frame in order, overview |
| `theme` | Preset name or an object. Default `"paper"` |
| `trail` | `true` draws a dashed line joining the stops |
| `speed` | Camera speed. Default 1; 0.7 is slower |
| `notes` | Speaker notes for the overview |
| `lang` | Page language. Default `"en"` |

## Theme

Presets: `paper` (warm white, serif titles), `night` (dark), `sky` (light blue),
`chalk` (green board, serif titles). To change one:

```json
"theme": { "preset": "paper", "accent": "#0a6e5c", "displayFile": "MyFont.woff2" }
```

Colours are six-digit hex: `bg` and `ink` for the canvas, `panel` and `panelInk` for
cards and controls, `accent`. `cards` is `soft` (default, rounded with a shadow),
`outlined` (square with an ink border) or `plain` (no box: words sit straight on the art). `display` and `body` are CSS font lists. `displayFile`
and `bodyFile` embed a local `.woff2`, `.woff` or `.ttf`. Check that the font's
licence allows embedding.

## World

| Key | Meaning |
|---|---|
| `w`, `h` | Canvas size. 6400 x 3600 suits 5 to 9 stops; 12800 x 7200 suits 10 to 20, with a `close` picture for the small ones. `examples/the-box` is one |
| `background` | Image stretched over the whole canvas. Use SVG so it stays sharp up close |
| `decor` | List of `{src, x, y, w, motion}` pictures on the canvas, under the frames |

Paths are relative to `deck.json` and must stay in its folder. Formats: SVG, PNG, JPG,
WebP, GIF. Remote addresses are refused because the deck must work offline. Text in
an SVG can't use the deck's fonts, so keep words in elements.

## Frames

| Key | Meaning |
|---|---|
| `id` | Required. Lowercase, digits, hyphens. Also the link: `deck.html#id` |
| `title` | Required. Always visible, so it doubles as a label on the overview |
| `x`, `y`, `w` | Required. Position and width on the canvas. Height is `w` x 9/16 |
| `elements` | What appears when the camera lands |
| `notes` | Speaker notes |
| `panel` | `true` puts a solid sheet behind the frame |
| `ink` | Text colour for this frame, for example `"#ffffff"` over dark art |
| `titleBox` | `{x, y, w, size, align}` on the 1600 x 900 board. Default 90, 70, 1420, 92, `"left"` |
| `hideTitle` | `true` hides the title on screen; screen readers still read it. `"away"` shows the title and everything else only while the camera is there: use it when a canvas has many stops |
| `close` | A picture of exactly this frame, 16:9, sharper than the canvas. It lies on the canvas, so diving in stays crisp. Render it with `diorama.py --crop X Y W`. In PowerPoint it is used only where the canvas would be blurry, and it cross-fades for half a second on leaving |

A frame can sit fully inside another to make a dive. Its width should be 3 to 30
times smaller.

## Elements

Every element has `type`, `x`, `y` and `w`, on a 1600 x 900 board. Height follows the
content. Optional on all of them:

| Key | Meaning |
|---|---|
| `enter` | `up` (default), `left`, `right`, `pop`, `drop`, `fade` |
| `step` | 0 (default) appears on landing. 1, 2 ... each wait for another press of Next |
| `rotate` | Degrees. Keep to 3 or less |
| `goto` | A frame id or `"overview"`. Makes the element a button that flies there |

| Type | Its own keys |
|---|---|
| `text` | `text` (required; `\n` starts a paragraph), `size` (default 36), `align`, `backed` |
| `card` | `title`, `text`, and a picture on top with `src` and `alt` |
| `image` | `src` and `alt` (required), `h`, `caption`, `style` (`photo`, `round`), `motion`. `round` needs `h` equal to `w` |
| `stat` | `value` and `label` (required), `align`, `backed` |
| `list` | `items` (required), `size`, `backed` |

`motion` is `float`, `pulse` or `spin`. `backed: true` puts a solid panel behind text
that would be hard to read over the art. `**double asterisks**` make bold text; nothing
else is interpreted, so HTML shows up as typed. A `text` with `goto` becomes a pill
button sized to its words, up to `w`.

## Controls in the finished deck

| Input | Does |
|---|---|
| Right, Down, Space, Enter, Page Down | Next reveal or stop |
| Left, Up, Backspace, Page Up | Back |
| Home, End | First or last stop |
| O | Map, and back again |
| Esc | Map |
| N, F, H | Notes, full screen, hide the controls |
| Click a frame | Fly there. Click the current one to continue |
| Wheel, drag, pinch | Look around freely. Next returns to the stop |
| Swipe | Next or back |

The controls fade out after a moment and come back when the pointer moves.
Notes open on the same screen the audience sees. People whose device asks for reduced
motion get cuts with no flying.
