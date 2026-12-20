# zoom-deck

A Claude skill that makes zooming presentations: one big illustrated canvas, with a
camera that flies between the points, like Prezi. The result is a single HTML file that
works offline.

![A camera flying around a picture of the water cycle, then into one drop](docs/demo.gif)

To try one, download this repository and open
[`examples/water-cycle/deck.html`](examples/water-cycle/deck.html) in a browser, then
press the right arrow key. [`examples/feature-tour`](examples/feature-tour) shows every
building block.

## Install

**Claude Code:**

```
/plugin marketplace add cubert3/zoom-deck
/plugin install zoom-deck@zoom-deck
```

**Claude Code, without a plugin.** Copy the `skills/zoom-deck` folder into
`~/.claude/skills/`, or into `.claude/skills/` in one project. Delete it to uninstall.

**Other agents.** The skill is a plain `SKILL.md` folder in the open
[Agent Skills](https://agentskills.io) format. Put `skills/zoom-deck` wherever your agent
looks for skills. It needs to be able to run Python.

Then ask for what you want:

> Make me a zooming presentation about how coffee gets from the farm to the cup, about
> seven stops, for a school class.

## Use it by hand

You need Python 3.8 or newer. There are no packages to install.

```
python skills/zoom-deck/scripts/build.py examples/water-cycle/deck.json
```

That writes `deck.html` beside `deck.json`. Add `--check` to look for problems without
writing anything. The format is described in
[`deck-format.md`](skills/zoom-deck/references/deck-format.md).

## What a deck can do

- Fly between frames on a smooth path that pulls back on long trips
- Dive into a frame hidden inside another one
- Bring in cards, pictures, numbers and lists as the camera lands, or one press at a time
- Show a map, a minimap, speaker notes and full screen
- Be explored freely with the mouse or by pinching
- Link straight to any frame, with `deck.html#frame-id`
- Cut between stops for people who have reduced motion turned on

## Limits

- It doesn't import or export PowerPoint.
- Speaker notes show on the same screen as the deck. There is no second-screen view.
- It has been tested in Chrome on Windows. Safari and Firefox haven't been tested.

## Tests

```
python -m unittest discover tests
```

## Contributing

Bug reports, example decks and translations are welcome. The engine is
`skills/zoom-deck/assets/template.html` and the builder is
`skills/zoom-deck/scripts/build.py`. Please keep both free of dependencies, rebuild the
examples after a change to either, and run the tests.

## Credits

The camera path follows Jarke van Wijk and Wim Nuij, "Smooth and efficient zooming and
panning" (2003). Licensed under [MIT](LICENSE).
